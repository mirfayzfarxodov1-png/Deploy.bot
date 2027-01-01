"""Portable table snapshots. Never include the decryption key or session cookies."""
import base64
import json
import os
import time
import zlib
from contextlib import closing
from cryptography.fernet import Fernet
import hashlib

# Table, explicit order, primary key length and encrypted byte columns.
TABLES={
    'bots':('id,owner,name,token,active,cursor',1,(3,)),
    'versions':('bot,v,src',2,()),
    'entries':('bot,person,key,value',3,()),
    'videos':('bot,title,file_id',2,()),
    'bot_controls':('bot,config',1,()),
    'conversations':('bot,person,value',2,()),
    'studio_threads':('owner,tid,rev,updated,title,body',2,(4,5)),
    'delivery':('bot,event,received',2,()),
    'integration_checks':('name,result',1,()),
}
FENCE=842702399
def open_pg(url):
    import psycopg
    # Neon direct, TLS-enabled endpoint. No session options in startup packet.
    conn=psycopg.connect(url,autocommit=True,connect_timeout=12,prepare_threshold=None)
    conn.execute("SET statement_timeout='40s'")
    conn.execute("SET lock_timeout='15s'")
    return conn

def cipher():
    key=os.environ.get("DATA_KEY","")
    if len(key)<32:raise ValueError("DATA_KEY missing")
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(key.encode()).digest()))

def create_store(db):
    db.execute("""CREATE TABLE IF NOT EXISTS bm_snapshots(
        slot TEXT PRIMARY KEY, saved BIGINT NOT NULL, digest TEXT NOT NULL, payload BYTEA NOT NULL)""")

def snapshot(conn):
    data={}
    for table,(cols,keys,binary) in TABLES.items():
        order=','.join(cols.split(',')[:keys])
        rows=[]
        for row in conn.execute(f'SELECT {cols} FROM {table} ORDER BY {order}'):
            item=list(row)
            for i in binary:item[i]=base64.b64encode(item[i]).decode('ascii')
            rows.append(item)
        rows.sort(key=lambda item:tuple(item[:keys]))
        data[table]=rows
    return {'format':1,'tables':data}

def verify_keys(data,box):
    for name in ('bots','studio_threads'):
        for row in data['tables'][name]:
            for i in TABLES[name][2]:
                box.decrypt(base64.b64decode(row[i]))

def encode(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()

def decode(payload,box):
    result=json.loads(zlib.decompress(box.decrypt(bytes(payload))))
    if result.get('format')!=1 or set(result['tables'])!=set(TABLES):
        raise ValueError("Unknown snapshot")
    verify_keys(result,box)
    return result

def put_copy(dest,data,box,slot,now):
    # Validate before and after writing. Rotate only inside a successful transaction.
    raw=encode(data)
    digest=hashlib.sha256(raw).hexdigest()
    blob=box.encrypt(zlib.compress(raw,5))
    with dest.transaction():
        create_store(dest)
        dest.execute("""INSERT INTO bm_snapshots VALUES (%s,%s,%s,%s)
          ON CONFLICT(slot) DO UPDATE SET saved=excluded.saved,digest=excluded.digest,payload=excluded.payload""",
          (slot,now,digest,blob))
        saved=dest.execute("SELECT payload FROM bm_snapshots WHERE slot=%s",(slot,)).fetchone()[0]
        if decode(saved,box)!=data:raise ValueError("Snapshot mismatch")
    return digest

def restore_empty(dest,data):
    if set(data['tables'])!=set(TABLES):raise ValueError("Incomplete archive")
    for name,(cols,_,binary) in TABLES.items():
        if dest.execute(f'SELECT 1 FROM {name} LIMIT 1').fetchone():raise ValueError("Target must be empty")
        if not data['tables'][name]:continue
        with dest.cursor().copy(f'COPY {name} ({cols}) FROM STDIN') as copy:
            for item in data['tables'][name]:
                row=list(item)
                for i in binary:row[i]=base64.b64decode(row[i],validate=True)
                copy.write_row(row)
    if snapshot(dest)!=data:raise ValueError("Restore verification failed")

def migrate(old_url,target):
    """Called once before new service accepts requests. Never re-import an old source."""
    if target.execute("SELECT 1 FROM bm_status WHERE name='imported'").fetchone():
        return
    if not old_url:raise ValueError('Source missing')
    box=cipher()
    if target.execute("SELECT 1 FROM bm_status WHERE name='pending'").fetchone():
        with closing(open_pg(old_url)) as old:
            if not old.execute("SELECT 1 FROM bm_status WHERE name='moved'").fetchone():
                raise ValueError("Incomplete handover. Keep original database active.")
        target.execute("UPDATE bm_status SET name='imported' WHERE name='pending'")
        return
    with closing(open_pg(old_url)) as old,old.transaction():
        old.execute("SELECT pg_advisory_xact_lock(%s)",(FENCE,))
        if old.execute("SELECT 1 FROM bm_status WHERE name='moved'").fetchone():
            raise ValueError("Source already moved")
        old.execute('LOCK TABLE '+','.join(TABLES)+' IN SHARE MODE')
        data=snapshot(old)
        verify_keys(data,box)
        with target.transaction():
            target.execute("SELECT pg_advisory_xact_lock(%s)",(FENCE,))
            restore_empty(target,data)
            put_copy(target,data,box,'initial',int(time.time()))
            target.execute("INSERT INTO bm_status VALUES ('pending',%s)",(int(time.time()),))
        old.execute("INSERT INTO bm_status VALUES ('moved',%s)",(int(time.time()),))
    target.execute("UPDATE bm_status SET name='imported' WHERE name='pending'")
    print('Migration verified. Tables:',len(TABLES),'rows:',sum(map(len,data['tables'].values())),flush=True)

def save_current(url,backup_url=None,force=False):
    box=cipher()
    now=int(time.time())
    with closing(open_pg(url)) as src,closing(open_pg(backup_url or url)) as dst:
        create_store(dst)
        latest=dst.execute("SELECT max(saved) FROM bm_snapshots WHERE slot LIKE 'day-%'").fetchone()[0]
        if latest and now-latest<3600 and not force:return latest
        with src.transaction():
            src.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            data=snapshot(src)
        verify_keys(data,box)
        slot='day-'+str((now//86400)%7)
        put_copy(dst,data,box,slot,now)
        print('Encrypted snapshot verified:', 'external' if backup_url else 'local',flush=True)
        return now

def recover():
    # CLI only. Restore to a fresh, dedicated database; never write over live rows.
    import storage
    box=cipher()
    source=os.environ['BACKUP_DATABASE_URL']
    target=os.environ['RECOVERY_DATABASE_URL']
    with closing(open_pg(source)) as backup:
        record=backup.execute('SELECT payload FROM bm_snapshots ORDER BY saved DESC LIMIT 1').fetchone()
        if not record:raise ValueError('No backup')
        data=decode(record[0],box)
    with closing(open_pg(target)) as dest,dest.transaction():
        storage.schema(dest)
        restore_empty(dest,data)
        dest.execute("INSERT INTO bm_status VALUES ('imported',%s)",(int(time.time()),))
    print('Recovery verified')

if __name__=='__main__':
    recover()
