"""Windows/macOS/Linux interactive development launcher, no secret file.

Run database/002_dev_connection_probe.sql in the isolated dev project first.
Use --initialize-role once to set the dedicated test role password privately.
"""
import argparse
import base64
import getpass
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import subprocess
import sys
from postgres_preview import ROLE, connect, probe, validate

def scram_verifier(password):
    # Use ASCII to avoid diverging from PostgreSQL SASLprep handling.
    if len(password)<24 or not password.isascii() or any(not 33<=ord(ch)<=126 for ch in password):
        raise ValueError('Choose a random ASCII password of at least 24 characters, without spaces')
    salt=secrets.token_bytes(16)
    salted=hashlib.pbkdf2_hmac('sha256',password.encode('ascii'),salt,4096)
    client=hmac.new(salted,b'Client Key',hashlib.sha256).digest()
    stored=hashlib.sha256(client).digest()
    server=hmac.new(salted,b'Server Key',hashlib.sha256).digest()
    b64=lambda value:base64.b64encode(value).decode('ascii')
    return f'SCRAM-SHA-256$4096:{b64(salt)}${b64(stored)}:{b64(server)}'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--initialize-role',action='store_true',help='Set a new password for previously created NOLOGIN probe role')
    p.add_argument('--test-only',action='store_true',help='Run the backend connection check without launching the web server')
    args=p.parse_args()
    try:
        host=input('Supabase session pooler or direct host (no URL): ').strip()
        admin_user=input('Dashboard connection username (postgres or postgres.PROJECT_REF): ').strip()
        user=ROLE+admin_user[len('postgres'):]
        ca=input('Path to downloaded Supabase CA certificate: ').strip().strip('"')
        validate(host,user,ca)
        validate(host,admin_user,ca,admin=True)
        if args.initialize_role:
            print('Set a NEW dedicated fictional-test role password; do not reuse the database admin password.')
            pw=getpass.getpass('New probe role password (24+ random ASCII characters): ')
            if pw!=getpass.getpass('Confirm probe role password: '):
                raise ValueError('Password mismatch')
            verifier=scram_verifier(pw)
            admin_pw=getpass.getpass('Supabase database administrator password (one-time setup): ')
            if pw==admin_pw:
                raise ValueError('Do not reuse administrator password')
            from psycopg import sql
            with connect(host,admin_user,admin_pw,ca,admin=True) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT rolcanlogin FROM pg_roles WHERE rolname=%s",(ROLE,))
                    if cur.fetchone()!=(False,):
                        raise ValueError('Role missing or already initialized; do not overwrite credentials')
                    # Supply a PostgreSQL SCRAM verifier, not the plaintext role password.
                    cur.execute(sql.SQL('ALTER ROLE {} LOGIN PASSWORD {}').format(sql.Identifier(ROLE),sql.Literal(verifier)))
            del admin_pw,verifier
            print('Dedicated development role initialized. Keep its password in your password manager.')
        else:
            pw=getpass.getpass('Dedicated probe role password: ')
        os.environ.update({'EVERGUIDE_PG_HOST':host,'EVERGUIDE_PG_USER':user,'EVERGUIDE_PG_PASSWORD':pw,'EVERGUIDE_PG_CA':ca})
        del pw
        print('Testing private database connection...')
        print(probe())
        if not args.test_only:
            print('Starting local EverGuide (SQLite accounts and plans unchanged).')
            subprocess.run([sys.executable,str(Path(__file__).with_name('server.py'))],check=True)
    except (Exception,KeyboardInterrupt) as exc:
        # psycopg errors may contain connection information; don't print raw exceptions.
        print(f'Stopped ({type(exc).__name__}). Check credentials, CA certificate, network, role and migration in your private local environment.',file=sys.stderr)
        return 1
    finally:
        for key in ('HOST','USER','PASSWORD','CA'):
            os.environ.pop('EVERGUIDE_PG_'+key,None)
    return 0

if __name__=='__main__':
    raise SystemExit(main())
