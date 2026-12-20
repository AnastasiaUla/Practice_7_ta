"""Мини-библиотека рекурсивных функций (теория вычислимости).

Базовые функции:
    Z(...)   — нулевая функция        Z(x1,...,xk) = 0
    S(x)     — функция следования     S(x) = x + 1
    P(i, k)  — проекция               P_i^k(x1,...,xk) = xi
Операторы:
    compose(f, g1, ..., gm)  — суперпозиция
    prim_rec(g, h)           — примитивная рекурсия
                               F(x, 0)   = g(x)
                               F(x, n+1) = h(x, n, F(x, n))
    mu(g)                    — оператор минимизации (частичная рекурсия)
                               μz[g(x, z) = 0] — наименьшее z, для которого g(x, z) = 0

Других арифметических действий (+, -, *, //, %, сравнений значений) в вычислительном ядре нет.
Единственное «+1» — это функция следования S.
"""

from __future__ import annotations

from typing import Callable

Fn = Callable[..., int]


def _natural(value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"ожидалось натуральное число (включая 0), получено {value!r}")


# ---------- базовые функции ----------
def Z(*_: int) -> int:
    """Нулевая функция."""
    return 0


def S(x: int) -> int:
    """Функция следования."""
    _natural(x)
    return x + 1


def P(i: int, k: int) -> Fn:
    """Проекция P_i^k."""
    def projection(*xs: int) -> int:
        if len(xs) != k:
            raise TypeError(f"P_{i}^{k} ожидает {k} аргументов, получено {len(xs)}")
        return xs[i - 1]
    return projection


# ---------- операторы ----------
def compose(f: Fn, *gs: Fn) -> Fn:
    """Суперпозиция: h(x) = f(g1(x), ..., gm(x))."""
    def h(*xs: int) -> int:
        return f(*(g(*xs) for g in gs))
    return h


def prim_rec(g: Fn, h: Fn, uses_previous: bool = True) -> Fn:
    """Схема примитивной рекурсии по последнему аргументу.

    F(x, 0)   = g(x)
    F(x, n+1) = h(x, n, F(x, n))

    Цикл внутри — это просто вычисление схемы «снизу вверх» (вместо рекурсии Python,
    чтобы не упираться в предел глубины стека). Если h не использует F(x, n)
    (например, для предшественника), можно ставить uses_previous=False:
    тогда F(x, n+1) = h(x, n, —) вычисляется сразу, значение функции то же самое.
    """
    def F(*args: int) -> int:
        *xs, n = args
        _natural(n)
        if n == 0:
            return g(*xs)
        if not uses_previous:
            return h(*xs, n - 1, 0)
        acc = g(*xs)
        for i in range(n):          # i = 0, 1, ..., n-1
            acc = h(*xs, i, acc)
        return acc
    return F


def mu(g: Fn) -> Fn:
    """μ-оператор: наименьшее z, при котором g(x, z) = 0. Может не завершиться (частичная функция)."""
    def F(*xs: int) -> int:
        z = 0
        while g(*xs, z) != 0:
            z = S(z)
        return z
    return F


def mu_bounded(g: Fn, bound: Fn) -> Fn:
    """Ограниченная минимизация μz≤bound(x)[g(x,z)=0]; результат bound(x)+1, если такого z нет.
    Остаётся примитивно-рекурсивной (всегда завершается)."""
    def F(*xs: int) -> int:
        limit = bound(*xs)
        z = 0
        while z <= limit:
            if g(*xs, z) == 0:
                return z
            z = S(z)
        return S(limit)
    return F
