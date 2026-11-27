import html
import time

import streamlit as st

from tree_core import (MODES, PSEUDO, SAMPLES, build_trace, history, layout,
                       parse_tree, pseudo_lines, roles)

st.set_page_config(page_title="Обходы бинарных деревьев", layout="wide")

XS, YS, R, M = 48, 48, 18, 28
C_P, C_STACK, C_DONE, C_LINE = "#ffe08a", "#a9d4ff", "#2e8b57", "#888888"


def load():
    try:
        tree = parse_tree(st.session_state.text)
    except ValueError as e:
        st.session_state.error = str(e)
        return
    st.session_state.error = None
    st.session_state.traces = {m: build_trace(tree, m) for m in MODES}
    st.session_state.pos = layout(tree)
    for m in MODES:
        st.session_state[f"step_{m}"] = 1
        st.session_state[f"play_{m}"] = False


def set_example():
    st.session_state.text = SAMPLES[st.session_state.example]
    load()


def nav(mode, action):
    n = len(st.session_state.traces[mode].snapshots)
    key = f"step_{mode}"
    st.session_state[f"play_{mode}"] = False
    cur = st.session_state[key]
    st.session_state[key] = {"first": 1, "last": n,
                             "prev": max(1, cur - 1),
                             "next": min(n, cur + 1)}[action]


def toggle(mode):
    n = len(st.session_state.traces[mode].snapshots)
    if not st.session_state[f"play_{mode}"]:
        for m in MODES:                      
            st.session_state[f"play_{m}"] = False
        if st.session_state[f"step_{mode}"] >= n:
            st.session_state[f"step_{mode}"] = 1
        st.session_state[f"play_{mode}"] = True
    else:
        st.session_state[f"play_{mode}"] = False


if "text" not in st.session_state:
    st.session_state.text = next(iter(SAMPLES.values()))
    st.session_state.example = next(iter(SAMPLES))
if "traces" not in st.session_state:
    load()


def tree_svg(tree, pos, role, done):
    """View: дерево в виде SVG."""
    if tree.n == 0:
        return "<div style='padding:12px'><i>Дерево пустое</i></div>"
    cols = max(c for c, _ in pos.values()) + 1
    depth = max(d for _, d in pos.values()) + 1
    w, h = 2 * M + (cols - 1) * XS, 2 * M + (depth - 1) * YS

    def xy(v):
        return M + pos[v][0] * XS, M + pos[v][1] * YS

    parts = [f"<div style='overflow-x:auto'><svg viewBox='0 0 {w} {h}' "
             f"width='{w}' height='{h}' style='max-width:100%'>"]
    for v in pos:
        x0, y0 = xy(v)
        for ch in (tree.left[v], tree.right[v]):
            if ch:
                x1, y1 = xy(ch)
                parts.append(f"<line x1='{x0}' y1='{y0}' x2='{x1}' y2='{y1}' "
                             f"stroke='{C_LINE}' stroke-width='2'/>")
    for v in pos:
        x, y = xy(v)
        fill = {"p": C_P, "stack": C_STACK}.get(role.get(v), "#ffffff")
        stroke, sw = (C_DONE, 4) if v in done else ("#555555", 1)
        parts.append(f"<circle cx='{x}' cy='{y}' r='{R}' fill='{fill}' "
                     f"stroke='{stroke}' stroke-width='{sw}'/>")
        parts.append(f"<text x='{x}' y='{y}' text-anchor='middle' "
                     f"dominant-baseline='central' font-size='15' "
                     f"font-weight='bold' fill='#000'>{tree.key[v]}</text>")
    parts.append("</svg></div>")
    return "".join(parts)


def stack_html(tree, T):
    if not T:
        return "<i>пусто</i>"
    rows = []
    for i, v in enumerate(reversed(T)):      
        mark = " ◀" if i == 0 else ""
        rows.append(f"<div style='background:{C_STACK};color:#000;"
                    f"border:1px solid #555;text-align:center;"
                    f"font-weight:bold;padding:4px 0;margin-bottom:3px;"
                    f"width:92px'>{tree.key[v]}{mark}</div>")
    return "".join(rows)


def code_html(mode, kind):
    hl = set(pseudo_lines(mode, kind))
    rows = []
    for i, line in enumerate(PSEUDO[mode]):
        bg = f"background:{C_P};color:#000;" if i in hl else ""
        rows.append(f"<span style='display:block;{bg}'>{html.escape(line)}</span>")
    return ("<pre style='white-space:pre;font-size:0.95rem;padding:8px;"
            "border:1px solid #999;border-radius:6px'>" + "".join(rows) + "</pre>")


