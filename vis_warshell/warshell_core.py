from __future__ import annotations

import re
from dataclasses import dataclass

MAX_N = 10

SAMPLES = {
    "Цепочка 1→2→3→4 (пути удлиняются)": (
        "0 1 0 0\n0 0 1 0\n0 0 0 1\n0 0 0 0"
    ),
    "Цикл из трёх элементов (единицы на диагонали)": (
        "0 1 0\n0 0 1\n1 0 0"
    ),
    "Произвольное отношение (5 элементов)": (
        "0 1 0 0 1\n0 0 1 0 0\n0 0 0 0 0\n1 0 0 0 0\n0 0 0 1 0"
    ),
    "Уже транзитивное (T не меняется)": "0 1 1\n0 0 1\n0 0 0",
    "Пустое отношение": "0 0 0\n0 0 0\n0 0 0",
}

PSEUDO = [
    "T := R",
    "for i from 1 to n do",
    "  for j from 1 to n do",
    "    for k from 1 to n do",
    "      T[j, k] := T[j, k] ∨ T[j, i] & T[i, k]",
    "    end for",
    "  end for",
    "end for",
]

_LINES = {
    "init": [0],
    "update": [3, 4],
    "keep": [3, 4],
    "finish": [7],
}


def pseudo_lines(kind: str) -> list:
    """Номера строк псевдокода, которые соответствуют шагу автомата."""
    return _LINES.get(kind, [])


def parse_relation(text: str):
    """Текст -> квадратная матрица отношения из 0 и 1. Бросает ValueError.

    Строка матрицы: «0 1 0», «0,1,0» или слитно «010».
    """
    rows = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if re.fullmatch(r"[01]+", line):
            rows.append([int(ch) for ch in line])
            continue
        row = []
        for tok in (t for t in re.split(r"[\s,;]+", line) if t):
            if tok not in ("0", "1"):
                raise ValueError(
                    f"Недопустимое значение «{tok}»: в матрице отношения "
                    "могут быть только 0 и 1")
            row.append(int(tok))
        rows.append(row)
    if not rows:
        raise ValueError("Матрица пуста")
    n = len(rows)
    if n > MAX_N:
        raise ValueError(f"Слишком много элементов: {n} (максимум {MAX_N})")
    for num, row in enumerate(rows, 1):
        if len(row) != n:
            raise ValueError(
                f"Строка {num}: получено {len(row)} значений, а строк {n} "
                "(матрица должна быть квадратной)")
    return rows


@dataclass
class Snapshot:
    T: list
    i: int
    j: int
    k: int        
    state: str    
    kind: str    


@dataclass
class Trace:
    R: list
    snapshots: list


def highlights(s: Snapshot) -> dict:
    """Какие ячейки подсветить (индексы с единицы)."""
    h = {"target": None, "src": set(), "pivot": None}
    if s.kind in ("update", "keep"):
        h["target"] = (s.j, s.k)
        h["src"] = {(s.j, s.i), (s.i, s.k)}
        h["pivot"] = s.i
    return h


class Controller:
    def __init__(self, R):
        self.R = R
        self.n = len(R)
        self.T = [row[:] for row in R]
        self.i = self.j = self.k = 0
        self.state = "start"
        self.done = False

    def _snap(self, kind, k=None) -> Snapshot:
        return Snapshot([row[:] for row in self.T], self.i, self.j,
                        self.k if k is None else k, self.state, kind)

    def snapshot_init(self) -> Snapshot:
        return Snapshot([row[:] for row in self.T], 0, 0, 0, self.state, "init")

    def step(self):
        """Один переход автомата. Возвращает Snapshot, если был draw."""
        n, s = self.n, self.state

        if s == "start":               
            self.T = [row[:] for row in self.R]
            self.i = 1
            self.state = "for_i"
            return None

        if s == "for_i":
            if self.i <= n:              
                self.j = 1
                self.state = "for_j"
                return None
            self.state = "finish"      
            self.done = True
            return self._snap("finish", 0)

        if s == "for_j":
            if self.j <= n:         
                self.k = 1
                self.state = "for_k"
            else:                        
                self.i += 1
                self.state = "for_i"
            return None

        if s == "for_k":
            if self.k <= n:
                i, j, k = self.i, self.j, self.k
                old = self.T[j - 1][k - 1]
                new = 1 if (old or (self.T[j - 1][i - 1]
                                    and self.T[i - 1][k - 1])) else 0
                self.T[j - 1][k - 1] = new        
                self.k += 1                       
                self.state = "wait"                 
                return self._snap("update" if new != old else "keep", k)
            self.j += 1                 
            self.state = "for_j"
            return None

        if s == "wait":                  
            self.state = "for_k"
            return None

        raise RuntimeError(f"Неизвестное состояние автомата: {s}")


def build_trace(R) -> Trace:
    """Прогоняет автомат до конца и собирает все снимки (все вызовы draw)."""
    ctrl = Controller(R)
    ctrl.step()                       
    snaps = [ctrl.snapshot_init()]
    while not ctrl.done:
        snap = ctrl.step()
        if snap is not None:
            snaps.append(snap)
    return Trace(R, snaps)