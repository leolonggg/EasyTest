"""选择历史批次并展示结果。"""
import json

import streamlit as st
import database as db
import report as ui

runs = db.history()
ui.heading("测试报告", f"共 {len(runs)} 次执行记录，可切换批次查看当时的用例和响应")
if not runs:
    st.info("还没有执行记录。运行一次测试后，报告将自动保存在这里。")
    st.stop()

options = {r["id"]: f"#{r['id']:03d}　{r['created']}　·　{r['kind']}" for r in runs}
if "show_run" in st.session_state:
    st.session_state["report_id"] = st.session_state.pop("show_run")
left, right = st.columns([4, 1.15], vertical_alignment="center")
run_id = left.selectbox("选择执行记录", list(options), format_func=options.get,
                        key="report_id", label_visibility="collapsed")
results = db.results(run_id)
report = dict(next(r for r in runs if r["id"] == run_id), results=results)
right.download_button("导出 JSON", json.dumps(report, ensure_ascii=False, indent=2),
                      file_name=f"EasyTest-{run_id:03d}.json", mime="application/json",
                      icon=":material/download:", use_container_width=True)
ui.metrics(results)
ui.charts(results)
ui.details(results, run_id)