def legend_html():
    return (f"<span style='background:{C_P};border:1px solid #999;padding:0 10px;"
            f"margin-right:4px;color:#000'>&nbsp;</span>p — текущий указатель "
            f"&nbsp; <span style='background:{C_STACK};border:1px solid #999;"
            f"padding:0 10px;margin-right:4px'>&nbsp;</span>узел в стеке "
            f"&nbsp; <span style='border:3px solid {C_DONE};border-radius:50%;"
            f"padding:0 8px;margin-right:4px'>&nbsp;</span>число уже выведено")


def render(mode):
    trace = st.session_state.traces[mode]
    tree, n = trace.tree, len(trace.snapshots)
    key = f"step_{mode}"

    c = st.columns(5)
    c[0].button("|<< В начало", key=f"b_first_{mode}", on_click=nav,
                args=(mode, "first"), use_container_width=True)
    c[1].button("< Назад", key=f"b_prev_{mode}", on_click=nav,
                args=(mode, "prev"), use_container_width=True)
    c[2].button("Шаг >", key=f"b_next_{mode}", on_click=nav,
                args=(mode, "next"), use_container_width=True)
    c[3].button("|| Пауза" if st.session_state[f"play_{mode}"] else "> Авто",
                key=f"b_play_{mode}", on_click=toggle, args=(mode,),
                use_container_width=True)
    c[4].button(">>| В конец", key=f"b_last_{mode}", on_click=nav,
                args=(mode, "last"), use_container_width=True)
    st.slider("Шаг", 1, n, key=key)

    idx = st.session_state[key] - 1
    snap = trace.snapshots[idx]
    role = roles(trace, idx)
    done_ids = history(trace, idx)

    m = st.columns(3)
    m[0].metric("Шаг", f"{idx + 1} / {n}")
    m[1].metric("Состояние автомата", snap.state)
    ptr = f"p = {tree.where(snap.p)}"
    if mode == "postorder":
        ptr += f",  q = {tree.where(snap.q)}"
    m[2].metric("Указатели", ptr)

    shown = " ".join(str(tree.key[v]) for v in done_ids) or "—"
    st.markdown(
        f"<div style='background:#e8f5ec;color:#000;border:2px solid {C_DONE};"
        f"border-radius:8px;padding:10px 16px;margin:6px 0 12px 0;"
        f"font-size:1.7rem;font-weight:bold'>Вывод обхода: {shown}</div>",
        unsafe_allow_html=True)

    left, mid, right = st.columns([3, 1, 2])
    with left:
        st.subheader("Дерево")
        st.markdown(tree_svg(tree, st.session_state.pos, role, set(done_ids)),
                    unsafe_allow_html=True)
    with mid:
        st.subheader("Стек T")
        st.markdown(stack_html(tree, snap.T), unsafe_allow_html=True)
    with right:
        st.subheader("Псевдокод")
        st.markdown(code_html(mode, snap.kind), unsafe_allow_html=True)

    st.markdown(legend_html(), unsafe_allow_html=True)


st.sidebar.header("Входные данные")
st.sidebar.selectbox("Пример", list(SAMPLES), key="example",
                     on_change=set_example)
st.sidebar.text_area(
    "Дерево: ключ(левый,правый), «-» — пусто", key="text", height=110)
st.sidebar.button("Загрузить / начать заново", on_click=load)
speed = st.sidebar.slider("Пауза между шагами, мс", 50, 1500, 500, 50)
if st.session_state.get("error"):
    st.sidebar.error(st.session_state.error)
st.sidebar.caption("Пример записи: 4(2(1,3),6(5,7)). Числа целые, узлов не "
                   "больше 15.")

st.title("Обходы бинарных деревьев (стек вместо рекурсии)")

for mode in MODES:
    if st.session_state.pop(f"_adv_{mode}", False):
        total = len(st.session_state.traces[mode].snapshots)
        if st.session_state[f"step_{mode}"] < total:
            st.session_state[f"step_{mode}"] += 1
        else:
            st.session_state[f"play_{mode}"] = False

tabs = st.tabs(list(MODES.values()))
for tab, mode in zip(tabs, MODES):
    with tab:
        render(mode)

playing = [m for m in MODES if st.session_state.get(f"play_{m}")]
if playing:
    time.sleep(speed / 1000)
    for mode in playing:
        st.session_state[f"_adv_{mode}"] = True
    st.rerun()
