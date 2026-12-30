"""Versioned, allowlisted game-state transport. AI credentials never leave the PC."""
import json
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path
from .core import Store
from . import life, life_expansion, life_story, decor, daily_event, archive

SCHEMA=1
TABLES=("days","knowledge","learned_dates","review_letters","knowledge_sources","gifts","notes","growth")
SHARED_SETTINGS=("start_day","nav_order","nickname",life.KEY,life_expansion.KEY,life_story.KEY,decor.KEY,daily_event.KEY,archive.KEY)
MAX_BYTES=12*1024*1024

def nickname(value):
    value=str(value).strip()
    if not 1<=len(value)<=24 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("닉네임은 1~24자이며 제어 문자를 사용할 수 없습니다.")
    return value

def snapshot(store):
    db=store.db
    tables={}
    for table in TABLES:
        # Every table has a stable primary key; ordering is deterministic.
        keys=[row["name"] for row in sorted(db.execute(f"PRAGMA table_info({table})"),key=lambda r:r["pk"]) if row["pk"]]
        tables[table]=[dict(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY "+",".join(keys))]
    settings={key:store.get(key) for key in SHARED_SETTINGS if store.get(key)}
    return {"schema":SCHEMA,"settings":settings,"tables":tables}

def has_personal_data(data):
    """Ignore empty calendar/gift placeholders, but count records even if soft-deleted."""
    tables=data["tables"]
    return bool(any(tables[k] for k in ("knowledge","notes","growth","learned_dates","review_letters","knowledge_sources")) or
                any(row.get("title") for row in tables["gifts"]) or
                any(data["settings"].get(k) for k in ("nickname","nav_order",life.KEY,life_expansion.KEY,life_story.KEY,decor.KEY,daily_event.KEY,archive.KEY)))

def encoded(data):
    raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    if len(raw)>MAX_BYTES:raise ValueError("클라우드 저장 용량 제한을 초과했습니다. 로컬 기록은 유지됩니다.")
    return raw

def digest(data):
    return hashlib.sha256(encoded(data)).hexdigest()

def restore(store,data):
    """Apply atomically to the selected account DB only. Reject unknown schemas/columns."""
    if not isinstance(data,dict) or data.get("schema")!=SCHEMA:
        raise ValueError("지원하지 않는 클라우드 데이터 버전입니다.")
    encoded(data)
    tables=data.get("tables");settings=data.get("settings")
    if not isinstance(tables,dict) or set(tables)!=set(TABLES) or not isinstance(settings,dict) or set(settings)-set(SHARED_SETTINGS):
        raise ValueError("클라우드 데이터 구조가 올바르지 않습니다.")
    if any(not isinstance(v,str) for v in settings.values()):
        raise ValueError("클라우드 설정 형식이 올바르지 않습니다.")
    if "nickname" in settings:nickname(settings["nickname"])
    if life.KEY in settings:
        if not settings[life.KEY]:raise ValueError("인생 기록 저장 형식 오류")
        life.decode(settings[life.KEY])
    elif store.get(life.KEY):raise ValueError("인생 기록이 없는 이전 버전의 저장본입니다. 기존 기록을 보존했습니다.")
    if life_expansion.KEY in settings:
        if not settings[life_expansion.KEY]:raise ValueError("스킬 및 업적 기록 저장 형식 오류")
        life_expansion.decode(settings[life_expansion.KEY])
    elif store.get(life_expansion.KEY):raise ValueError("스킬 및 업적 기록이 없는 이전 버전의 저장본입니다. 기존 기록을 보존했습니다.")
    if life_story.KEY in settings:
        if not settings[life_story.KEY]:raise ValueError("인생 연대기 기록 형식 오류")
        life_story.decode(settings[life_story.KEY])
    elif store.get(life_story.KEY):raise ValueError("인생 연대기 기록이 없는 이전 버전의 저장본입니다. 기존 기록을 보존했습니다.")
    if decor.KEY in settings:
        if not settings[decor.KEY]:raise ValueError("꾸미기 설정 형식 오류")
        incoming=decor.decode(settings[decor.KEY])
        current=decor.load(store)
        if "companion" in current and "companion" not in incoming:
            raise ValueError("동행 기록이 없는 이전 버전의 저장본입니다. 기존 기록을 보존했습니다.")
        if "exploration" in current and "exploration" not in incoming:
            raise ValueError("발견 도감이 없는 이전 버전의 저장본입니다. 기존 기록을 보존했습니다.")
        for field in ("room_growth","knowledge_links","festivals"):
            if field in current and field not in incoming:raise ValueError("서재 확장·지식 연결·축제 기록이 없는 이전 저장본입니다. 기존 기록을 보존했습니다.")
        if "birth_date" in current.get("festivals",{}) and "birth_date" not in incoming.get("festivals",{}):
            raise ValueError("생년월일 정보가 없는 이전 저장본입니다. 기존 기록을 보존했습니다.")
    elif store.get(decor.KEY):raise ValueError("꾸미기 설정이 없는 이전 버전의 저장본입니다. 기존 기록을 보존했습니다.")
    if daily_event.KEY in settings:
        if not settings[daily_event.KEY]:raise ValueError("사건 기록 저장 형식 오류")
        daily_event.decode(settings[daily_event.KEY])
    elif store.get(daily_event.KEY):raise ValueError("사건 기록이 없는 이전 버전 저장본입니다. 기존 기록을 보존했습니다.")
    if archive.KEY in settings:archive.decode(settings[archive.KEY])
    elif store.get(archive.KEY):raise ValueError("즐겨찾기가 없는 이전 저장본입니다. 기존 기록을 보존했습니다.")
    db=store.db
    with db:
        for table in reversed(TABLES):db.execute(f"DELETE FROM {table}")
        for table in TABLES:
            columns=[row["name"] for row in db.execute(f"PRAGMA table_info({table})")]
            entries=tables[table]
            if not isinstance(entries,list):raise ValueError("클라우드 테이블 형식이 올바르지 않습니다.")
            for row in entries:
                if not isinstance(row,dict) or set(row)!=set(columns):raise ValueError("클라우드 행 형식이 올바르지 않습니다.")
                db.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",tuple(row[c] for c in columns))
        for key in SHARED_SETTINGS:db.execute("DELETE FROM settings WHERE key=?",(key,))
        db.executemany("INSERT INTO settings(key,value) VALUES (?,?)",settings.items())
        if db.execute("PRAGMA foreign_key_check").fetchone():raise ValueError("클라우드 데이터 참조 오류")

def account_db(root,project,user):
    """Disk separation prevents logging into another account from exposing records."""
    ident=hashlib.sha256((project+"\n"+user).encode("utf-8")).hexdigest()
    directory=Path(root)/"accounts";directory.mkdir(parents=True,exist_ok=True)
    return directory/(ident+".sqlite3")

def backup(store,path):
    """SQLite online backup, not copying a possibly open DB file."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    # Avoid overwriting the only prior backup.
    if path.exists():raise FileExistsError(path)
    with closing(sqlite3.connect(path)) as target:
        store.db.backup(target)
    return path
