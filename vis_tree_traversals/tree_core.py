
from __future__ import annotations

import re
from dataclasses import dataclass

MAX_NODES = 15

MODES = {
    "inorder": "Симметричный обход",
    "preorder": "Прямой обход",
    "postorder": "Обратный обход",
}

SAMPLES = {
    "Полное дерево (7 узлов)": "4(2(1,3),6(5,7))",
    "Произвольное дерево (9 узлов)": "8(3(1,6(4,7)),10(-,14(13,-)))",
    "Цепочка влево (4 узла)": "4(3(2(1,-),-),-)",
    "Цепочка вправо (4 узла)": "1(-,2(-,3(-,4)))",
    "Один узел": "5",
    "Пустое дерево": "-",
}

PSEUDO = {
    "inorder": [
        "T := ∅; p := r",
        "repeat",
        "  if p = nil then",
        "    p ← T",
        "    yield p.key",
        "    p := p.r",
        "  else",
        "    p → T",
        "    p := p.l",
        "  end if",
        "until T = ∅ & p = nil",
    ],
    "preorder": [
        "T := ∅; p := r",
        "repeat",
        "  if p = nil then",
        "    p ← T",
        "    p := p.r",
        "  else",
        "    yield p.key",
        "    p → T",
        "    p := p.l",
        "  end if",
        "until T = ∅ & p = nil",
    ],
    "postorder": [
        "T := ∅; p := r; q := nil",
        "repeat",
        "  if p ≠ nil then",
        "    p → T",
        "    p := p.l",
        "  else",
        "    if top(T).r ≠ nil & top(T).r ≠ q then",
        "      p := top(T).r",
        "    else",
        "      q ← T",
        "      yield q.key",
        "    end if",
        "  end if",
        "until T = ∅ & p = nil",
    ],
}

_LINES = {
    "inorder": {"init": [0], "pop_yield": [3, 4, 5], "push": [7, 8],
                "finish": [10]},
    "preorder": {"init": [0], "pop": [3, 4], "visit_push": [6, 7, 8],
                 "finish": [10]},
    "postorder": {"init": [0], "push": [3, 4], "go_right": [6, 7],
                  "yield": [9, 10], "finish": [13]},
}


def pseudo_lines(mode: str, kind: str) -> list:
    """Номера строк псевдокода, которые соответствуют шагу автомата."""
    return _LINES[mode].get(kind, [])


@dataclass
class Tree:
    key: list      
    left: list
    right: list
    root: int
    n: int

    def label(self, v: int) -> str:
        return "nil" if v == 0 else str(self.key[v])

    def where(self, v: int) -> str:
        return "nil" if v == 0 else f"узел {self.key[v]}"


_TOKEN = re.compile(r"\s*(\(|\)|,|-?\d+|nil|-)", re.I)


def _tokenize(text: str) -> list:
    text = text.strip()
    tokens, pos = [], 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            bad = text[pos:].lstrip()[0]
            raise ValueError(f"Неожиданный символ «{bad}» в описании дерева")
        tokens.append(m.group(1).lower())
        pos = m.end()
    return tokens


def parse_tree(text: str) -> Tree:
    """Запись вида 4(2(1,3),6(5,7)): ключ(левый,правый); «-» или nil — пусто.

    Бросает ValueError с понятным сообщением.
    """
    tokens = _tokenize(text)
    if not tokens:
        raise ValueError("Введите дерево. Пустое дерево записывается как «-».")
    key, left, right = [0], [0], [0]
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def expect(sym):
        nonlocal pos
        if peek() != sym:
            found = f", найдено «{peek()}»" if peek() else ", но запись закончилась"
            raise ValueError(f"Ожидалось «{sym}»{found}")
        pos += 1

    def parse_node():
        nonlocal pos
        t = peek()
        if t is None or t in (",", ")"):
            return 0                    
        if t in ("-", "nil"):
            pos += 1
            return 0
        if t == "(":
            raise ValueError("Перед «(» должен стоять число — ключ узла")
        pos += 1
        v = len(key)
        if v > MAX_NODES:
            raise ValueError(f"Слишком много узлов (максимум {MAX_NODES})")
        key.append(int(t))
        left.append(0)
        right.append(0)
        if peek() == "(":
            pos += 1
            l = parse_node()
            expect(",")
            r = parse_node()
            expect(")")
            left[v], right[v] = l, r
        return v

    root = parse_node()
    if pos != len(tokens):
        raise ValueError(f"Лишние символы после описания дерева: «{tokens[pos]}»")
    return Tree(key, left, right, root, len(key) - 1)


def layout(tree: Tree) -> dict:
    """Координаты узлов: v -> (столбец, глубина). Столбец = номер при
    симметричном обходе, поэтому рёбра не пересекаются."""
    pos, stack = {}, []
    p, d, col = tree.root, 0, 0
    while stack or p:
        if p:
            stack.append((p, d))
            p = tree.left[p]
            d += 1
        else:
            p, d0 = stack.pop()
            pos[p] = (col, d0)
            col += 1
            p = tree.right[p]
            d = d0 + 1
    return pos


@dataclass
class Snapshot:
    kind: str      
    state: str      
    p: int         
    q: int          
    T: list        
    x: int        
    out_node: int  
    note: str


