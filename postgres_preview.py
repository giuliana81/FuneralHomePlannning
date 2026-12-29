"""Optional dev PostgreSQL probe. No personal records or real planning data.

Connection settings come from the local interactive launcher; never log credentials.
"""
import os
import re
from pathlib import Path
import uuid

ROLE='everguide_dev_probe'
LABEL='EverGuide fictional connection test'
CONFIG_KEYS=('HOST','USER','PASSWORD','CA')

def validate(host,user,ca,admin=False):
    # Accept only the documented Supabase port-5432 host types.
    if not re.fullmatch(r'(?:[a-z0-9-]+(?:\.[a-z0-9-]+)*\.pooler\.supabase\.com|db\.[a-z0-9]+\.supabase\.co)',host):
        raise ValueError('Use the exact Supabase direct or session pooler host')
    role='postgres' if admin else ROLE
    if host.endswith('.pooler.supabase.com'):
        if not re.fullmatch(re.escape(role)+r'\.[a-z0-9]+',user):
            raise ValueError('Incorrect pooler username')
    elif user!=role:
        raise ValueError('Incorrect direct connection username')
    if not Path(ca).is_file():
        raise ValueError('CA certificate file not found')

def connect(host,user,password,ca,admin=False):
    validate(host,user,ca,admin)
    if not password:
        raise ValueError('Password required')
    import psycopg
    return psycopg.connect(host=host,port=5432,dbname='postgres',user=user,password=password,
        sslmode='verify-full',sslrootcert=str(Path(ca).resolve()),connect_timeout=8,
        options='-c statement_timeout=8000 -c lock_timeout=4000')

def configured():
    return all(os.environ.get('EVERGUIDE_PG_'+x) for x in CONFIG_KEYS)

def probe():
    if not configured():
        raise RuntimeError('PostgreSQL preview not configured')
    conn=connect(*(os.environ['EVERGUIDE_PG_'+x] for x in CONFIG_KEYS))
    try:
        with conn.cursor() as c:
            c.execute("SELECT current_user, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb FROM pg_roles WHERE rolname=current_user")
            info=c.fetchone()
            if not info or info[0]!=ROLE or any(info[1:]):
                raise PermissionError('Unsafe database role')
            # Detect effective privileges, not just direct grants. Fail closed.
            c.execute("""SELECT count(*) FROM pg_class t JOIN pg_namespace n ON t.relnamespace=n.oid
                WHERE n.nspname='everguide' AND t.relkind IN ('r','p','v','m','f')
                AND t.relname<>'dev_connection_probe'
                AND (has_table_privilege(t.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
                     OR has_any_column_privilege(t.oid,'SELECT,INSERT,UPDATE,REFERENCES'))""")
            if c.fetchone()[0]!=0:
                raise PermissionError('Probe role has private-data privileges')
            c.execute("""SELECT relrowsecurity FROM pg_class
                WHERE oid='everguide.dev_connection_probe'::regclass""")
            if c.fetchone() != (True,):
                raise PermissionError('Probe RLS missing')
            key=uuid.uuid4()
            c.execute('INSERT INTO everguide.dev_connection_probe(id,label) VALUES(%s,%s)',(key,LABEL))
            c.execute('SELECT label FROM everguide.dev_connection_probe WHERE id=%s',(key,))
            if c.fetchone()!=(LABEL,):
                raise RuntimeError('Fictional round trip failed')
        conn.rollback()
        # Check rollback from a new transaction; no test data should persist.
        with conn.cursor() as c:
            c.execute('SELECT count(*) FROM everguide.dev_connection_probe WHERE id=%s',(key,))
            if c.fetchone()!=(0,):
                raise RuntimeError('Fictional row remained')
        return {'ok':True,'database':'postgresql','fixture_round_trip':True,'rolled_back':True,'private_table_grants':'none'}
    finally:
        conn.rollback()
        conn.close()
