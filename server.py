"""Local development only. Python 3.11+, SQLite, no dependencies."""
import os,json,sqlite3,secrets,hashlib,hmac,time,re,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv('EVERGUIDE_DB',str(ROOT/'data'/'everguide.db')))
DB.parent.mkdir(parents=True,exist_ok=True)
PORT=int(os.getenv('PORT','8000'))
def db():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON'); return c
with db() as c:
    c.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,name TEXT,salt TEXT,pw TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users ON DELETE CASCADE,csrf TEXT,expiry INTEGER);
CREATE TABLE IF NOT EXISTS spaces(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,owner INTEGER REFERENCES users,data TEXT DEFAULT '{}',rev INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS members(sid INTEGER REFERENCES spaces ON DELETE CASCADE,uid INTEGER REFERENCES users ON DELETE CASCADE,PRIMARY KEY(sid,uid));
CREATE TABLE IF NOT EXISTS invites(code TEXT PRIMARY KEY,sid INTEGER REFERENCES spaces ON DELETE CASCADE,expiry INTEGER);
""")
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
attempts=[]; lock=threading.Lock()
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'public'),**kw)
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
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
    def do_GET(self):
        if self.path.startswith('/api/'): self.api('GET')
        else: super().do_GET()
    def do_POST(self): self.api('POST')
    def do_PUT(self): self.api('PUT')
    def do_DELETE(self): self.api('DELETE')
    def api(self,m):
        try:
            path=urlsplit(self.path).path; d={}
            if m!='GET':
                if self.headers.get('Origin') not in (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'): raise Error(403,'Open the local EverGuide address.')
                if not self.headers.get('Content-Type','').startswith('application/json'): raise Error(415,'JSON required.')
                n=int(self.headers.get('Content-Length','0'))
                if not 0<=n<=512000: raise Error(413,'Request too large.')
                d=json.loads(self.rfile.read(n) or b'{}')
                if not isinstance(d,dict): raise Error(400,'Invalid request.')
            with db() as c:
                ck=SimpleCookie(); ck.load(self.headers.get('Cookie','')); tok=ck['eg_session'].value if 'eg_session' in ck else ''
                u=c.execute('SELECT u.id,u.name,u.email,s.csrf FROM sessions s JOIN users u ON s.uid=u.id WHERE s.token=? AND s.expiry>?',(sha(tok),int(time.time()))).fetchone()
                if path in ('/api/register','/api/login') and m=='POST':
                    with lock:
                        now=time.time(); attempts[:]=[t for t in attempts if now-t<60]
                        if len(attempts)>=20: raise Error(429,'Too many attempts. Try again shortly.')
                        attempts.append(now)
                    email=field(d.get('email'),254).lower(); pw=field(d.get('password'),128)
                    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise Error(400,'Enter a valid email.')
                    if path=='/api/register':
                        if len(pw)<12: raise Error(400,'Use at least 12 characters.')
                        salt=secrets.token_hex(16)
                        try: uid=c.execute('INSERT INTO users(email,name,salt,pw) VALUES(?,?,?,?)',(email,field(d.get('name'),80),salt,password(pw,salt))).lastrowid
                        except sqlite3.IntegrityError: raise Error(409,'Account already exists.')
                        sid=c.execute("INSERT INTO spaces(name,kind,owner) VALUES('My planning space','family',?)",(uid,)).lastrowid
                        c.execute('INSERT INTO members VALUES(?,?)',(sid,uid))
                    else:
                        r=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
                        v=password(pw,r['salt'] if r else '0'*32)
                        if not hmac.compare_digest(v,r['pw'] if r else '0'*128) or not r: raise Error(401,'Email or password is incorrect.')
                        uid=r['id']
                    c.execute('DELETE FROM sessions WHERE expiry<? OR token=?',(int(time.time()),sha(tok)))
                    tok=secrets.token_urlsafe(32); c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(sha(tok),uid,secrets.token_urlsafe(32),int(time.time())+28800)); c.commit()
                    return self.respond(200,{'ok':True},f'eg_session={tok}; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800')
                if not u: raise Error(401,'Sign in to your development account.')
                uid=u['id']
                if m!='GET' and not hmac.compare_digest(self.headers.get('X-CSRF-Token',''),u['csrf']): raise Error(403,'Refresh the page and try again.')
                if path=='/api/me' and m=='GET': return self.respond(200,dict(u))
                if path=='/api/logout' and m=='POST':
                    c.execute('DELETE FROM sessions WHERE token=?',(sha(tok),)); c.commit(); return self.respond(200,{'ok':True},'eg_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict')
                if path=='/api/spaces' and m=='GET':
                    return self.respond(200,[dict(r) for r in c.execute('SELECT s.id,s.name,s.kind,s.owner FROM spaces s JOIN members m ON s.id=m.sid WHERE m.uid=? ORDER BY id',(uid,))])
                if path=='/api/spaces' and m=='POST':
                    if d.get('kind') not in ('family','professional'): raise Error(400,'Choose a workspace type.')
                    sid=c.execute('INSERT INTO spaces(name,kind,owner) VALUES(?,?,?)',(field(d.get('name')),d['kind'],uid)).lastrowid
                    c.execute('INSERT INTO members VALUES(?,?)',(sid,uid)); c.commit(); return self.respond(201,{'id':sid})
                if path=='/api/join' and m=='POST':
                    code=sha(field(d.get('code'),80)); r=c.execute('SELECT * FROM invites WHERE code=? AND expiry>?',(code,int(time.time()))).fetchone()
                    if not r: raise Error(404,'Invalid or expired invitation.')
                    c.execute('INSERT OR IGNORE INTO members VALUES(?,?)',(r['sid'],uid)); c.execute('DELETE FROM invites WHERE code=?',(code,)); c.commit(); return self.respond(200,{'id':r['sid']})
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
                    if not hmac.compare_digest(password(field(d.get('password'),128),r['salt']),r['pw']): raise Error(401,'Password incorrect.')
                    c.execute('DELETE FROM spaces WHERE owner=?',(uid,)); c.execute('DELETE FROM users WHERE id=?',(uid,)); c.commit(); return self.respond(200,{'ok':True},'eg_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict')
                raise Error(404,'Not found.')
        except Error as e: self.respond(e.status,{'error':e.msg})
        except (ValueError,TypeError,KeyError): self.respond(400,{'error':'Invalid request.'})
        except Exception as e: print(type(e).__name__,flush=True); self.respond(500,{'error':'Unexpected server error.'})
if __name__=='__main__':
    print(f'EverGuide development server: http://127.0.0.1:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
