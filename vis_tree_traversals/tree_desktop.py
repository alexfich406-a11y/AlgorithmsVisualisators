import tkinter as tk
from tkinter import messagebox, ttk

from tree_core import (MODES, PSEUDO, SAMPLES, build_trace, history, layout,
                       parse_tree, pseudo_lines, roles)

XS, YS, R, M = 48, 48, 18, 28

C_P = "#ffe08a"
C_STACK = "#a9d4ff"
C_DONE = "#2e8b57"
C_LINE = "#888888"


class Panel(ttk.Frame):
    """Одна вкладка: View + управление шагами для одного обхода."""

    def __init__(self, master, mode):
        super().__init__(master)
        self.mode = mode
        self.trace = None
        self.pos = {}
        self.idx = 0
        self.playing = False
        self._after = None
        self._lock = False
        self._build()

    def _build(self):
        self.status = ttk.Label(self, font=("TkDefaultFont", 11, "bold"))
        self.status.pack(anchor="w", padx=10, pady=(8, 0))

        outf = tk.Frame(self, bg="black", highlightbackground=C_DONE,
                        highlightthickness=2)
        outf.pack(fill="x", padx=10, pady=(6, 2))
        self.out = tk.Label(outf, bg="black", fg="white", anchor="w",
                            font=("TkDefaultFont", 18, "bold"))
        self.out.pack(fill="x", padx=10, pady=6)

        mid = ttk.Frame(self)
        mid.pack(padx=10, pady=4, anchor="w")
        tf = ttk.LabelFrame(mid, text="Дерево")
        tf.pack(side="left", padx=4, anchor="n")
        self.canvas = tk.Canvas(tf, bg="black", highlightthickness=0)
        self.canvas.pack(padx=6, pady=6)
        sf = ttk.LabelFrame(mid, text="Стек T")
        sf.pack(side="left", padx=4, anchor="n")
        self.scanvas = tk.Canvas(sf, width=92, bg="black", highlightthickness=0)
        self.scanvas.pack(padx=6, pady=6)
        pf = ttk.LabelFrame(mid, text="Псевдокод")
        pf.pack(side="left", padx=4, anchor="n")
        lines = PSEUDO[self.mode]
        self.code = tk.Text(pf, width=38, height=len(lines) + 1, bg="black",
                            fg="white", insertbackground="white",
                            font=("Courier", 11), relief="flat")
        self.code.insert("1.0", "\n".join(lines))
        self.code.tag_config("hl", background=C_P)
        self.code.config(state="disabled")
        self.code.pack(padx=6, pady=6)

        legend = ttk.Frame(self)
        legend.pack(anchor="w", padx=12)
        for color, text in ((C_P, "p — текущий указатель"),
                            (C_STACK, "узел в стеке")):
            tk.Label(legend, text="  ", bg=color, relief="solid", bd=1
                     ).pack(side="left", padx=(8, 2))
            ttk.Label(legend, text=text).pack(side="left")
        tk.Label(legend, text="  ", bg="black", highlightthickness=3,
                 highlightbackground=C_DONE, bd=0
                 ).pack(side="left", padx=(14, 2))
        ttk.Label(legend, text="число уже выведено").pack(side="left")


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
        self.speed.set(500)
        self.speed.pack(side="left")

        self.scale = tk.Scale(self, from_=0, to=0, orient="horizontal",
                              command=self.on_scale, showvalue=False)
        self.scale.pack(fill="x", padx=12, pady=(6, 8))

    def set_tree(self, tree):
        self.stop_play()
        self.trace = build_trace(tree, self.mode)
        self.pos = layout(tree)
        cols = max((c for c, _ in self.pos.values()), default=0) + 1
        depth = max((d for _, d in self.pos.values()), default=0) + 1
        w = max(220, 2 * M + (cols - 1) * XS)
        h = max(120, 2 * M + (depth - 1) * YS)
        self.canvas.config(width=w, height=h)
        self.scanvas.config(height=max(h, 30 * max(1, tree.n) + 30))
        self.scale.config(to=len(self.trace.snapshots) - 1)
        self.idx = 0
        self.refresh()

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
        tree = self.trace.tree
        n = len(self.trace.snapshots)
        ptr = f"p = {tree.where(snap.p)}"
        if self.mode == "postorder":
            ptr += f"   |   q = {tree.where(snap.q)}"
        self.status.config(
            text=f"Шаг {self.idx + 1} из {n}   |   состояние автомата: "
                 f"{snap.state}   |   {ptr}")
        done = [tree.key[v] for v in history(self.trace, self.idx)]
        self.out.config(text="Вывод обхода:  "
                             + (" ".join(map(str, done)) or "—"))
        self._draw_tree()
        self._draw_stack(snap)
        self._draw_code(snap)
        if update_scale:
            self._lock = True
            self.scale.set(self.idx)
            self._lock = False

    def _xy(self, v):
        col, depth = self.pos[v]
        return M + col * XS, M + depth * YS

    def _draw_tree(self):
        c = self.canvas
        c.delete("all")
        tree = self.trace.tree
        if tree.n == 0:
            c.create_text(110, 60, text="Дерево пустое",
                          font=("TkDefaultFont", 12), fill="white")
            return
        role = roles(self.trace, self.idx)
        done = set(history(self.trace, self.idx))
        for v in self.pos:
            x0, y0 = self._xy(v)
            for ch in (tree.left[v], tree.right[v]):
                if ch:
                    x1, y1 = self._xy(ch)
                    c.create_line(x0, y0, x1, y1, fill=C_LINE, width=2)
        for v in self.pos:
            x, y = self._xy(v)
            fill = {"p": C_P, "stack": C_STACK}.get(role.get(v), "black")
            c.create_oval(x - R, y - R, x + R, y + R, fill=fill,
                          outline=C_DONE if v in done else "#555555",
                          width=4 if v in done else 1)
            c.create_text(x, y, text=str(tree.key[v]),
                          font=("TkDefaultFont", 11, "bold"),
                          fill="black" if fill != "black" else "white")

    def _draw_stack(self, snap):
        c = self.scanvas
        c.delete("all")
        tree = self.trace.tree
        if not snap.T:
            c.create_text(46, 20, text="пусто", fill="#777777")
            return
        for i, v in enumerate(reversed(snap.T)):
            y = 8 + i * 30
            c.create_rectangle(10, y, 82, y + 26, fill=C_STACK, outline="#555555")
            c.create_text(46, y + 13, text=str(tree.key[v]),
                          font=("TkDefaultFont", 11, "bold"), fill="black")
            if i == 0:
                c.create_text(88, y + 13, text="◀", anchor="e", fill="white")

    def _draw_code(self, snap):
        self.code.config(state="normal")
        self.code.tag_remove("hl", "1.0", "end")
        for ln in pseudo_lines(self.mode, snap.kind):
            self.code.tag_add("hl", f"{ln + 1}.0", f"{ln + 1}.end")
        self.code.config(state="disabled")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Обходы бинарных деревьев — визуализатор")
        self.minsize(960, 640)
        self.panels = []
        self._build()
        self.load()
        self.bind_all("<Right>", lambda e: self._key("next"))
        self.bind_all("<Left>", lambda e: self._key("prev"))
        self.bind_all("<space>", lambda e: self._key("toggle_play"))

    def _build(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=(10, 4))
        box = ttk.LabelFrame(
            top, text="Дерево: ключ(левый,правый), «-» — пусто. "
                      "Пример: 4(2(1,3),6(5,7))")
        box.pack(side="left")
        self.txt = tk.Text(box, width=48, height=3, font=("Courier", 12),
                           bg="black", fg="white", insertbackground="white",
                           relief="flat")
        self.txt.pack(side="left", padx=6, pady=6)
        self.txt.insert("1.0", next(iter(SAMPLES.values())))
        side = ttk.Frame(box)
        side.pack(side="left", padx=6)
        self.example = ttk.Combobox(side, values=list(SAMPLES), width=34,
                                    state="readonly")
        self.example.set(next(iter(SAMPLES)))
        self.example.bind("<<ComboboxSelected>>", self.on_example)
        self.example.pack(anchor="w", pady=2)
        ttk.Button(side, text="Загрузить / начать заново",
                   command=self.load).pack(anchor="w", pady=6)
        ttk.Label(side, justify="left",
                  text="Числа — целые, узлов не больше 15.").pack(anchor="w")

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=6)
        for mode, title in MODES.items():
            panel = Panel(self.nb, mode)
            self.panels.append(panel)
            self.nb.add(panel, text=title)
        self.nb.bind("<<NotebookTabChanged>>", self.on_tab)

    def current(self):
        return self.panels[self.nb.index(self.nb.select())]

    def on_tab(self, _event=None):
        for p in self.panels:
            p.stop_play()

    def _key(self, action):
        if self.focus_get() is self.txt:
            return
        getattr(self.current(), action)()

    def on_example(self, _event=None):
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", SAMPLES[self.example.get()])
        self.load()

    def load(self):
        try:
            tree = parse_tree(self.txt.get("1.0", "end"))
        except ValueError as e:
            messagebox.showerror("Ошибка ввода", str(e))
            return
        for p in self.panels:
            p.set_tree(tree)


if __name__ == "__main__":
    App().mainloop()