"""Interactive, local-only credential setup and staging test. No secrets saved to disk."""
import argparse
import base64
import getpass
import hashlib
import hmac
import os
import secrets
import subprocess
import sys
from pathlib import Path
from staging_db import ROLE, pg_connect, validate_connection, verify_runtime

def scram_verifier(password):
    if len(password)<24 or not password.isascii() or any(not 33<=ord(ch)<=126 for ch in password):
        raise ValueError('Use a unique random printable ASCII password of at least 24 characters')
    salt=secrets.token_bytes(16)
    salted=hashlib.pbkdf2_hmac('sha256',password.encode('ascii'),salt,4096)
    client=hmac.new(salted,b'Client Key',hashlib.sha256).digest()
    stored=hashlib.sha256(client).digest()
    server=hmac.new(salted,b'Server Key',hashlib.sha256).digest()
    b64=lambda value:base64.b64encode(value).decode('ascii')
    return f'SCRAM-SHA-256$4096:{b64(salt)}${b64(stored)}:{b64(server)}'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--initialize-role',action='store_true')
    parser.add_argument('--integration-test',action='store_true')
    args=parser.parse_args()
    try:
        host=input('Supabase session pooler or direct host (no URL): ').strip()
        admin=input('Dashboard username (postgres or postgres.PROJECT_REF): ').strip()
        user=ROLE+admin[len('postgres'):]
        ca=input('Downloaded project CA certificate path: ').strip().strip('"')
        validate_connection(host,admin,ca,True)
        validate_connection(host,user,ca)
        pw=getpass.getpass('New staging role password (24+ random ASCII characters): ' if args.initialize_role else 'Staging role password: ')
        if args.initialize_role:
            if pw!=getpass.getpass('Confirm new role password: '): raise ValueError('Password mismatch')
            verifier=scram_verifier(pw)
            admin_pw=getpass.getpass('Supabase administrator password (one-time): ')
            if pw==admin_pw: raise ValueError('Do not reuse admin password')
            from psycopg import sql
            with pg_connect(host,admin,admin_pw,ca,True) as conn:
                if conn.execute('SELECT rolcanlogin FROM pg_roles WHERE rolname=%s',(ROLE,)).fetchone()!={'rolcanlogin':False}:
                    raise ValueError('Role missing or initialized; do not overwrite')
                conn.execute(sql.SQL('ALTER ROLE {} LOGIN PASSWORD {}').format(sql.Identifier(ROLE),sql.Literal(verifier)))
            del admin_pw,verifier
            print('Dedicated staging role initialized. Save its password privately.')
        os.environ.update({'HEREAFTER_DB_BACKEND':'postgres','HEREAFTER_PG_HOST':host,
            'HEREAFTER_PG_USER':user,'HEREAFTER_PG_PASSWORD':pw,'HEREAFTER_PG_CA':ca})
        del pw
        verify_runtime()
        print('PostgreSQL runtime role and schema preflight: PASS')
        if args.integration_test:
            subprocess.run([sys.executable,str(Path(__file__).parent/'tests'/'test_postgres_staging.py')],
                env={**os.environ,'HEREAFTER_RUN_PG_TESTS':'1'},check=True)
    except (Exception,KeyboardInterrupt) as exc:
        print(f'Stopped ({type(exc).__name__}). Check private connection/schema settings; do not share secrets.',file=sys.stderr)
        return 1
    finally:
        for key in ('HEREAFTER_DB_BACKEND','HEREAFTER_PG_HOST','HEREAFTER_PG_USER','HEREAFTER_PG_PASSWORD','HEREAFTER_PG_CA'):
            os.environ.pop(key,None)
    return 0

if __name__=='__main__':
    raise SystemExit(main())
