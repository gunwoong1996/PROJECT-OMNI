"""Persistent game state and Korean-time calendar."""
import sqlite3
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
import os

KST = timezone(timedelta(hours=9), "KST")
GROWTH_KINDS=("mission","idea")
CATEGORIES = ("자연과학", "역사·지리", "기술·공학", "인문·철학", "사회·경제", "문화·예술", "생활·건강", "수학·논리")
GIFT_CATEGORIES = ("게임기", "트레이딩 카드", "전자기기", "시계", "화폐·우표", "골동품", "장난감·피규어", "자동차·기계", "예술·디자인", "기타 수집품")

def now():
    return datetime.now(KST)

def phase(hour):
    return "아침" if 6 <= hour < 11 else "낮" if 11 <= hour < 17 else "저녁" if 17 <= hour < 20 else "밤"

def data_dir():
    root = Path(os.getenv("APPDATA") or Path.home() / ".local" / "share") / "PROJECT-OMNI"
    root.mkdir(parents=True, exist_ok=True)
    return root

def normalized(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).casefold())

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS days(day TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS knowledge(
            id INTEGER PRIMARY KEY, day TEXT NOT NULL REFERENCES days(day),
            title TEXT NOT NULL, norm TEXT UNIQUE NOT NULL, category TEXT NOT NULL,
            subcategory TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL,
            daily INTEGER NOT NULL, learned INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS gifts(
            day TEXT PRIMARY KEY REFERENCES days(day), title TEXT, norm TEXT UNIQUE,
            category TEXT, body TEXT, source TEXT, claimed INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, created TEXT NOT NULL, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS growth(
            day TEXT NOT NULL REFERENCES days(day), kind TEXT NOT NULL CHECK(kind IN ('mission','idea')),
            title TEXT NOT NULL, norm TEXT NOT NULL, body TEXT NOT NULL, action TEXT NOT NULL,
            progress INTEGER NOT NULL DEFAULT 0 CHECK(progress BETWEEN 0 AND 2),
            PRIMARY KEY(day,kind), UNIQUE(kind,norm));
        """)
    def get(self, key, default=""):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default
    def set(self, key, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, value))
    def sync(self, today):
        """Record every calendar day since first launch, without duplicating rewards."""
        today = date.fromisoformat(str(today))
        start = self.get("start_day")
        if not start:
            self.set("start_day", today.isoformat())
            start = today.isoformat()
        last = self.db.execute("SELECT MAX(day) FROM days").fetchone()[0]
        day = date.fromisoformat(last) + timedelta(days=1) if last else date.fromisoformat(start)
        with self.db:
            while day <= today:
                key = day.isoformat()
                self.db.execute("INSERT OR IGNORE INTO days VALUES (?)", (key,))
                self.db.execute("INSERT OR IGNORE INTO gifts(day) VALUES (?)", (key,))
                day += timedelta(days=1)
    def rows(self, sql, args=()):
        return self.db.execute(sql, args).fetchall()
    def daily_count(self, day):
        return self.db.execute("SELECT COUNT(*) FROM knowledge WHERE day=? AND daily=1", (day,)).fetchone()[0]
    def titles(self):
        return [r[0] for r in self.rows("SELECT title FROM knowledge ORDER BY id DESC LIMIT 250")], [r[0] for r in self.rows("SELECT title FROM gifts WHERE title IS NOT NULL ORDER BY day DESC LIMIT 250")]
    def growth_missing(self,day):
        found={r[0] for r in self.rows("SELECT kind FROM growth WHERE day=?",(day,))}
        return tuple(k for k in GROWTH_KINDS if k not in found)
    def growth_titles(self):
        return {k:[r[0] for r in self.rows("SELECT title FROM growth WHERE kind=? ORDER BY day DESC LIMIT 60",(k,))] for k in GROWTH_KINDS}
    def growth_stats(self):
        mission=self.rows("SELECT COUNT(*) FROM growth WHERE kind='mission' AND progress=1")[0][0]
        idea=self.rows("SELECT COUNT(*) FROM growth WHERE kind='idea' AND progress=2")[0][0]
        return mission,idea
    def advance_growth(self,day,kind,expected):
        target={"mission":1,"idea":2}.get(kind)
        if target is None or expected not in range(target):return False
        with self.db:
            cur=self.db.execute("UPDATE growth SET progress=progress+1 WHERE day=? AND kind=? AND progress=?",(day,kind,expected))
            return cur.rowcount==1
    def save(self, day, items=(), gift=None, daily=True, growth=None):
        """All-or-nothing, exact normalized-title deduplication, max three daily cards."""
        if daily and items and (len(items) != 3 or self.daily_count(day)):
            raise ValueError("일일 지식은 날짜당 한 번, 3개만 생성할 수 있습니다.")
        if not daily and len(items) != 1:
            raise ValueError("추가 지식은 한 번에 하나씩 생성합니다.")
        with self.db:
            for item in items:
                self.db.execute("INSERT INTO knowledge(day,title,norm,category,subcategory,body,source,daily) VALUES (?,?,?,?,?,?,?,?)",
                    (day,item["title"],normalized(item["title"]),item["category"],item["subcategory"],item["body"],item["source"],int(daily)))
            for kind,item in (growth or {}).items():
                if kind not in GROWTH_KINDS:raise ValueError("알 수 없는 성장 추천 종류")
                self.db.execute("INSERT INTO growth(day,kind,title,norm,body,action) VALUES (?,?,?,?,?,?)",(day,kind,item["title"],normalized(item["title"]),item["body"],item["action"]))
            if gift:
                cur = self.db.execute("UPDATE gifts SET title=?,norm=?,category=?,body=?,source=? WHERE day=? AND title IS NULL",
                    (gift["title"],normalized(gift["title"]),gift["category"],gift["body"],gift["source"],day))
                if cur.rowcount != 1:
                    raise ValueError("이미 생성된 선물입니다.")
    def learn(self, item_id):
        with self.db:
            self.db.execute("UPDATE knowledge SET learned=1 WHERE id=?", (item_id,))
    def claim(self, day):
        with self.db:
            self.db.execute("UPDATE gifts SET claimed=1 WHERE day=? AND title IS NOT NULL", (day,))
    def note(self, body):
        if not body.strip():
            raise ValueError("내용을 입력해 주세요.")
        with self.db:
            self.db.execute("INSERT INTO notes(created,body) VALUES (?,?)", (now().isoformat(timespec="seconds"),body.strip()))
    def stats(self):
        k = self.db.execute("SELECT COUNT(*) FROM knowledge WHERE learned=1").fetchone()[0]
        g = self.db.execute("SELECT COUNT(*) FROM gifts WHERE claimed=1").fetchone()[0]
        n = self.db.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        m,i=self.growth_stats()
        xp = k*10 + g*10 + n*5 + (m+i)*10
        return k,g,n,xp//100+1,xp%100
    def close(self):
        self.db.close()
