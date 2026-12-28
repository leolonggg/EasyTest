"""从根目录运行 python -m unittest discover -s src/tests。"""
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import database as db
from demo.student_system import create_app
from engine import check_response, execute, validate


@contextmanager
def server(bug=False):
    httpd = make_server("127.0.0.1", 0, create_app(bug))
    worker = Thread(target=httpd.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}"
    finally:
        httpd.shutdown()
        worker.join()
        httpd.server_close()


class PlatformTests(unittest.TestCase):
    def setUp(self):
        from uuid import uuid4
        path = db.DB.with_name(f"unittest-{uuid4().hex}.db")
        self.addCleanup(path.unlink, missing_ok=True)
        change = patch.object(db, "DB", path)
        change.start()
        self.addCleanup(change.stop)
        db.init()
        self.case = db.cases()[4]

    def test_all_examples_over_http(self):
        with server() as url:
            results = [execute(dict(c, url=c["url"].replace(db.DEMO, url))) for c in db.cases()]
        self.assertEqual(len(results), 13)
        self.assertTrue(all(r["passed"] for r in results), results)
        self.assertEqual(results[-2]["actual"], 401)
        self.assertEqual(results[-1]["method"], "GET")

    def test_bug_and_regression(self):
        with server(bug=True) as url:
            result = execute(dict(self.case, url=url + "/grade"))
        self.assertFalse(result["passed"])
        self.assertIn("不及格", result["error"])
        with server() as url:
            result = execute(dict(self.case, url=url + "/grade"))
        self.assertTrue(result["passed"])

    def test_crud_and_snapshot(self):
        case = dict(self.case, name="临时用例")
        del case["id"]
        db.save(case)
        saved = db.cases()[-1]
        self.assertEqual(saved["name"], "临时用例")
        run_id = db.record("单条执行", [saved])
        db.save(dict(saved, name="已修改"))
        self.assertEqual(db.cases()[-1]["name"], "已修改")
        db.delete(saved["id"])
        self.assertEqual(db.results(run_id), [saved])
        self.assertEqual(db.history()[0]["id"], run_id)
        for item in db.cases():
            db.delete(item["id"])
        db.init()
        self.assertEqual(db.cases(), [])

    def test_validation(self):
        for bad in [dict(name=""), dict(params="[]"), dict(params='{"x":NaN}'),
                    dict(url="file:///demo"), dict(expected="{"), dict(status=600),
                    dict(method="GET", params='{"key":{}}')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate(dict(self.case, **bad))

    def test_assertions(self):
        self.assertTrue(check_response('{"grade":"及格"}', '{"grade":"不及格"}'))
        self.assertFalse(check_response('{"a":1}', '{"a":1,"b":2}'))
        self.assertTrue(check_response('{"a":1}', '{"a":true}'))
        self.assertTrue(check_response('{"a":1}', 'not json'))
        self.assertTrue(check_response('{"a":1}', '{}'))
        self.assertFalse(check_response("成功", "登录成功"))
        self.assertTrue(check_response("失败", "登录成功"))
        self.assertFalse(check_response("", "任意"))

    def test_status_mismatch(self):
        with server() as url:
            result = execute(dict(self.case, url=url + "/grade", status=400))
        self.assertFalse(result["passed"])
        self.assertIn("实际 200", result["error"])

    def test_connection_errors(self):
        import requests
        for error in (requests.Timeout, requests.ConnectionError):
            with patch("engine.requests.request", side_effect=error):
                result = execute(self.case)
                self.assertFalse(result["passed"])
                self.assertIsNone(result["ms"])
                self.assertIsNone(result["actual"])

    def test_student_home_and_session(self):
        client = create_app(bug=True).test_client()
        page = client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("缺陷模式", page.text)
        self.assertIn('id="signin"', page.text)
        self.assertEqual(client.post("/login", json={"username": "admin", "password": "wrong"}).status_code, 401)
        self.assertEqual(client.post("/login", json={"username": "admin", "password": "123456"}).status_code, 200)
        self.assertIn('id="logout"', client.get("/").text)
        self.assertEqual(client.post("/logout").status_code, 200)
        self.assertIn('id="signin"', client.get("/").text)

    def test_student_operations(self):
        client = create_app().test_client()
        data = {"id": "1002", "name": "李明"}
        initial = client.get("/students").json
        self.assertEqual(initial, [{"id": "1001", "name": "林小雨"}])
        self.assertEqual(client.post("/student/add", json=data).status_code, 201)
        self.assertEqual(client.get("/students").json, initial + [data])
        self.assertEqual(client.post("/student/add", json=data).status_code, 409)
        self.assertEqual(client.get("/student/query?id=1002").json, data)
        self.assertEqual(client.post("/student/delete", json=data).status_code, 200)
        self.assertEqual(client.get("/students").json, initial)
        self.assertEqual(client.get("/student/query?id=1002").status_code, 404)
        self.assertEqual(client.post("/grade", json={"score": True}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
