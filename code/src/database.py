"""SQLite 中每次执行保存一份独立快照，编辑用例不会改变旧报告。"""
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

DB = Path(__file__).resolve().parent / "data" / "test.db"
DEMO = "http://127.0.0.1:5000"


@contextmanager
def connect():
    with closing(sqlite3.connect(DB)) as conn:
        conn.row_factory = sqlite3.Row
        with conn:
            yield conn


def examples():
    scores = [(-1, "输入非法"), (0, "不及格"), (45, "不及格"), (59, "不及格"),
              (60, "及格"), (75, "中等"), (89, "良好"), (90, "优秀"),
              (100, "优秀"), (101, "输入非法")]
    for score, level in scores:
        yield (f"成绩判定 · {score} 分", "POST", "/grade", {"score": score},
               400 if level == "输入非法" else 200, {"grade": level},
               "等价类划分" if score in (45, 75) else "边界值分析")
    yield ("正确密码登录", "POST", "/login", {"username": "admin", "password": "123456"},
           200, {"message": "登录成功"}, "正常登录")
    yield ("错误密码被拒绝", "POST", "/login", {"username": "admin", "password": "wrong"},
           401, {"message": "账号或密码错误"}, "异常登录")
    yield ("按学号查询学生", "GET", "/student/query", {"id": "1001"},
           200, {"name": "林小雨"}, "查询已有学生")


def init():
    DB.parent.mkdir(exist_ok=True, parents=True)
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("PRAGMA user_version").fetchone()[0]:
            return
        conn.execute("""CREATE TABLE cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, method TEXT, url TEXT,
            params TEXT, status INTEGER, expected TEXT, description TEXT)""")
        conn.execute("""CREATE TABLE runs (
            id INTEGER PRIMARY KEY, created TEXT, kind TEXT, results TEXT)""")
        for name, method, path, params, status, expected, desc in examples():
            conn.execute("INSERT INTO cases VALUES(NULL,?,?,?,?,?,?,?)",
                         (name, method, DEMO + path, json.dumps(params, ensure_ascii=False),
                          status, json.dumps(expected, ensure_ascii=False), desc))
        conn.execute("PRAGMA user_version = 1")


def cases():
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM cases ORDER BY id")]


def save(case):
    with connect() as conn:
        if case.get("id"):
            conn.execute("""UPDATE cases SET name=:name, method=:method, url=:url,
                params=:params, status=:status, expected=:expected, description=:description
                WHERE id=:id""", case)
        else:
            conn.execute("""INSERT INTO cases VALUES
                (NULL,:name,:method,:url,:params,:status,:expected,:description)""", case)


def delete(case_id):
    with connect() as conn:
        conn.execute("DELETE FROM cases WHERE id=?", (case_id,))


def record(kind, results):
    with connect() as conn:
        return conn.execute("INSERT INTO runs VALUES(NULL,?,?,?)",
                            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                             kind, json.dumps(results, ensure_ascii=False))).lastrowid


def history():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT id, created, kind FROM runs ORDER BY id DESC")]


def results(run_id):
    with connect() as conn:
        row = conn.execute("SELECT results FROM runs WHERE id=?", (run_id,)).fetchone()
        return json.loads(row["results"]) if row else []
