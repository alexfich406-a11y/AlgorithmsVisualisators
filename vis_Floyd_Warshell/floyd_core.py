
from __future__ import annotations

import re
from dataclasses import dataclass

INF = float("inf")
MAX_P = 10  

SAMPLES = {
    "Пример 1 (4 узла)": "0 3 inf 7\n8 0 2 inf\n5 inf 0 1\n2 inf inf 0",
    "Пример 2 (цикл отрицательной длины)": "0 1 inf\ninf 0 -1\n-1 inf 0",
    "Пример 3 (5 узлов, отрицательные дуги)": (
        "0 3 8 inf -4\n"
        "inf 0 inf 1 7\n"
        "inf 4 0 inf inf\n"
        "2 inf -5 0 inf\n"
        "inf inf inf 6 0"
    ),
}

_INF_TOKENS = {"inf", "+inf", "infinity", "∞", "+∞", "oo", "-", "none", "nil"}


def _parse_value(token: str):
    t = token.strip().lower()
    if t in _INF_TOKENS:
        return INF
    try:
        v = float(t)
    except ValueError:
        raise ValueError(f"Не удалось прочитать число «{token}»") from None
    if v != v or v in (INF, -INF):
        raise ValueError(f"Недопустимое значение «{token}»")
    return int(v) if v.is_integer() else v


def parse_matrix(text: str):
    """Текст -> квадратная матрица W (список списков). Бросает ValueError."""
    rows = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        tokens = [t for t in re.split(r"[\s,;]+", line) if t]
        rows.append([_parse_value(t) for t in tokens])
    if not rows:
        raise ValueError("Матрица пуста")
    p = len(rows)
    if p > MAX_P:
        raise ValueError(f"Слишком много узлов: {p} (максимум {MAX_P})")
    for n, row in enumerate(rows, 1):
        if len(row) != p:
            raise ValueError(
                f"Строка {n}: получено {len(row)} чисел, а строк {p} "
                "(матрица должна быть квадратной)"
            )
    return rows


def fmt(v) -> str:
    """Число для отображения: ∞, целое или дробное без лишних нулей."""
    if v == INF:
        return "∞"
    if isinstance(v, int):
        return str(v)
    return f"{v:.3f}".rstrip("0").rstrip(".")


PSEUDO = [
    "for i from 1 to p do",
    "  for j from 1 to p do",
    "    T[i,j] := W[i,j]",
    "    if W[i,j] = ∞ then",
    "      Π[i,j] := 0",
    "    else",
    "      Π[i,j] := i",
    "    end if",
    "  end for",
    "end for",
    "for i from 1 to p do",
    "  for j from 1 to p do",
    "    for k from 1 to p do",
    "      if i ≠ j & T[j,i] ≠ ∞ & i ≠ k & T[i,k] ≠ ∞ &",
    "         & T[j,k] > T[j,i] + T[i,k] then",
    "        T[j,k] := T[j,i] + T[i,k]",
    "        Π[j,k] := Π[i,k]",
    "      end if",
    "    end for",
    "  end for",
    "  for j from 1 to p do",
    "    if T[j,j] < 0 then",
    "      stop",
    "    end if",
    "  end for",
    "end for",
]

_LINES = {
    "init": list(range(0, 10)),
    "keep": [12, 13, 14],
    "update": [12, 13, 14, 15, 16],
    "stop": [20, 21, 22],
    "finish": [25],
}


def pseudo_lines(kind: str) -> list:
    """Номера строк псевдокода, которые соответствуют шагу автомата."""
    return _LINES.get(kind, [])


@dataclass
class Snapshot:
    T: list
    P: list
    i: int
    j: int
    k: int
    state: str   
    kind: str  
    note: str   


@dataclass
class Trace:
    W: list
    snapshots: list
    negative_cycle: bool


def highlights(s: Snapshot) -> dict:
    """Какие ячейки подсветить (индексы с единицы)."""
    h = {"target": None, "T_src": set(), "P_src": set(), "pivot": None}
    if s.kind in ("keep", "update"):
        h["target"] = (s.j, s.k)
        h["T_src"] = {(s.j, s.i), (s.i, s.k)}
        h["P_src"] = {(s.i, s.k)}
        h["pivot"] = s.i
    elif s.kind == "stop":
        h["target"] = (s.j, s.j)
    return h


