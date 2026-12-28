from html import escape

import streamlit as st

import database as db
import report as ui
from engine import validate


@st.dialog("用例信息", width="large")
def editor(original):
    case = original.copy()
    with st.form("case_form"):
        case["name"] = st.text_input("用例名称", case.get("name", ""), placeholder="例如：查询学生")
        left, right = st.columns([1, 3])
        methods = ["GET", "POST"]
        case["method"] = left.selectbox("请求方法", methods, index=methods.index(case.get("method", "GET")))
        case["url"] = right.text_input("请求地址", case.get("url", ""), placeholder=db.DEMO + "/student/query")
        case["params"] = st.text_area("请求参数 · JSON 对象（GET 查询参数 / POST 请求体）",
                                      case.get("params", "{}"), height=85)
        left, right = st.columns([1, 3])
        case["status"] = left.number_input("预期状态码", 100, 599, case.get("status", 200))
        case["expected"] = right.text_input("预期响应（可选）", case.get("expected", ""),
                                             placeholder='例如：{"name":"林小雨"} 或 林小雨')
        st.caption("JSON 对象按字段精确匹配，普通文本检查是否包含。留空只校验状态码。")
        case["description"] = st.text_input("用例说明（可选）", case.get("description", ""))
        if st.form_submit_button("保存用例", type="primary"):
            for key in ("name", "url", "params", "expected"):
                case[key] = case[key].strip()
            try:
                validate(case)
            except ValueError as exc:
                st.error(str(exc))
                return
            db.save(case)
            st.session_state["notice"] = "用例已保存"
            st.rerun()


@st.dialog("删除用例")
def confirm(case):
    st.text(f"确定删除「{case['name']}」？历史报告将保留。")
    if st.button("确认删除", type="primary"):
        db.delete(case["id"])
        st.session_state["notice"] = "用例已删除"
        st.rerun()


cases = db.cases()
if "notice" in st.session_state:
    st.toast(st.session_state.pop("notice"))
left, right = st.columns([4, 1.1], vertical_alignment="center")
with left:
    ui.heading("用例管理", f"共 {len(cases)} 条用例，按创建顺序执行")
with right:
    if st.button("新建用例", icon=":material/add:", type="primary", use_container_width=True):
        editor({})

with st.container(key="panel_cases"):
    search, method = st.columns([3, 1])
    query = search.text_input("搜索", label_visibility="collapsed", placeholder="搜索名称、编号或地址").strip().lower()
    choice = method.selectbox("请求方法", ["全部方法", "GET", "POST"], label_visibility="collapsed")
    shown = [c for c in cases if choice in ("全部方法", c["method"])
             and query in f"tc{c['id']:03d} {c['name']} {c['url']}".lower()]
    if not shown:
        st.info("没有匹配的用例。请调整筛选条件或新建用例。")
    for c in shown:
        name, url, edit, delete = st.columns([3.2, 4, 1.1, 1], vertical_alignment="center")
        name.html(f'{ui.tc(c)}　{escape(c["name"])}')
        url.html(f'<div class="sub">{ui.pill(c["method"])}　{escape(c["url"])}</div>')
        if edit.button("编辑", key=f"edit{c['id']}", help="查看或修改用例"):
            editor(c)
        if delete.button("删除", key=f"delete{c['id']}", type="tertiary"):
            confirm(c)
