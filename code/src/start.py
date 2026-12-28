"""在本机同时启动示例 API 和测试平台。"""
import argparse
import subprocess
import sys
from pathlib import Path
from threading import Thread

from werkzeug.serving import make_server
from demo.student_system import create_app


def main():
    parser = argparse.ArgumentParser(description="EasyTest")
    parser.add_argument("--bug", action="store_true", help="演示 60 分边界错误")
    args = parser.parse_args()
    server = make_server("127.0.0.1", 5000, create_app(args.bug), threaded=True)
    Thread(target=server.serve_forever, daemon=True).start()
    print("学生管理系统  http://127.0.0.1:5000", flush=True)
    print("EasyTest  http://127.0.0.1:8501   (Ctrl+C 退出)", flush=True)
    try:
        return subprocess.call(
            [sys.executable, "-m", "streamlit", "run", "src/app.py",
             "--server.port=8501", "--server.address=127.0.0.1"],
            cwd=Path(__file__).resolve().parents[1],
        )
    except KeyboardInterrupt:
        return 0
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    sys.exit(main())
