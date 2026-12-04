from contextlib import contextmanager
from pathlib import Path
import hashlib
import hmac
import os
import secrets
import sqlite3

ROOT = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("LINE_DB", ROOT / "line.db"))

@contextmanager
def connection():
    db = sqlite3.connect(DATABASE, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        with db:
            yield db
    finally:
        db.close()

def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 260000)
    return salt + ":" + digest.hex()

def matches(password, stored):
    return hmac.compare_digest(stored, password_hash(password, stored.split(":")[0]))

def initialize():
    with connection() as db:
        db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        # Маркер начальной загрузки. Удаленные пользователем постеры не появятся при новом запуске.
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("PRAGMA user_version").fetchone()[0] == 0:
                db.executemany("INSERT INTO users VALUES (?,?,?,?)", [
                    (1,"studio",password_hash("studio-demo"),"editor"),
                    (2,"reader",password_hash("reader-demo"),"reader")])
                db.executemany("INSERT INTO categories VALUES (?,?)", [(1,"Кинетика"),(2,"Геометрия")])
                db.executemany("INSERT INTO posters VALUES (?,?,?,?,?)", [
                    (1,1,"Прилив",1800,"tide"),(2,2,"Арка",1500,"arc")])
                db.executemany("INSERT INTO reviews (poster_id,user_id,body) VALUES (?,?,?)", [
                    (1,2,"Вблизи хорошо виден ритм тонких линий."),(2,1,"Для этой работы выбран теплый оранжевый фон.")])
                db.execute("PRAGMA user_version = 1")
