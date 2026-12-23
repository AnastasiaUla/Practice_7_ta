"""Рекурсивные функции: всё, из чего строится вычисление.

Базовые функции:
    Z(...)   - всегда возвращает 0
    S(x)     - следующее число, x + 1
    P(i, k)  - проекция: берёт i-й из k аргументов
Операции:
    compose(f, g1, ..., gm) - суперпозиция: f(g1(x), ..., gm(x))
    prim_rec(g, h)          - примитивная рекурсия:
                              F(x, 0)   = g(x)
                              F(x, n+1) = h(x, n, F(x, n))
    mu(g)                   - минимизация: наименьшее z, для которого g(x, z) = 0

Другой арифметики здесь нет. Прибавить единицу умеет только S.
"""

from __future__ import annotations

from typing import Callable

Fn = Callable[..., int]


def _natural(value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"нужно натуральное число (или 0), получено {value!r}")


def Z(*_: int) -> int:
    return 0


def S(x: int) -> int:
    _natural(x)
    return x + 1


def P(i: int, k: int) -> Fn:
    def projection(*xs: int) -> int:
        if len(xs) != k:
            raise TypeError(f"P_{i}^{k} ждёт {k} аргументов, а получила {len(xs)}")
        return xs[i - 1]
    return projection


def compose(f: Fn, *gs: Fn) -> Fn:
    def h(*xs: int) -> int:
        return f(*(g(*xs) for g in gs))
    return h


def prim_rec(g: Fn, h: Fn, uses_previous: bool = True) -> Fn:
    """Примитивная рекурсия по последнему аргументу.

    Значения считаются снизу вверх циклом: сначала F(x, 0), потом F(x, 1) и так до n.
    Так не нужна глубокая рекурсия Python.

    Если h не использует предыдущее значение (как у pred, sg, sgbar),
    можно поставить uses_previous=False: ответ тот же, но считается сразу.
    """
    def F(*args: int) -> int:
        *xs, n = args
        _natural(n)
        if n == 0:
            return g(*xs)
        if not uses_previous:
            return h(*xs, n - 1, 0)
        acc = g(*xs)
        for i in range(n):
            acc = h(*xs, i, acc)
        return acc
    return F


def mu(g: Fn) -> Fn:
    """Минимизация: перебирает z = 0, 1, 2, ... пока g(x, z) не станет нулём.
    Если нуля не будет, функция никогда не закончится (частичная функция)."""
    def F(*xs: int) -> int:
        z = 0
        while g(*xs, z) != 0:
            z = S(z)
        return z
    return F


def mu_bounded(g: Fn, bound: Fn) -> Fn:
    """Минимизация с границей: ищет z не больше bound(x).
    Если не нашла, возвращает bound(x) + 1. Всегда заканчивается."""
    def F(*xs: int) -> int:
        limit = bound(*xs)
        z = 0
        while z <= limit:
            if g(*xs, z) == 0:
                return z
            z = S(z)
        return S(limit)
    return F
