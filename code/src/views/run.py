import streamlit as st
import database as db
import report as ui
from engine import execute

cases = db.cases()
ui.heading("测试执行", "按编号依次发出真实 HTTP 请求，请确认目标接口和参数。")
if not cases:
    st.info("请先在「用例管理」中创建测试用例。")
    st.stop()

with st.container(key="panel_queue"):
    mode = st.radio("执行范围", ["批量执行", "单条执行"], horizontal=True, label_visibility="collapsed")
    if mode == "单条执行":
        by_id = {c["id"]: c for c in cases}
        selected = st.selectbox("选择测试用例", list(by_id),
                                format_func=lambda i: f"TC{i:03d} · {by_id[i]['name']}")
        cases = [by_id[selected]]
    left, right = st.columns([4, 1.35], vertical_alignment="center")
    with left:
        ui.title(f"待执行用例 · {len(cases)}")
    with right:
        start = st.button("运行全部" if mode == "批量执行" else "运行用例",
                          icon=":material/play_arrow:", type="primary", use_container_width=True)
    if start:
        progress = st.progress(0)
        results = []
        for i, c in enumerate(cases, 1):
            progress.progress((i-1)/len(cases), text=f"正在执行 {i}/{len(cases)} · TC{c['id']:03d}")
            results.append(execute(c))
        st.session_state["show_run"] = db.record(mode, results)
        st.switch_page("views/reports.py")
    ui.case_table(cases)
    if mode == "单条执行":
        st.caption("请求参数")
        st.code(cases[0]["params"] or "{}", language="json")
        st.caption("预期响应")
        st.code(cases[0]["expected"] or "仅检查状态码", language=None)
