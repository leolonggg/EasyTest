from pathlib import Path

import requests
import streamlit as st

import database as db
from report import svg

st.set_page_config(page_title="EasyTest", page_icon=":material/fact_check:", layout="wide")
st.html(Path(__file__).with_name("style.css"))
db.init()

pages = [
    st.Page("views/home.py", title="首页概览", icon=":material/grid_view:", default=True),
    st.Page("views/cases.py", title="用例管理", icon=":material/fact_check:"),
    st.Page("views/run.py", title="测试执行", icon=":material/play_circle:"),
    st.Page("views/reports.py", title="测试报告", icon=":material/insert_chart:"),
]
current = st.navigation(pages, position="hidden")


def demo_status():
    try:
        response = requests.get(db.DEMO + "/health", timeout=0.5, allow_redirects=False)
        info = response.json()
        if isinstance(info, dict) and info.get("service") == "easytest-student":
            return ("#dc8d22", "缺陷模式") if info.get("bug") else ("#0ba58a", "在线")
    except (requests.RequestException, ValueError):
        pass
    return "#94a3b8", "离线"


with st.sidebar:
    logo = svg("M4 12l5 5L20 6 M12 19l8-8", 25, "#ffffff")
    st.html(f"""<div class="brand"><div class="mark" style="color:white">{logo}</div>
                <div>EasyTest<div class="mini">接口测试平台</div></div></div>
                <div class="nav-title">工作台</div>""")
    for page in pages:
        st.page_link(page, use_container_width=True)
    color, label = demo_status()
    st.html(f"""<div class="service"><i class="dot" style="background:{color}"></i>
                示例服务 · {label}<div style="margin-top:8px">
                <a href="{db.DEMO}" target="_blank" rel="noopener">打开学生管理系统 ↗</a>
                </div></div>""")

current.run()
