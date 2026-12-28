"""首页与历史报告共用的展示组件。"""
from base64 import b64encode
from html import escape
from statistics import mean

import streamlit as st


def svg(path, size=22, color="#098078"):
    icon = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="1.9" stroke-linecap="round" '
            f'stroke-linejoin="round"><path d="{path}"/></svg>')
    data = b64encode(icon.encode()).decode()
    return f'<img width="{size}" height="{size}" alt="" src="data:image/svg+xml;base64,{data}">'


def heading(title, text):
    st.html(f'<div class="heading">{title}</div><div class="sub">{escape(text)}</div>')


def title(label):
    st.html(f'<div class="block-title">{label}</div>')


def pill(value):
    return f'<span class="pill {value}">{value}</span>'


def table(headers, rows):
    header = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows)
    st.html(f'<div class="table-scroll"><table class="et"><thead><tr>{header}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def tc(case):
    return f'<span class="code-id">TC{case["id"]:03d}</span>'


def case_table(cases):
    table(["编号", "用例名称", "方法", "请求地址", "预期状态码"],
          [(tc(c), escape(c["name"]), pill(c["method"]), escape(c["url"]), c["status"])
           for c in cases])


def result_table(results):
    rows = []
    for r in results:
        badge = ('<span class="pill pass">通过</span>' if r["passed"] else
                 '<span class="pill fail">失败</span>')
        rows.append((tc(r), escape(r["name"]), pill(r["method"]), r["status"],
                     r["actual"] or "—", duration(r["ms"]), badge))
    table(["编号", "用例名称", "方法", "预期状态", "实际状态", "响应时间", "结果"], rows)


def duration(ms):
    return "—" if ms is None else f"{ms:.2f} ms"


def metrics(results):
    count = len(results)
    passed = sum(r["passed"] for r in results)
    times = [r["ms"] for r in results if r["ms"] is not None]
    avg = duration(mean(times)) if times else "—"
    stats = [
        ("执行用例", count, "#4674cc", "M9 5H5v16h14V5h-4 M9 3h6v4H9z M9 12h6 M9 16h4"),
        ("测试通过", passed, "#099476", "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M8 12l3 3 5-6"),
        ("测试失败", count-passed, "#de5967", "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M9 9l6 6M9 15l6-6"),
        ("平均响应", avg, "#8362ce", "M21 13a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 13l3-4 M10 1h4 M19 6l2-2"),
    ]
    cards = "".join(
        f'<div class="stat"><div><div class="stat-label">{label}</div>'
        f'<div class="number">{value}</div></div><div class="glyph" '
        f'style="background:{color}16">{svg(path, color=color)}</div></div>'
        for label, value, color, path in stats)
    st.html(f'<div class="cards">{cards}</div>')


def charts(results):
    import altair as alt
    import pandas as pd

    passed = sum(r["passed"] for r in results)
    rate = passed / len(results) * 100
    left, right = st.columns([4, 6])
    with left, st.container(key="panel_rate"):
        title("测试结果分布")
        st.html(f"""
        <div class="donut-layout">
          <div class="donut" style="background:conic-gradient(#12a48d {rate}%,#f1737e 0)">
            <div class="donut-core"><div class="number">{rate:.1f}%</div>
              <div class="sub">通过率</div></div>
          </div>
          <div>
            <div class="legend"><span><i class="dot" style="background:#12a48d"></i>通过</span>
              <b>{passed}</b></div>
            <div class="legend"><span><i class="dot" style="background:#f1737e"></i>失败</span>
              <b>{len(results)-passed}</b></div>
          </div>
        </div>""")
    with right, st.container(key="panel_time"):
        title("用例响应时间 · ms")
        rows = [{"编号": f"TC{r['id']:03d}", "名称": r["name"], "耗时": r["ms"],
                 "结果": "通过" if r["passed"] else "失败"} for r in results if r["ms"] is not None]
        if not rows:
            st.info("本次没有收到 HTTP 响应。")
            return
        chart = alt.Chart(pd.DataFrame(rows)).mark_bar(
            cornerRadiusTopLeft=4, cornerRadiusTopRight=4, width={"band": 0.56}
        ).encode(
            x=alt.X("编号:N", sort=None, title=None,
                    axis=alt.Axis(labelAngle=0 if len(rows) < 9 else -40, labelOverlap=True)),
            y=alt.Y("耗时:Q", title=None, scale=alt.Scale(zero=True)),
            color=alt.Color("结果:N", legend=None,
                            scale=alt.Scale(domain=["通过", "失败"], range=["#29ad9d", "#f1737e"])),
            tooltip=["编号", "名称", "结果", alt.Tooltip("耗时:Q", title="耗时 (ms)")],
        ).properties(height=210, background="#ffffff").configure_view(stroke=None).configure_axis(
            domain=False, ticks=False, labelColor="#738399", labelPadding=7, gridColor="#edf1f6")
        st.altair_chart(chart, use_container_width=True, theme=None)


def details(results, run_id):
    with st.container(key="panel_details"):
        title("执行明细")
        failed = [r for r in results if not r["passed"]]
        only_failed = st.checkbox("仅看失败用例", key=f"failed_{run_id}") if failed else False
        shown = failed if only_failed else results
        result_table(shown)
        title("请求与响应")
        options = {r["id"]: r for r in shown}
        selected = st.selectbox(
            "选择用例", list(options), index=shown.index(failed[0]) if failed else 0,
            format_func=lambda cid: f"TC{cid:03d}  ·  {options[cid]['name']}",
            key=f"item_{run_id}_{only_failed}", label_visibility="collapsed")
        r = options[selected]
        if r["error"]:
            st.error("断言失败或请求异常")
            st.text(r["error"])
        st.code(f"{r['method']} {r['url']}", language=None)
        if r["description"]:
            st.text(r["description"])
        left, right = st.columns(2)
        with left:
            st.caption("请求参数")
            st.code(r["params"] or "{}", language="json")
            st.caption(f"预期响应 · HTTP {r['status']}")
            st.code(r["expected"] or "仅检查状态码", language=None)
        with right:
            st.caption(f"实际响应 · HTTP {r['actual'] or '—'} · {duration(r['ms'])}")
            st.code(r["response"] or "（无响应内容）", language=None, wrap_lines=True)
