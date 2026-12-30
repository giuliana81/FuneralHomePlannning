"""HereAfter API and local development server."""
import os,json,sqlite3,secrets,hashlib,hmac,time,re,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
from account_mail import Mailer
from staging_db import backend, database, verify_runtime
RENDER = os.getenv('RENDER') == 'true'
if __name__ == '__main__' and RENDER:
    from hosted import run
    run()
    raise SystemExit

ROOT=Path(__file__).resolve().parent
PUBLIC=(ROOT/'public').resolve()
DB=Path(os.getenv('EVERGUIDE_DB',str(ROOT/'data'/'everguide.db'))).resolve()
if backend()=='sqlite':
    if DB.is_relative_to(PUBLIC):
        raise RuntimeError('Database must be outside the public directory.')
    DB.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
PORT=int(os.getenv('PORT','8000'))
if RENDER:
    from hosted import staging_origin
    ORIGINS = (staging_origin(),)
elif os.getenv('EVERGUIDE_ENV','development') != 'development':
    raise RuntimeError('This HTTP server is for local development only; production deployment is blocked.')
else:
    ORIGINS = (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}')
MAIL=Mailer(ROOT,PORT, ORIGINS[0] if RENDER else None)
def db(): return database(DB)
if backend()=='postgres':
    try:
        verify_runtime()
    except Exception:
        raise RuntimeError("PostgreSQL staging preflight failed; check private connection and schema settings.") from None
