import tkinter as tk
from tkinter import messagebox, ttk

from floyd_core import (PSEUDO, SAMPLES, build_trace, fmt, highlights,
                        parse_matrix, pseudo_lines)

HEAD = 30

C_UPDATE = "#8fd18f"
C_KEEP = "#ffe08a"
C_STOP = "#ff9b9b"
C_SRC = "#a9d4ff"
C_PIVOT = "#ececec"


class MatrixView(ttk.LabelFrame):
    """View: рисует одну матрицу на Canvas."""

    def __init__(self, master, title):
        super().__init__(master, text=title)
        self.canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self.canvas.pack(padx=8, pady=8)

    def draw(self, M, target, sources, pivot, kind):
        p = len(M)
        CELL_W, CELL_H = (58, 34) if p <= 6 else (46, 26)
        c = self.canvas
        c.config(width=HEAD + p * CELL_W + 2, height=HEAD + p * CELL_H + 2)
        c.delete("all")
        font = ("TkDefaultFont", 11)
        bold = ("TkDefaultFont", 11, "bold")
        for n in range(1, p + 1):
            c.create_text(HEAD + (n - 0.5) * CELL_W, HEAD / 2,
                          text=str(n), font=bold, fill="white")
            c.create_text(HEAD / 2, HEAD + (n - 0.5) * CELL_H,
                          text=str(n), font=bold, fill="white")
        target_color = {"update": C_UPDATE, "keep": C_KEEP,
                        "stop": C_STOP}.get(kind, C_KEEP)
        for r in range(1, p + 1):
            for col in range(1, p + 1):
                color = "black"
                text_color = "white"
                if pivot and (r == pivot or col == pivot):
                    color = C_PIVOT
                    text_color = "black"
                if (r, col) in sources:
                    color = C_SRC
                    text_color = "black"
                if target == (r, col):
                    color = target_color
                    text_color = "black"
                x0 = HEAD + (col - 1) * CELL_W
                y0 = HEAD + (r - 1) * CELL_H
                c.create_rectangle(x0, y0, x0 + CELL_W, y0 + CELL_H,
                                   fill=color, outline="#999999")
                c.create_text(x0 + CELL_W / 2, y0 + CELL_H / 2,
                              text=fmt(M[r - 1][col - 1]), font=font,
                              fill=text_color)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Алгоритм Флойда–Уоршалла — визуализатор")
        self.minsize(1180, 760)
        self.trace = None
        self.idx = 0
        self.playing = False
        self._after = None
        self._lock = False
        self._build()
        self.load()
        self.bind_all("<Right>", lambda e: self._key(self.next))
        self.bind_all("<Left>", lambda e: self._key(self.prev))
        self.bind_all("<space>", lambda e: self._key(self.toggle_play))

    def _build(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=(10, 4))
        box = ttk.LabelFrame(
            top, text="Матрица весов W (нет дуги — inf или ∞, диагональ — 0)")
        box.pack(side="left")
        self.txt = tk.Text(box, width=44, height=7, font=("Courier", 11),
                           bg="black", fg="white", insertbackground="white",
                           relief="flat")
        self.txt.pack(side="left", padx=6, pady=6)
        self.txt.insert("1.0", next(iter(SAMPLES.values())))
        side = ttk.Frame(box)
        side.pack(side="left", padx=6)
        self.example = ttk.Combobox(side, values=list(SAMPLES), width=36,
                                    state="readonly")
        self.example.set(next(iter(SAMPLES)))
        self.example.bind("<<ComboboxSelected>>", self.on_example)
        self.example.pack(anchor="w", pady=2)
        ttk.Button(side, text="Загрузить / начать заново",
                   command=self.load).pack(anchor="w", pady=6)
        ttk.Label(side, justify="left", text=(
            "Строка матрицы — с новой строки.\n"
            "Числа в строке: через пробел, запятую или «;».\n"
            "Узлов не больше 10.")).pack(anchor="w")

        self.status = ttk.Label(self, font=("TkDefaultFont", 11, "bold"))
        self.status.pack(anchor="w", padx=12, pady=(6, 0))

        mid = ttk.Frame(self)
        mid.pack(padx=10, pady=4, anchor="w")
        left = ttk.Frame(mid)
        left.pack(side="left", anchor="n")
        self.tview = MatrixView(left, "T — длины кратчайших путей")
        self.tview.pack(side="top", padx=6, pady=2, anchor="w")
        self.pview = MatrixView(
            left, "P (Π): P[j,k] — узел перед k на кратчайшем пути j → k")
        self.pview.pack(side="top", padx=6, pady=2, anchor="w")
        pf = ttk.LabelFrame(mid, text="Псевдокод")
        pf.pack(side="left", padx=10, anchor="n")
        self.code = tk.Text(pf, width=50, height=len(PSEUDO) + 1, bg="black",
                            fg="white", insertbackground="white",
                            font=("Courier", 11), relief="flat")
        self.code.insert("1.0", "\n".join(PSEUDO))
        self.code.tag_config("hl", background=C_KEEP, foreground="black")
        self.code.config(state="disabled")
        self.code.pack(padx=6, pady=6)

        legend = ttk.Frame(self)
        legend.pack(anchor="w", padx=12)
        for color, text in ((C_UPDATE, "T[j,k] обновлена"),
                            (C_KEEP, "T[j,k] проверена"),
                            (C_SRC, "T[j,i], T[i,k]"),
                            (C_PIVOT, "строка и столбец i"),
                            (C_STOP, "отрицательный цикл")):
            tk.Label(legend, text="  ", bg=color, relief="solid", bd=1
                     ).pack(side="left", padx=(8, 2))
            ttk.Label(legend, text=text).pack(side="left")

        ctrl = ttk.Frame(self)
        ctrl.pack(fill="x", padx=10)
        ttk.Button(ctrl, text="|<<", width=3, command=self.first).pack(side="left")
        ttk.Button(ctrl, text="< Назад", command=self.prev).pack(side="left", padx=2)
        ttk.Button(ctrl, text="Шаг >", command=self.next).pack(side="left", padx=2)
        self.play_btn = ttk.Button(ctrl, text="> Авто", command=self.toggle_play)
        self.play_btn.pack(side="left", padx=2)
        ttk.Button(ctrl, text=">>|", width=3, command=self.last).pack(side="left")
        ttk.Label(ctrl, text="   Пауза между шагами, мс:").pack(side="left")
        self.speed = tk.Scale(ctrl, from_=50, to=1500, orient="horizontal",
                              length=160)
        self.speed.set(400)
        self.speed.pack(side="left")

        self.scale = tk.Scale(self, from_=0, to=0, orient="horizontal",
                              command=self.on_scale, showvalue=False)
        self.scale.pack(fill="x", padx=12, pady=(6, 0))


    def on_example(self, _event=None):
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", SAMPLES[self.example.get()])
        self.load()

    def load(self):
        try:
            W = parse_matrix(self.txt.get("1.0", "end"))
        except ValueError as e:
            messagebox.showerror("Ошибка ввода", str(e))
            return
        self.stop_play()
        self.trace = build_trace(W)
        n = len(self.trace.snapshots)
        self.scale.config(to=n - 1)
        self.idx = 0
        self.refresh()

    def _key(self, action):
        if self.focus_get() is self.txt:
            return
        action()

    def first(self):
        self.stop_play()
        self.idx = 0
        self.refresh()

    def last(self):
        self.stop_play()
        self.idx = len(self.trace.snapshots) - 1
        self.refresh()

    def prev(self):
        self.stop_play()
        if self.idx > 0:
            self.idx -= 1
            self.refresh()

    def next(self):
        self.stop_play()
        self._advance()

    def _advance(self):
        if self.idx < len(self.trace.snapshots) - 1:
            self.idx += 1
            self.refresh()
            return True
        return False

    def on_scale(self, value):
        if self._lock:
            return
        self.idx = int(float(value))
        self.refresh(update_scale=False)

    def toggle_play(self):
        if self.playing:
            self.stop_play()
            return
        if self.idx >= len(self.trace.snapshots) - 1:
            self.idx = 0
            self.refresh()
        self.playing = True
        self.play_btn.config(text="|| Пауза")
        self._loop()

    def _loop(self):
        if not self.playing:
            return
        if self._advance():
            self._after = self.after(int(self.speed.get()), self._loop)
        else:
            self.stop_play()

    def stop_play(self):
        self.playing = False
        self.play_btn.config(text="> Авто")
        if self._after is not None:
            self.after_cancel(self._after)
            self._after = None


    def refresh(self, update_scale=True):
        snap = self.trace.snapshots[self.idx]
        n = len(self.trace.snapshots)
        h = highlights(snap)
        self.tview.draw(snap.T, h["target"], h["T_src"], h["pivot"], snap.kind)
        self.pview.draw(snap.P, h["target"], h["P_src"], h["pivot"], snap.kind)
        ijk = "—" if snap.kind in ("init", "finish") else \
            f"i = {snap.i}, j = {snap.j}, k = {snap.k}"
        self.status.config(
            text=f"Шаг {self.idx + 1} из {n}   |   состояние автомата: "
                 f"{snap.state}   |   {ijk}"
                 + ("   |   найден цикл отрицательной длины"
                    if snap.kind == "stop" else ""))
        self.code.config(state="normal")
        self.code.tag_remove("hl", "1.0", "end")
        for ln in pseudo_lines(snap.kind):
            self.code.tag_add("hl", f"{ln + 1}.0", f"{ln + 1}.end")
        self.code.config(state="disabled")
        if update_scale:
            self._lock = True
            self.scale.set(self.idx)
            self._lock = False


if __name__ == "__main__":
    App().mainloop()
