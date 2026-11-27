# AlgorithmsVisualisators

## Структура
```text
AlgorithmsVisualisators
│
├── vis_tree_traversals/
│   ├── tree_core.py
│   ├── tree_desktop.py            
│   └── tree_web.py           
│
├── vis_warshell/
│   ├── warshell_core.py
│   ├── warshell_desktop.py
│   └── warshell_web.py
│
└── vis_Floyd_Warshell/
    ├── floyd_core.py
    ├── floyd_desktop.py
    └── floyd_web.py
```
## Требования

- **Python 3.9+**
- **tkinter** — входит в стандартную поставку Python на Windows и macOS.
- **Streamlit** для web-версий:
  ```bash
  pip install streamlit
  ```

## Запуск

### Desktop-версия:

```bash
python vis_tree_traversals/tree_desktop.py
python vis_warshell/warshell_desktop.py
python vis_Floyd_Warshell/floyd_desktop.py
```

### Web-версия

```bash
streamlit run vis_tree_traversals/tree_web.py
streamlit run vis_warshell/warshell_web.py
streamlit run vis_Floyd_Warshell/floyd_web.py
```


## 1. Обходы бинарных деревьев (`vis_tree_traversals/`)

Три обхода бинарного дерева **без рекурсии**, на явном стеке:

- симметричный (inorder),
- прямой (preorder),
- обратный (postorder).

Показывает дерево, содержимое стека `T`, псевдокод с подсветкой текущей строки,
указатели `p` (и `q` для обратного обхода) и накопленный вывод обхода.

## 2. Алгоритм Уоршалла (`vis_warshell/`)

Транзитивное замыкание отношения, заданного матрицей из 0 и 1. Показывает
исходную матрицу `R` и текущую матрицу `T`, подсвечивает обновлённую ячейку,
проверяемую ячейку, ячейки-источники `T[j,i]`, `T[i,k]` и текущие строку/столбец
`i`.

## 3. Алгоритм Флойда–Уоршалла (`vis_Floyd_Warshell`)

Кратчайшие пути между всеми парами вершин. Показывает матрицу длин `T` и матрицу
путей `P`, подсвечивает обновление, проверку и опорную
строку/столбец `i`, а также отдельным цветом — обнаружение отрицательного цикла.

---