class Controller:
    def __init__(self, W):
        self.W = W
        self.p = len(W)
        self.T = [[0] * self.p for _ in range(self.p)]
        self.P = [[0] * self.p for _ in range(self.p)]
        self.i = self.j = self.k = 0
        self.state = "start"
        self.done = False

    def _snap(self, kind, note, i=None, j=None, k=None) -> Snapshot:
        return Snapshot(
            T=[row[:] for row in self.T],
            P=[row[:] for row in self.P],
            i=self.i if i is None else i,
            j=self.j if j is None else j,
            k=self.k if k is None else k,
            state=self.state,
            kind=kind,
            note=note,
        )

    def _condition(self, i, j, k):
        """Условие C из алгоритма и причина, по которой оно (не)выполнено."""
        a = self.T[j - 1][i - 1]
        b = self.T[i - 1][k - 1]
        c = self.T[j - 1][k - 1]
        if i == j:
            return False, f"i = j = {i}"
        if a == INF:
            return False, f"T[{j},{i}] = ∞"
        if i == k:
            return False, f"i = k = {i}"
        if b == INF:
            return False, f"T[{i},{k}] = ∞"
        s = a + b
        if c > s:
            return True, (f"T[{j},{k}] = {fmt(c)} > T[{j},{i}] + T[{i},{k}] "
                          f"= {fmt(a)} + {fmt(b)} = {fmt(s)}")
        return False, (f"T[{j},{k}] = {fmt(c)} ≤ T[{j},{i}] + T[{i},{k}] "
                       f"= {fmt(a)} + {fmt(b)} = {fmt(s)}")

    def step(self):
        """Один переход автомата. Возвращает Snapshot, если был вызван draw."""
        p, s = self.p, self.state

        if s == "start":                      
            self.i = 1
            self.state = "1for_i"
            return None

        if s == "1for_i":
            if self.i <= p:
                self.j = 1
                self.state = "1for_j"
                return None
            self.i = 1                      
            self.state = "wait1"
            return self._snap(
                "init",
                "Инициализация завершена: T := W, P[i,j] := i, если есть дуга "
                "i → j, иначе 0. Дальше начинается основной цикл (i — "
                "промежуточный узел).",
                0, 0, 0,
            )

        if s == "1for_j":
            if self.j <= p:
                i, j = self.i, self.j
                w = self.W[i - 1][j - 1]
                self.T[i - 1][j - 1] = w
                self.P[i - 1][j - 1] = 0 if w == INF else i
                self.j += 1
            else:
                self.i += 1
                self.state = "1for_i"
            return None

        if s == "wait1":                    
            self.state = "2for_i"
            return None

        if s == "2for_i":
            if self.i <= p:
                self.j = 1
                self.state = "2for_j"
                return None
            self.state = "finish"
            self.done = True
            return self._snap(
                "finish",
                "Алгоритм завершён: цикла отрицательной длины нет. T — "
                "матрица длин кратчайших путей, P — матрица, по которой "
                "восстанавливаются сами пути.",
                0, 0, 0,
            )

        if s == "2for_j":
            if self.j <= p:
                self.k = 1
                self.state = "2for_k"
            else:
                self.j = 1
                self.state = "3for_j"
            return None

        if s == "2for_k":
            if self.k <= p:
                i, j, k = self.i, self.j, self.k
                ok, why = self._condition(i, j, k)
                head = f"i = {i}, j = {j}, k = {k}. "
                if ok:
                    new = self.T[j - 1][i - 1] + self.T[i - 1][k - 1]
                    pnew = self.P[i - 1][k - 1]
                    self.T[j - 1][k - 1] = new
                    self.P[j - 1][k - 1] = pnew
                    self.state = "wait2"
                    return self._snap(
                        "update",
                        head + f"Условие выполнено: {why}. Путь через узел "
                        f"{i} короче: T[{j},{k}] := {fmt(new)}, "
                        f"P[{j},{k}] := P[{i},{k}] = {pnew}.",
                    )
                self.state = "wait2"
                return self._snap(
                    "keep",
                    head + f"Условие не выполнено ({why}). T и P не меняются.",
                )
            self.j += 1                     
            self.state = "2for_j"
            return None

        if s == "wait2":                 
            self.k += 1
            self.state = "2for_k"
            return None

        if s == "3for_j":
            if self.j <= p:
                j = self.j
                if self.T[j - 1][j - 1] < 0:
                    self.state = "stop"
                    self.done = True
                    return self._snap(
                        "stop",
                        f"T[{j},{j}] = {fmt(self.T[j - 1][j - 1])} < 0: узел "
                        f"{j} входит в цикл отрицательной длины, кратчайших "
                        "путей не существует. Остановка (stop).",
                        self.i, j, j,
                    )
                self.j += 1
            else:
                self.i += 1
                self.state = "2for_i"
            return None

        raise RuntimeError(f"Неизвестное состояние автомата: {s}")


def build_trace(W) -> Trace:
    """Прогоняет автомат до конца и собирает все снимки (все вызовы draw)."""
    ctrl = Controller(W)
    snaps = []
    while not ctrl.done:
        snap = ctrl.step()
        if snap is not None:
            snaps.append(snap)
    return Trace(W, snaps, ctrl.state == "stop")