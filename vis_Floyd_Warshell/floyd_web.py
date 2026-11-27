import html
import time

import streamlit as st

from floyd_core import (PSEUDO, SAMPLES, build_trace, fmt, highlights,
                        parse_matrix, pseudo_lines)

st.set_page_config(page_title="Алгоритм Флойда–Уоршалла", layout="wide")

C_UPDATE, C_KEEP, C_STOP = "#8fd18f", "#ffe08a", "#ff9b9b"
C_SRC, C_PIVOT = "#a9d4ff", "rgba(128,128,128,0.22)"


def load():
    try:
        W = parse_matrix(st.session_state.text)
        trace = build_trace(W)
    except ValueError as e:
        st.session_state.error = str(e)
        return
    st.session_state.error = None
    st.session_state.trace = trace
    st.session_state.step = 1
    st.session_state.playing = False


def set_example():
    st.session_state.text = SAMPLES[st.session_state.example]
    load()


def go_first():
    st.session_state.playing = False
    st.session_state.step = 1


def go_last():
    st.session_state.playing = False
    st.session_state.step = len(st.session_state.trace.snapshots)


def go_prev():
    st.session_state.playing = False
    st.session_state.step = max(1, st.session_state.step - 1)


def go_next():
    st.session_state.playing = False
    st.session_state.step = min(len(st.session_state.trace.snapshots),
                                st.session_state.step + 1)


def toggle_play():
    n = len(st.session_state.trace.snapshots)
    if not st.session_state.playing and st.session_state.step >= n:
        st.session_state.step = 1
    st.session_state.playing = not st.session_state.playing


if "text" not in st.session_state:
    st.session_state.text = next(iter(SAMPLES.values()))
    st.session_state.example = next(iter(SAMPLES))
if "trace" not in st.session_state:
    load()
    st.session_state.setdefault("playing", False)


def matrix_html(M, target, sources, pivot, kind):
    """View: HTML-таблица с подсветкой ячеек."""
    p = len(M)
    target_color = {"update": C_UPDATE, "keep": C_KEEP, "stop": C_STOP}.get(
        kind, C_KEEP)
    td = ("padding:6px 12px;border:1px solid #999;min-width:34px;"
          "text-align:center;font-family:monospace;font-size:1.05rem;")
    th = td + "font-weight:bold;border:none;"
    rows = ["<table style='border-collapse:collapse;'><tr><td style='%s'></td>"
            % th]
    rows += [f"<td style='{th}'>{c}</td>" for c in range(1, p + 1)]
    rows.append("</tr>")
    for r in range(1, p + 1):
        rows.append(f"<tr><td style='{th}'>{r}</td>")
        for c in range(1, p + 1):
            style = td
            if pivot and (r == pivot or c == pivot):
                style += f"background:{C_PIVOT};"
            if (r, c) in sources:
                style += f"background:{C_SRC};color:#000;"
            if target == (r, c):
                style += f"background:{target_color};color:#000;"
            rows.append(f"<td style='{style}'>{fmt(M[r - 1][c - 1])}</td>")
        rows.append("</tr>")
    rows.append("</table>")
    return "".join(rows)


def code_html(kind):
    hl = set(pseudo_lines(kind))
    rows = []
    for i, line in enumerate(PSEUDO):
        bg = "background:#ffe08a;color:#000;" if i in hl else ""
        rows.append(f"<span style='display:block;{bg}'>{html.escape(line)}</span>")
    return ("<pre style='white-space:pre;font-size:0.95rem;padding:8px;"
            "border:1px solid #999;border-radius:6px'>" + "".join(rows) + "</pre>")


def legend_html():
    items = ((C_UPDATE, "T[j,k] обновлена"), (C_KEEP, "T[j,k] проверена"),
             (C_SRC, "T[j,i], T[i,k]"), (C_PIVOT, "строка и столбец i"),
             (C_STOP, "отрицательный цикл"))
    return " &nbsp; ".join(
        f"<span style='background:{c};border:1px solid #999;padding:0 10px;"
        f"margin-right:4px'>&nbsp;</span>{t}" for c, t in items)


st.sidebar.header("Входные данные")
st.sidebar.selectbox("Пример", list(SAMPLES), key="example",
                     on_change=set_example)
st.sidebar.text_area(
    "Матрица весов W (нет дуги — inf или ∞, диагональ — 0)",
    key="text", height=200)
st.sidebar.button("Загрузить / начать заново", on_click=load)
speed = st.sidebar.slider("Пауза между шагами, мс", 50, 1500, 400, 50)
if st.session_state.get("error"):
    st.sidebar.error(st.session_state.error)
st.sidebar.caption("Строка матрицы — с новой строки; числа в строке через пробел, запятую или «;». Узлов не больше 10.")

st.title("Алгоритм Флойда–Уоршалла")
trace = st.session_state.trace
n = len(trace.snapshots)

if st.session_state.pop("_advance", False):
    if st.session_state.step < n:
        st.session_state.step += 1
    else:
        st.session_state.playing = False
if st.session_state.step > n:
    st.session_state.step = n

c = st.columns([1, 1, 1, 1, 1])
c[0].button("|<< В начало", on_click=go_first, use_container_width=True)
c[1].button("< Назад", on_click=go_prev, use_container_width=True)
c[2].button("Шаг >", on_click=go_next, use_container_width=True)
c[3].button("|| Пауза" if st.session_state.playing else "> Авто",
            on_click=toggle_play, use_container_width=True)
c[4].button(">>| В конец", on_click=go_last, use_container_width=True)
st.slider("Шаг", 1, n, key="step")

snap = trace.snapshots[st.session_state.step - 1]
h = highlights(snap)

m = st.columns(3)
m[0].metric("Шаг", f"{st.session_state.step} / {n}")
m[1].metric("Состояние автомата", snap.state)
if snap.kind in ("init", "finish"):
    m[2].metric("i, j, k", "—")
else:
    m[2].metric("i, j, k", f"{snap.i}, {snap.j}, {snap.k}")

if snap.kind == "stop":
    st.error("Найден цикл отрицательной длины — алгоритм остановлен.")

left, right = st.columns([3, 2])
with left:
    st.subheader("T — длины кратчайших путей")
    st.markdown(matrix_html(snap.T, h["target"], h["T_src"], h["pivot"],
                            snap.kind), unsafe_allow_html=True)
    st.subheader("P (Π): P[j,k] — узел перед k на пути j → k")
    st.markdown(matrix_html(snap.P, h["target"], h["P_src"], h["pivot"],
                            snap.kind), unsafe_allow_html=True)
with right:
    st.subheader("Псевдокод")
    st.markdown(code_html(snap.kind), unsafe_allow_html=True)
st.markdown(legend_html(), unsafe_allow_html=True)

with st.expander("Исходная матрица W"):
    st.markdown(matrix_html(trace.W, None, set(), None, "keep"),
                unsafe_allow_html=True)

if st.session_state.playing:
    time.sleep(speed / 1000)
    st.session_state["_advance"] = True
    st.rerun()
