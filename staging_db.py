"""Backend-only optional PostgreSQL staging adapter. Never logs connection details."""
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROLE = 'hereafter_stage_app'
SCHEMA = 'hereafter_stage'
TABLES = {'users','sessions','spaces','members','invites','account_tokens','auth_limits'}

def backend():
    mode = os.getenv('HEREAFTER_DB_BACKEND', 'sqlite')
    if mode not in ('sqlite', 'postgres'):
        raise RuntimeError('Unknown database backend')
    return mode

def validate_connection(host, user, ca, admin=False):
    role = 'postgres' if admin else ROLE
    if not re.fullmatch(r'(?:[a-z0-9-]+(?:\.[a-z0-9-]+)*\.pooler\.supabase\.com|db\.[a-z0-9]+\.supabase\.co)', host):
        raise ValueError('Use the exact Supabase direct or session pooler host')
    if host.endswith('.pooler.supabase.com'):
        if not re.fullmatch(re.escape(role)+r'\.[a-z0-9]+', user):
            raise ValueError('Wrong pooler role')
    elif user != role:
        raise ValueError('Wrong database role')
    if not Path(ca).is_file():
        raise ValueError('CA file missing')

def pg_connect(host, user, password, ca, admin=False):
    validate_connection(host,user,ca,admin)
    if not password:
        raise ValueError('Password required')
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(host=host,port=5432,dbname='postgres',user=user,password=password,
        sslmode='verify-full',sslrootcert=str(Path(ca).resolve()),connect_timeout=8,
        options='-c search_path=hereafter_stage,pg_catalog -c statement_timeout=10000 -c lock_timeout=5000',
        row_factory=dict_row)

def runtime_connection():
    return pg_connect(*(os.environ['HEREAFTER_PG_'+x] for x in ('HOST','USER','PASSWORD','CA')))

def verify_runtime():
    with runtime_connection() as conn:
        r=conn.execute("""SELECT current_user AS name, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication
            FROM pg_roles WHERE rolname=current_user""").fetchone()
        if r is None or r['name']!=ROLE or any(r[k] for k in ('rolsuper','rolbypassrls','rolcreaterole','rolcreatedb','rolreplication')):
            raise RuntimeError('Unsafe staging database role')
        if conn.execute("SELECT has_schema_privilege(current_user,'hereafter_stage','CREATE') AS allowed").fetchone()['allowed']:
            raise RuntimeError('Runtime role may not create schema objects')
        rows=conn.execute("""SELECT c.relname,c.relrowsecurity,pg_get_userbyid(c.relowner) AS owner
            FROM pg_class c JOIN pg_namespace n ON c.relnamespace=n.oid
            WHERE n.nspname='hereafter_stage' AND c.relkind='r'""").fetchall()
        if {r['relname'] for r in rows}!=TABLES or any(not r['relrowsecurity'] or r['owner']==ROLE for r in rows):
            raise RuntimeError('Staging schema missing or unsafe')
        bad=conn.execute("""SELECT count(*) AS n FROM pg_class c JOIN pg_namespace n ON c.relnamespace=n.oid
            WHERE n.nspname='everguide' AND c.relkind IN ('r','p','v','m','f')
            AND (has_table_privilege(c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
            OR has_any_column_privilege(c.oid,'SELECT,INSERT,UPDATE,REFERENCES'))""").fetchone()['n']
        if bad:
            raise RuntimeError('Runtime role has access to foundation tables')
        for table in sorted(TABLES):  # known fixed identifiers, not user input
            conn.execute('SELECT 1 FROM hereafter_stage.'+table+' LIMIT 0')
    return True

class PgAdapter:
    def __init__(self, conn):
        self.conn=conn
    def execute(self, statement, params=()):
        # Application SQL is constant, parameterized; values are passed separately.
        # Serialize all staging mutations, matching SQLite BEGIN IMMEDIATE semantics.
        # Not a scalable production locking strategy.
        if statement == 'BEGIN IMMEDIATE':
            return self.conn.execute('SELECT pg_advisory_xact_lock(2147483139, 20261230)')
        return self.conn.execute(statement.replace('?', '%s'),params)
    def commit(self):
        self.conn.commit()

@contextmanager
def database(path):
    if backend()=='postgres':
        c=runtime_connection()
        try:
            with c:
                yield PgAdapter(c)
        finally:
            c.close()
    else:
        c=sqlite3.connect(path,timeout=10)
        c.row_factory=sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON')
            with c:
                yield c
        finally:
            c.close()