@dataclass
class Trace:
    tree: Tree
    mode: str
    snapshots: list


def history(trace: Trace, idx: int) -> list:
    """Узлы, числа которых выведены к шагу idx (в порядке вывода)."""
    return [s.out_node for s in trace.snapshots[:idx + 1] if s.out_node]


def roles(trace: Trace, idx: int) -> dict:
    """Заливка узлов на шаге idx: 'p' — текущий указатель, 'stack' — в стеке."""
    s = trace.snapshots[idx]
    r = {v: "stack" for v in s.T}
    if s.p:
        r[s.p] = "p"
    return r


class Controller:
    def __init__(self, tree: Tree, mode: str):
        if mode not in MODES:
            raise ValueError(f"Неизвестный обход: {mode}")
        self.t = tree
        self.mode = mode
        self.p = self.q = self.x = 0
        self.T = []
        self.state = "start"
        self.done = False

    def _draw(self, kind, note, ptr, out_node=0) -> Snapshot:
        """Переход с эффектом draw(...) и уходом в wait."""
        self.state = "wait"
        return Snapshot(kind, "wait", ptr, self.q, self.T[:], self.x,
                        out_node, note)

    def snapshot_init(self) -> Snapshot:
        t = self.t
        note = ("После перехода start: T := ∅, x := 0, p := root"
                + (", q := nil. " if self.mode == "postorder" else ". "))
        note += ("Дерево пустое: p = nil и T = ∅, обход сразу завершится."
                 if t.n == 0 else f"Указатель p стоит на корне ({t.where(self.p)}).")
        return Snapshot("init", self.state, self.p, self.q, [], 0, 0, note)

    def step(self):
        """Один переход автомата. Возвращает Snapshot, если был draw."""
        t, s = self.t, self.state

        if s == "start":                
            self.T, self.x, self.p, self.q = [], 0, t.root, 0
            self.state = "loop"
            return None

        if s == "wait":                 
            self.state = "loop"
            return None

        if s != "loop":
            raise RuntimeError(f"Неизвестное состояние автомата: {s}")

        if not self.T and self.p == 0:  
            self.state = "finish"
            self.done = True
            return Snapshot("finish", "finish", 0, self.q, [], self.x, 0,
                            "T пуст и p = nil: обход завершён.")

        m = self.mode
        if m == "inorder":
            if self.p == 0:             
                v = self.T.pop()
                self.x = t.key[v]
                self.p = t.right[v]
                note = (f"p = nil, стек не пуст: извлекаем из стека узел "
                        f"{t.key[v]}, выводим x := {t.key[v]} и идём в правое "
                        f"поддерево: p := p.r ({t.where(self.p)}).")
                return self._draw("pop_yield", note, self.p, v)
            v = self.p                  
            self.T.append(v)
            self.p = t.left[v]
            note = (f"p ≠ nil (узел {t.key[v]}): кладём узел в стек и идём в "
                    f"левое поддерево: p := p.l ({t.where(self.p)}).")
            return self._draw("push", note, self.p)

        if m == "preorder":
            if self.p == 0:             
                v = self.T.pop()
                self.p = t.right[v]
                note = (f"p = nil, стек не пуст: извлекаем из стека узел "
                        f"{t.key[v]} (левое поддерево обойдено) и идём в "
                        f"правое: p := p.r ({t.where(self.p)}).")
                return self._draw("pop", note, self.p)
            v = self.p                 
            self.x = t.key[v]
            self.T.append(v)
            self.p = t.left[v]
            note = (f"p ≠ nil (узел {t.key[v]}): выводим x := {t.key[v]}, "
                    f"кладём узел в стек и идём влево: p := p.l "
                    f"({t.where(self.p)}).")
            return self._draw("visit_push", note, self.p, v)

        if self.p != 0:                
            v = self.p
            self.T.append(v)
            self.p = t.left[v]
            note = (f"p ≠ nil (узел {t.key[v]}): кладём узел в стек и идём "
                    f"влево: p := p.l ({t.where(self.p)}).")
            return self._draw("push", note, self.p)
        top = self.T[-1]
        r = t.right[top]
        if r != 0 and r != self.q:      
            self.p = r
            note = (f"p = nil. У верхнего узла стека {t.key[top]} есть правый "
                    f"потомок {t.key[r]}, он ещё не выведен (≠ q): идём "
                    f"вправо, p := top(T).r.")
            return self._draw("go_right", note, self.p)
        why = ("у него нет правого потомка" if r == 0 else
               "его правое поддерево уже выведено (top(T).r = q)")
        self.q = self.T.pop()
        self.x = t.key[self.q]
        note = (f"p = nil. Верхний узел стека {t.key[self.q]}: {why}. "
                f"Извлекаем его, q := {t.key[self.q]}, выводим "
                f"x := {t.key[self.q]}.")
        return self._draw("yield", note, self.q, self.q)


def build_trace(tree: Tree, mode: str) -> Trace:
    """Прогоняет автомат до конца и собирает все вызовы draw."""
    ctrl = Controller(tree, mode)
    ctrl.step()                      
    snaps = [ctrl.snapshot_init()]
    while not ctrl.done:
        snap = ctrl.step()
        if snap is not None:
            snaps.append(snap)
    return Trace(tree, mode, snaps)
