import streamlit as st
import database as db
import report as ui

cases = db.cases()
runs = db.history()
left, right = st.columns([4, 1.2], vertical_alignment="center")
with left:
    subtitle = f"用例库共 {len(cases)} 条用例"
    if runs:
        latest = runs[0]
        subtitle += f"　/　最近一次{latest['kind']} · {latest['created']}"
    ui.heading("首页概览", subtitle)
with right:
    if st.button("去执行测试", icon=":material/play_arrow:", type="primary",
                 use_container_width=True, disabled=not cases):
        st.switch_page("views/run.py")

if runs:
    data = db.results(latest["id"])
    ui.metrics(data)
    ui.charts(data)
    with st.container(key="panel_recent"):
        left, right = st.columns([4, 1.2], vertical_alignment="center")
        with left:
            ui.title(f"最近执行 · #{latest['id']:03d}")
        with right:
            if st.button("完整报告", icon=":material/arrow_outward:", use_container_width=True):
                st.session_state["show_run"] = latest["id"]
                st.switch_page("views/reports.py")
        ui.result_table(data[:6])
else:
    icon = ui.svg("M9 5H4v16h16V5h-5 M9 3h6v4H9z M8 14l3 3 5-6", 66)
    st.html(f"""<div class="intro"><div><strong>开始第一次接口测试</strong>
               <div class="sub">在「测试执行」中选择单条用例或运行全部，完成后即可在这里查看通过率和响应时间。</div>
               </div>{icon}</div>""")
    with st.container(key="panel_preview"):
        ui.title("当前测试用例")
        if cases:
            ui.case_table(cases)
        else:
            st.info("用例库为空，请到「用例管理」新建用例。")
