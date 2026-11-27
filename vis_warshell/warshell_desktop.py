import tkinter as tk
from tkinter import messagebox, ttk

from warshell_core import (PSEUDO, SAMPLES, build_trace, highlights,
                           parse_relation, pseudo_lines)

HEAD = 30

C_UPDATE = "#8fd18f"  
C_KEEP = "#ffe08a"    
C_SRC = "#a9d4ff"      
C_PIVOT = "#3a3a3a"  


class MatrixView(ttk.LabelFrame):
    """View: рисует одну матрицу из 0 и 1 на Canvas."""

    def __init__(self, master, title):
        super().__init__(master, text=title)
        self.canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self.canvas.pack(padx=8, pady=8)

    def draw(self, M, target=None, sources=(), pivot=None, kind="init"):
        n = len(M)
        cw, ch = (44, 32) if n <= 6 else (36, 26)
        c = self.canvas
        c.config(width=HEAD + n * cw + 2, height=HEAD + n * ch + 2)
        c.delete("all")
        font = ("TkDefaultFont", 11)
        bold = ("TkDefaultFont", 11, "bold")
        for m in range(1, n + 1):
            c.create_text(HEAD + (m - 0.5) * cw, HEAD / 2, text=str(m),
                          font=bold, fill="white")
            c.create_text(HEAD / 2, HEAD + (m - 0.5) * ch, text=str(m),
                          font=bold, fill="white")
        target_color = C_UPDATE if kind == "update" else C_KEEP
        for r in range(1, n + 1):
            for col in range(1, n + 1):
                color, text_color = "black", "white"
                if pivot and (r == pivot or col == pivot):
                    color = C_PIVOT
                if (r, col) in sources:
                    color, text_color = C_SRC, "black"
                if target == (r, col):
                    color, text_color = target_color, "black"
                x0 = HEAD + (col - 1) * cw
                y0 = HEAD + (r - 1) * ch
                c.create_rectangle(x0, y0, x0 + cw, y0 + ch, fill=color,
                                   outline="#777777")
                c.create_text(x0 + cw / 2, y0 + ch / 2,
                              text=str(M[r - 1][col - 1]), font=font,
                              fill=text_color)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Алгоритм Уоршалла — визуализатор")
        self.minsize(960, 720)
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
            top, text="Матрица отношения R (только 0 и 1, строка — с новой строки)")
        box.pack(side="left")
        self.txt = tk.Text(box, width=44, height=7, font=("Courier", 11))
        self.txt.pack(side="left", padx=6, pady=6)
        self.txt.insert("1.0", next(iter(SAMPLES.values())))
        side = ttk.Frame(box)
        side.pack(side="left", padx=6)
        self.example = ttk.Combobox(side, values=list(SAMPLES), width=44,
                                    state="readonly")
        self.example.set(next(iter(SAMPLES)))
        self.example.bind("<<ComboboxSelected>>", self.on_example)
        self.example.pack(anchor="w", pady=2)
        ttk.Button(side, text="Загрузить / начать заново",
                   command=self.load).pack(anchor="w", pady=6)
        ttk.Label(side, justify="left", text=(
            "Числа в строке: через пробел, запятую,\n«;» или слитно: 010.\n"
            "Элементов не больше 10.")).pack(anchor="w")

        self.status = ttk.Label(self, font=("TkDefaultFont", 11, "bold"))
        self.status.pack(anchor="w", padx=12, pady=(6, 0))

        mid = ttk.Frame(self)
        mid.pack(padx=10, pady=4, anchor="w")
        left = ttk.Frame(mid)
        left.pack(side="left", anchor="n")
        self.rview = MatrixView(left, "R — исходное отношение")
        self.rview.pack(side="top", padx=6, pady=2, anchor="w")
        self.tview = MatrixView(left, "T — текущая матрица (замыкание)")
        self.tview.pack(side="top", padx=6, pady=2, anchor="w")
        pf = ttk.LabelFrame(mid, text="Псевдокод")
        pf.pack(side="left", padx=10, anchor="n")
        self.code = tk.Text(pf, width=46, height=len(PSEUDO) + 1,
                            bg="black", fg="white", insertbackground="white",
                            font=("Courier", 11), relief="flat")
        self.code.insert("1.0", "\n".join(PSEUDO))
        self.code.tag_config("hl", background=C_KEEP, foreground="black")
        self.code.config(state="disabled")
        self.code.pack(padx=6, pady=6)

        legend = ttk.Frame(self)
        legend.pack(anchor="w", padx=12)
        for color, text in ((C_UPDATE, "T[j,k] стала 1"),
                            (C_KEEP, "T[j,k] проверена"),
                            (C_SRC, "T[j,i], T[i,k]"),
                            (C_PIVOT, "строка и столбец i")):
            tk.Label(legend, text="  ", bg=color, relief="solid", bd=1
                     ).pack(side="left", padx=(8, 2))
            ttk.Label(legend, text=text).pack(side="left")

        ctrl = ttk.Frame(self)
        ctrl.pack(fill="x", padx=10, pady=(10, 0))
        ttk.Button(ctrl, text="|<<", width=3, command=self.first).pack(side="left")
        ttk.Button(ctrl, text="< Назад", command=self.prev).pack(side="left", padx=2)
        ttk.Button(ctrl, text="Шаг >", command=self.next).pack(side="left", padx=2)
        self.play_btn = ttk.Button(ctrl, text="> Авто", command=self.toggle_play)
        self.play_btn.pack(side="left", padx=2)
        ttk.Button(ctrl, text=">>|", width=3, command=self.last).pack(side="left")
        ttk.Label(ctrl, text="   Пауза между шагами, мс:").pack(side="left")
        self.speed = tk.Scale(ctrl, from_=50, to=1500, orient="horizontal",
                              length=160)
        self.speed.set(300)
        self.speed.pack(side="left")

        self.scale = tk.Scale(self, from_=0, to=0, orient="horizontal",
                              command=self.on_scale, showvalue=False)
        self.scale.pack(fill="x", padx=12, pady=(6, 8))

    def on_example(self, _event=None):
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", SAMPLES[self.example.get()])
        self.load()

    def load(self):
        try:
            R = parse_relation(self.txt.get("1.0", "end"))
        except ValueError as e:
            messagebox.showerror("Ошибка ввода", str(e))
            return
        self.stop_play()
        self.trace = build_trace(R)
        self.rview.draw(R)
        self.scale.config(to=len(self.trace.snapshots) - 1)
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
        self.tview.draw(snap.T, h["target"], h["src"], h["pivot"], snap.kind)
        ijk = "—" if snap.kind in ("init", "finish") else \
            f"i = {snap.i}, j = {snap.j}, k = {snap.k}"
        self.status.config(
            text=f"Шаг {self.idx + 1} из {n}   |   состояние автомата: "
                 f"{snap.state}   |   {ijk}")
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