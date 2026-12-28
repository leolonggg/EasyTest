"""学生管理网页与示例 API。重启后还原演示数据。"""
import argparse
import secrets
from threading import Lock

from flask import Flask, render_template, request, session


def create_app(bug=False):
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.secret_key = secrets.token_bytes(32)
    app.config["SESSION_COOKIE_NAME"] = "student_demo"
    students = {"1001": "林小雨"}
    lock = Lock()

    def body():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    @app.get("/")
    def index():
        return render_template("index.html", bug=bug, username=session.get("user"))

    @app.get("/health")
    def health():
        return {"service": "easytest-student", "bug": bug}

    @app.post("/login")
    def login():
        data = body()
        if not data.get("username") or not data.get("password"):
            return {"message": "账号和密码不能为空"}, 400
        if data["username"] == "admin" and data["password"] == "123456":
            session["user"] = data["username"]
            return {"message": "登录成功"}
        return {"message": "账号或密码错误"}, 401

    @app.post("/logout")
    def logout():
        session.clear()
        return {"message": "已退出登录"}

    @app.get("/students")
    def roster():
        with lock:
            return [{"id": sid, "name": name} for sid, name in students.items()]

    @app.post("/student/add")
    def add():
        data = body()
        sid, name = data.get("id"), data.get("name")
        if not all(isinstance(v, str) and v.strip() for v in (sid, name)):
            return {"message": "学号和姓名不能为空"}, 400
        with lock:
            if sid in students:
                return {"message": "学号已存在"}, 409
            students[sid] = name
        return {"message": "添加成功"}, 201

    @app.get("/student/query")
    def query():
        sid = request.args.get("id")
        with lock:
            if sid not in students:
                return {"message": "学生不存在"}, 404
            return {"id": sid, "name": students[sid]}

    @app.post("/student/delete")
    def delete():
        sid = body().get("id")
        with lock:
            if not isinstance(sid, str) or sid not in students:
                return {"message": "学生不存在"}, 404
            del students[sid]
        return {"message": "删除成功"}

    @app.post("/grade")
    def grade():
        score = body().get("score")
        if type(score) is not int or not 0 <= score <= 100:
            return {"grade": "输入非法"}, 400
        # 用 --bug 演示把 60 分错判为不及格的情况。
        cutoff = 61 if bug else 60
        for minimum, level in [(90, "优秀"), (80, "良好"), (70, "中等"),
                               (cutoff, "及格"), (0, "不及格")]:
            if score >= minimum:
                return {"grade": level}

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bug", action="store_true")
    create_app(parser.parse_args().bug).run(host="127.0.0.1", port=5000)