else:
    with db() as c:
        c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,name TEXT,salt TEXT,pw TEXT);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users ON DELETE CASCADE,csrf TEXT,expiry INTEGER);
    CREATE TABLE IF NOT EXISTS spaces(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,owner INTEGER REFERENCES users,data TEXT DEFAULT '{}',rev INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS members(sid INTEGER REFERENCES spaces ON DELETE CASCADE,uid INTEGER REFERENCES users ON DELETE CASCADE,PRIMARY KEY(sid,uid));
    CREATE TABLE IF NOT EXISTS invites(code TEXT PRIMARY KEY,sid INTEGER REFERENCES spaces ON DELETE CASCADE,expiry INTEGER);
    CREATE TABLE IF NOT EXISTS account_tokens(digest TEXT PRIMARY KEY,uid INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,purpose TEXT NOT NULL,expiry INTEGER NOT NULL,UNIQUE(uid,purpose));
    CREATE TABLE IF NOT EXISTS auth_limits(key TEXT PRIMARY KEY,"window" INTEGER NOT NULL,count INTEGER NOT NULL);
    """)
        if 'email_verified' not in {r['name'] for r in c.execute('PRAGMA table_info(users)')}:
            c.execute('ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 0')
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def password(p,s): return hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex()
class Error(Exception):
    def __init__(self,status,msg): self.status=status; self.msg=msg
def field(v,n=100):
    if not isinstance(v,str) or not v.strip() or len(v)>n: raise Error(400,'Please check the required fields.')
    return v.strip()
def space(c,uid,sid,owner=False):
    r=c.execute('SELECT s.* FROM spaces s JOIN members m ON s.id=m.sid WHERE m.uid=? AND s.id=?',(uid,sid)).fetchone()
    if not r or owner and r['owner']!=uid: raise Error(403,'You do not have access.')
    return r
def email_field(value):
    email=field(value,254).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or any(ord(ch)<32 or ord(ch)==127 for ch in email):
        raise Error(400,'Enter a valid email.')
    return email
def password_field(value,new=False):
    if not isinstance(value,str) or not 1<=len(value)<=128 or (new and len(value)<12):
        raise Error(400,'Use a password of 12–128 characters.' if new else 'Enter your password.')
    return value
def throttle(action,ip,email=''):
    # Persistent fixed-window limits; hashed identifiers, bounded lifetime.
    now=int(time.time()); window=now//900
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        c.execute('DELETE FROM auth_limits WHERE "window"<?',(window-1,))
        keys=[(sha(action+':ip:'+ip),60 if action=='login' else 30)]
        if email: keys.append((sha(action+':email:'+email),8 if action=='login' else 4))
        for key,limit in keys:
            r=c.execute('SELECT "window",count FROM auth_limits WHERE key=?',(key,)).fetchone()
            if r and r['window']==window and r['count']>=limit:
                raise Error(429,'Too many attempts. Try again later.')
            c.execute('INSERT INTO auth_limits VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET count=CASE WHEN auth_limits."window"=excluded."window" THEN auth_limits.count+1 ELSE 1 END,"window"=excluded."window"',(key,window))
def issue_token(c,uid,purpose):
    raw=secrets.token_urlsafe(32)
    c.execute('DELETE FROM account_tokens WHERE expiry<=? OR (uid=? AND purpose=?)',(int(time.time()),uid,purpose))
    c.execute('INSERT INTO account_tokens VALUES(?,?,?,?)',(sha(raw),uid,purpose,int(time.time())+(86400 if purpose=='verify' else 1800)))
    return raw
def consume_token(c,raw,purpose):
    if not isinstance(raw,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):
        raise Error(400,'Invalid or expired link. Request a new one.')
    r=c.execute('SELECT uid FROM account_tokens WHERE digest=? AND purpose=? AND expiry>?',(sha(raw),purpose,int(time.time()))).fetchone()
    if not r: raise Error(400,'Invalid or expired link. Request a new one.')
    c.execute('DELETE FROM account_tokens WHERE digest=?',(sha(raw),))
    return r['uid']
def session_cookie(token='',age=0):
    return f'eg_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={age}' + ('; Secure' if RENDER else '')

class Api:
    def api(self,m):
        try:
            path=urlsplit(self.path).path; d={}
            if not self.host_allowed():
                raise Error(403,'Open the local HereAfter address.')
            if m!='GET':
                if self.headers.get('Origin') not in ORIGINS: raise Error(403,'Open the local HereAfter address.')
                if self.headers.get('Content-Type','').split(';',1)[0].strip().lower()!='application/json': raise Error(415,'JSON required.')
                n=int(self.headers.get('Content-Length','0'))
                if not 0<=n<=512000: raise Error(413,'Request too large.')
                if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1: raise Error(400,'Invalid request framing.')
                d=json.loads(self.rfile.read(n) or b'{}')
                if not isinstance(d,dict): raise Error(400,'Invalid request.')
            public_actions={'/api/register':'register','/api/login':'login','/api/forgot-password':'forgot','/api/resend-verification':'resend','/api/verify-email':'verify','/api/reset-password':'reset'}
            action=public_actions.get(path) if m=='POST' else None
            email=email_field(d.get('email')) if action in ('register','login','forgot','resend') else ''
            if action: throttle(action,self.client_address[0],email)
            if email and MAIL.mode == 'resend' and email != MAIL.test_recipient:
                # Preserve generic account responses and prevent off-list registration.
                if action == 'register':
                    return self.respond(200,{'ok':True,'verification_required':True})
                if action == 'login':
                    raise Error(401,'Email or password is incorrect.')
                return self.respond(200,{'ok':True,'message':'If an eligible account exists, a link has been requested.'})
            with db() as c:
                if m!='GET': c.execute('BEGIN IMMEDIATE')
                ck=SimpleCookie(); ck.load(self.headers.get('Cookie','')); tok=ck['eg_session'].value if 'eg_session' in ck else ''
                u=c.execute('SELECT u.id,u.name,u.email,u.email_verified,s.csrf FROM sessions s JOIN users u ON s.uid=u.id WHERE s.token=? AND s.expiry>?',(sha(tok),int(time.time()))).fetchone()
                if action in ('register','login'):
                    pw=password_field(d.get('password'),action=='register')
                    if action=='register':
                        salt=secrets.token_hex(16)
                        name=field(d.get('name'),80)
                        hashed=password(pw,salt)
                        r=c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone()
                        if r:
                            # Same public response for existing and new accounts.
                            return self.respond(200,{'ok':True,'verification_required':True})
                        uid=c.execute('INSERT INTO users(email,name,salt,pw) VALUES(?,?,?,?) RETURNING id',(email,name,salt,hashed)).fetchone()['id']
                        sid=c.execute("INSERT INTO spaces(name,kind,owner) VALUES('My planning space','family',?) RETURNING id",(uid,)).fetchone()['id']
                        c.execute('INSERT INTO members VALUES(?,?)',(sid,uid))
                        raw=issue_token(c,uid,'verify')
                        c.commit(); MAIL.send(email,'verify',raw)
                        return self.respond(200,{'ok':True,'verification_required':True})
                    r=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
                    v=password(pw,r['salt'] if r else '0'*32)
                    if not r or not hmac.compare_digest(v,r['pw']): raise Error(401,'Email or password is incorrect.')
                    uid=r['id']
                    c.execute('DELETE FROM sessions WHERE expiry<=? OR token=?',(int(time.time()),sha(tok)))
                    tok=secrets.token_urlsafe(32); c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(sha(tok),uid,secrets.token_urlsafe(32),int(time.time())+28800)); c.commit()
                    return self.respond(200,{'ok':True,'verification_required':not bool(r['email_verified'])},session_cookie(tok,28800))
                if action in ('forgot','resend'):
                    r=c.execute('SELECT id,email_verified FROM users WHERE email=?',(email,)).fetchone()
                    purpose='reset' if action=='forgot' else 'verify'
                    if r and (purpose=='reset' or not r['email_verified']):
                        raw=issue_token(c,r['id'],purpose); c.commit(); MAIL.send(email,purpose,raw)
                    return self.respond(200,{'ok':True,'message':'If an eligible account exists, a link has been requested.'})
                if action=='verify':
                    uid=consume_token(c,d.get('token'),'verify')
                    c.execute('UPDATE users SET email_verified=1 WHERE id=?',(uid,))
                    c.commit(); return self.respond(200,{'ok':True})
                if action=='reset':
                    pw=password_field(d.get('password'),True)
                    if pw!=d.get('confirm_password'): raise Error(400,'Passwords do not match.')
                    uid=consume_token(c,d.get('token'),'reset')
                    salt=secrets.token_hex(16)
                    c.execute('UPDATE users SET salt=?,pw=? WHERE id=?',(salt,password(pw,salt),uid))
                    c.execute('DELETE FROM sessions WHERE uid=?',(uid,))
                    c.commit(); return self.respond(200,{'ok':True},session_cookie())
                if not u: raise Error(401,'Sign in to your development account.')
                uid=u['id']
                if m!='GET' and not hmac.compare_digest(self.headers.get('X-CSRF-Token',''),u['csrf']): raise Error(403,'Refresh the page and try again.')
                if path=='/api/me' and m=='GET': return self.respond(200,dict(u))
                if path=='/api/logout' and m=='POST':
                    c.execute('DELETE FROM sessions WHERE token=?',(sha(tok),)); c.commit(); return self.respond(200,{'ok':True},session_cookie())
                if not u['email_verified']: raise Error(403,'Verify your email before accessing planning data.')
                if path=='/api/spaces' and m=='GET':
                    return self.respond(200,[dict(r) for r in c.execute('SELECT s.id,s.name,s.kind,s.owner FROM spaces s JOIN members m ON s.id=m.sid WHERE m.uid=? ORDER BY id',(uid,))])
                if path=='/api/spaces' and m=='POST':
                    if d.get('kind') not in ('family','professional'): raise Error(400,'Choose a workspace type.')
                    sid=c.execute('INSERT INTO spaces(name,kind,owner) VALUES(?,?,?) RETURNING id',(field(d.get('name')),d['kind'],uid)).fetchone()['id']
                    c.execute('INSERT INTO members VALUES(?,?)',(sid,uid)); c.commit(); return self.respond(201,{'id':sid})
                if path=='/api/join' and m=='POST':
                    code=sha(field(d.get('code'),80)); r=c.execute('SELECT * FROM invites WHERE code=? AND expiry>?',(code,int(time.time()))).fetchone()
                    if not r: raise Error(404,'Invalid or expired invitation.')
                    c.execute('INSERT INTO members VALUES(?,?) ON CONFLICT(sid,uid) DO NOTHING',(r['sid'],uid)); c.execute('DELETE FROM invites WHERE code=?',(code,)); c.commit(); return self.respond(200,{'id':r['sid']})
                x=re.fullmatch(r'/api/spaces/(\d+)(?:/(invite|members))?',path)
                if x:
                    sid=int(x[1]); action=x[2]; r=space(c,uid,sid)
                    if not action and m=='GET': return self.respond(200,{**dict(r),'data':json.loads(r['data'])})
                    if not action and m=='PUT':
                        if not isinstance(d.get('data'),dict) or not isinstance(d.get('rev'),int): raise Error(400,'Invalid data.')
                        cur=c.execute('UPDATE spaces SET data=?,rev=rev+1 WHERE id=? AND rev=?',(json.dumps(d['data']),sid,d['rev']))
                        if cur.rowcount!=1: raise Error(409,'Another member changed this workspace. Reload before saving.')
                        c.commit(); return self.respond(200,{'rev':d['rev']+1})
                    if action=='invite' and m=='POST':
                        space(c,uid,sid,True); code=secrets.token_urlsafe(24)
                        c.execute('INSERT INTO invites VALUES(?,?,?)',(sha(code),sid,int(time.time())+86400)); c.commit(); return self.respond(200,{'code':code})
                    if action=='members' and m=='GET':
                        return self.respond(200,[dict(r) for r in c.execute('SELECT u.id,u.name FROM users u JOIN members m ON m.uid=u.id WHERE m.sid=?',(sid,))])
                    if action=='members' and m=='DELETE':
                        space(c,uid,sid,True)
                        if d.get('uid')==uid: raise Error(400,'Cannot remove owner.')
                        c.execute('DELETE FROM members WHERE sid=? AND uid=?',(sid,d.get('uid'))); c.commit(); return self.respond(200,{'ok':True})
                if path=='/api/delete-account' and m=='POST':
                    r=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
                    if not hmac.compare_digest(password(password_field(d.get('password')),r['salt']),r['pw']): raise Error(401,'Password incorrect.')
                    c.execute('DELETE FROM spaces WHERE owner=?',(uid,)); c.execute('DELETE FROM users WHERE id=?',(uid,)); c.commit(); return self.respond(200,{'ok':True},session_cookie())
                raise Error(404,'Not found.')
        except Error as e: return self.respond(e.status,{'error':e.msg})
        except (ValueError,TypeError,KeyError): return self.respond(400,{'error':'Invalid request.'})
        except Exception as e: print(type(e).__name__,flush=True); return self.respond(500,{'error':'Unexpected server error.'})

class Handler(Api,SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'public'),**kw)
    server_version='HereAfter-dev'
    sys_version=''
    def setup(self):
        super().setup(); self.connection.settimeout(15)
    def log_message(self,format,*args):
        # Suppress request targets, which could contain sensitive input.
        pass
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        if urlsplit(self.path).path in ('/workspace.html','/account.html','/login.html'):
            self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        super().end_headers()
    def list_directory(self,path): self.send_error(403); return None
    def respond(self,status,data,cookie=None):
        body=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store')
        if cookie: self.send_header('Set-Cookie',cookie)
        self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def send_error(self,code,message=None,explain=None):
        if code==404 and not self.path.startswith('/api/'):
            body=(ROOT/'public'/'404.html').read_bytes(); self.send_response(404); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
        else: super().send_error(code,message,explain)
    def host_allowed(self):
        return self.headers.get_all('Host',[]) in ([f'127.0.0.1:{PORT}'],[f'localhost:{PORT}'])
    def send_head(self):
        if not self.host_allowed():
            self.send_error(403); return None
        requested=Path(self.translate_path(self.path))
        def allowed(path):
            resolved=path.resolve()
            return (path.is_relative_to(PUBLIC) and resolved.is_relative_to(PUBLIC)
                    and not any(part.startswith('.') for part in path.relative_to(PUBLIC).parts)
                    and not any(part.startswith('.') for part in resolved.relative_to(PUBLIC).parts))
        if not allowed(requested):
            self.send_error(403); return None
        if requested.is_dir():
            for name in ('index.html','index.htm'):
                index=requested/name
                if index.exists() and not allowed(index):
                    self.send_error(403); return None
        return super().send_head()
    def do_GET(self):
        if self.path.startswith('/api/'): self.api('GET')
        else: super().do_GET()
    def do_HEAD(self):
        if self.path.startswith('/api/'):
            self.send_error(405); return
        super().do_HEAD()
    def do_POST(self): self.api('POST')
    def do_PUT(self): self.api('PUT')
    def do_DELETE(self): self.api('DELETE')

if __name__=='__main__':
    print(f'HereAfter development server: http://127.0.0.1:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()

