"""Read-only SQLite preflight and opt-in staging import of FICTIONAL dev records.

No passwords, hashes, sessions, invitations or verification tokens are copied.
The live website is not switched to PostgreSQL. Never use real family data.
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import uuid

def read_snapshot(source):
    path = Path(source).resolve(strict=True)
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA query_only=ON')
        connection.execute('BEGIN')  # consistent source snapshot
        if connection.execute('PRAGMA integrity_check').fetchall()[0][0] != 'ok':
            raise ValueError('SQLite integrity check failed')
        if connection.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('SQLite foreign-key check failed')
        users = [dict(r) for r in connection.execute('SELECT id,email,name FROM users ORDER BY id')]
        spaces = [dict(r) for r in connection.execute('SELECT id,name,kind,owner,data,rev FROM spaces ORDER BY id')]
        members = [dict(r) for r in connection.execute('SELECT sid,uid FROM members ORDER BY sid,uid')]
        user_ids = {u['id'] for u in users}
        space_ids = {s['id'] for s in spaces}
        pairs = {(m['sid'],m['uid']) for m in members}
        # A dry run never prints or exports private content.
        emails = set()
        for i,u in enumerate(users):
            email = u['email']
            if (not isinstance(email,str) or email != email.strip().lower()
                or not 3 <= len(email) <= 254 or email in emails
                or not isinstance(u['name'],str) or not 1 <= len(u['name'].strip()) <= 80):
                raise ValueError(f'Invalid account at row {i+1}')
            emails.add(email)
        for i,s in enumerate(spaces):
            if (s['kind'] not in ('family','professional') or s['owner'] not in user_ids
                or (s['id'],s['owner']) not in pairs or not isinstance(s['name'],str)
                or not isinstance(s['rev'],int) or s['rev'] < 0):
                raise ValueError(f'Invalid workspace at row {i+1}')
            try:
                payload = json.loads(s['data'], parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite JSON')))
                if not isinstance(payload,dict):
                    raise ValueError('JSON must be an object')
                s['data'] = payload
            except (ValueError,TypeError):
                raise ValueError(f'Invalid workspace JSON at row {i+1}') from None
        if any(m['sid'] not in space_ids or m['uid'] not in user_ids for m in members):
            raise ValueError('Orphaned membership')
        return users,spaces,members
    finally:
        connection.close()

def stage(snapshot,dsn):
    import psycopg
    from psycopg.types.json import Jsonb
    users,spaces,members = snapshot
    ids = {u['id']:uuid.uuid4() for u in users}
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            # Serialize imports and refuse a non-empty target. Entire batch rolls back on error.
            cur.execute('LOCK TABLE everguide.accounts, everguide.legacy_workspaces, everguide.legacy_members IN ACCESS EXCLUSIVE MODE')
            for table in ('accounts','legacy_workspaces','legacy_members'):
                cur.execute('SELECT EXISTS (SELECT 1 FROM everguide.'+table+')')
                if cur.fetchone()[0]:
                    raise ValueError('Staging target must be empty')
            if users:
                cur.executemany('INSERT INTO everguide.accounts(id,legacy_id,email,display_name) VALUES (%s,%s,%s,%s)',
                    [(ids[u['id']],u['id'],u['email'],u['name']) for u in users])
            if spaces:
                cur.executemany('INSERT INTO everguide.legacy_workspaces(legacy_id,owner_id,name,kind,payload,revision) VALUES (%s,%s,%s,%s,%s,%s)',
                    [(s['id'],ids[s['owner']],s['name'],s['kind'],Jsonb(s['data']),s['rev']) for s in spaces])
            if members:
                cur.executemany('INSERT INTO everguide.legacy_members(legacy_space_id,account_id) VALUES (%s,%s)',
                    [(m['sid'],ids[m['uid']]) for m in members])
            for table,expected in zip(('accounts','legacy_workspaces','legacy_members'),map(len,snapshot)):
                cur.execute('SELECT count(*) FROM everguide.'+table)
                if cur.fetchone()[0]!=expected:
                    raise ValueError('Staging count mismatch')
            # Verify each inserted snapshot, not just counts.
            cur.execute('SELECT legacy_id,owner_id,name,kind,payload,revision FROM everguide.legacy_workspaces ORDER BY legacy_id')
            actual=cur.fetchall()
            expected=[(s['id'],ids[s['owner']],s['name'],s['kind'],s['data'],s['rev']) for s in spaces]
            if actual!=expected:
                raise ValueError('Staging workspace mismatch')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',help='Path to an existing fictional SQLite development database')
    parser.add_argument('--apply-fictional-data',action='store_true',help='Opt in to staging import; default is read-only preflight')
    args=parser.parse_args()
    try:
        snapshot=read_snapshot(args.source)
        print('Preflight passed: %d accounts, %d workspaces, %d memberships.' % tuple(map(len,snapshot)))
        if args.apply_fictional_data:
            dsn=os.environ.get('EVERGUIDE_MIGRATION_DSN')
            if not dsn:
                parser.error('Set EVERGUIDE_MIGRATION_DSN privately before applying')
            stage(snapshot,dsn)
            print('Staging committed. No source changes or login credentials migrated.')
        else:
            print('Dry run only; database unchanged.')
    except Exception as error:
        # Driver messages may include sensitive connection/record information.
        parser.exit(1, f'Migration stopped ({type(error).__name__}). No source changes. Check private configuration and constraints.\n')

if __name__=='__main__':
    main()
