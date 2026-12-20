"""Практическая работа № 7, вариант 7.

f(x, y) =  1,  если x/y — правильная дробь (|x| < |y|)
           0,  если x/y — неправильная дробь (|x| >= |y|)
          -1,  если y = 0

Вычисление выполняется только средствами примитивной рекурсии (и μ-оператора в
альтернативной версии). Целые числа в 32-битном диапазоне представляются парой
«знак, модуль» — так нет переполнения даже для Integer.MIN_VALUE.
"""

from __future__ import annotations

import argparse
import sys
import time

from recursive import P, S, Z, compose, mu, prim_rec

INT_MIN = -(2 ** 31)
INT_MAX = 2 ** 31 - 1

# ---------------------------------------------------------------------------
# 1. Примитивно-рекурсивные функции на натуральных числах
# ---------------------------------------------------------------------------
ONE = compose(S, Z)                                   # константа 1

# pred(0) = 0;           pred(n+1) = n
pred = prim_rec(Z, P(1, 2), uses_previous=False)

# add(x, 0) = x;         add(x, y+1) = S(add(x, y))
add = prim_rec(P(1, 1), compose(S, P(3, 3)))

# monus(x, 0) = x;       monus(x, y+1) = pred(monus(x, y))      (x ∸ y — усечённая разность)
monus = prim_rec(P(1, 1), compose(pred, P(3, 3)))

# sg(0) = 0;             sg(n+1) = 1
sg = prim_rec(Z, compose(S, Z), uses_previous=False)

# sgbar(0) = 1;          sgbar(n+1) = 0
sgbar = prim_rec(ONE, Z, uses_previous=False)

# less(x, y) = sg(y ∸ x)  — равно 1 тогда и только тогда, когда x < y
less = compose(sg, compose(monus, P(2, 2), P(1, 2)))

# ---------------------------------------------------------------------------
# 2. Функция варианта 7 на модулях (натуральные числа)
#    z = sgbar(|y|)            — 1, если y = 0
#    знак результата = z       — результат отрицателен только при y = 0
#    модуль результата = z + less(|x|, |y|)
# ---------------------------------------------------------------------------
is_zero_y = compose(sgbar, P(2, 2))                    # (|x|, |y|) -> z
magnitude = compose(add, is_zero_y, less)              # (|x|, |y|) -> z + less(|x|, |y|)


def core(abs_x: int, abs_y: int) -> tuple[int, int]:
    """Вычислительное ядро: (|x|, |y|) -> (знак результата, модуль результата)."""
    return is_zero_y(abs_x, abs_y), magnitude(abs_x, abs_y)


# альтернатива с μ-оператором (частичная рекурсия):
# w(x, y) = μz[ y ∸ (x + z) = 0 ]  = y ∸ x ;  less_mu = sg(w)
_guard = compose(monus, P(2, 3), compose(add, P(1, 3), P(3, 3)))
less_mu = compose(sg, mu(_guard))
magnitude_mu = compose(add, is_zero_y, less_mu)


def core_mu(abs_x: int, abs_y: int) -> tuple[int, int]:
    return is_zero_y(abs_x, abs_y), magnitude_mu(abs_x, abs_y)


# ---------------------------------------------------------------------------
# 3. Слой «компьютерных чисел» (ввод и вывод, вне вычислительного ядра)
# ---------------------------------------------------------------------------
def check_int32(value: int, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} должен быть целым числом")
    if value < INT_MIN or value > INT_MAX:
        raise ValueError(f"{name}={value} выходит за диапазон int32 [{INT_MIN}, {INT_MAX}]")


def to_sign_magnitude(value: int) -> tuple[int, int]:
    """Целое -> (знак, модуль): знак 1 для отрицательных. Для INT_MIN модуль 2^31 помещается в натуральное число."""
    return (1, -value) if value < 0 else (0, value)


def from_sign_magnitude(sign: int, magnitude_value: int) -> int:
    return -magnitude_value if sign == 1 else magnitude_value


def variant7(x: int, y: int, use_mu: bool = False) -> int:
    """f(x, y) для целых x, y из диапазона int32."""
    check_int32(x, "x")
    check_int32(y, "y")
    _, abs_x = to_sign_magnitude(x)      # знак аргументов на результат не влияет
    _, abs_y = to_sign_magnitude(y)
    sign, mag = (core_mu if use_mu else core)(abs_x, abs_y)
    return from_sign_magnitude(sign, mag)


def describe(x: int, y: int) -> str:
    value = variant7(x, y)
    return {1: "правильная дробь", 0: "неправильная дробь", -1: "y = 0 (деление невозможно)"}[value]


# ---------------------------------------------------------------------------
# 4. Командная строка
# ---------------------------------------------------------------------------
EXAMPLES = [(1, 2), (3, 4), (5, 5), (7, 3), (0, 5), (4, 0), (0, 0), (-3, 5), (-7, 2), (3, -5), (-4, -4)]


def _print_table(use_mu: bool) -> None:
    print("Практическая работа № 7, вариант 7")
    print("f(x, y) = 1 / 0 / -1: правильная дробь / неправильная дробь / y = 0")
    print("реализация:", "примитивная рекурсия + μ-оператор" if use_mu else "примитивная рекурсия")
    print("+-----+-----+------+--------------------------------+")
    print("|  x  |  y  | f    | пояснение                      |")
    print("+-----+-----+------+--------------------------------+")
    for x, y in EXAMPLES:
        print(f"| {x:3} | {y:3} | {variant7(x, y, use_mu):4} | {describe(x, y):<30} |")
    print("+-----+-----+------+--------------------------------+")


def main() -> None:
    parser = argparse.ArgumentParser(description="Вариант 7: f(x, y) — правильная ли дробь x/y")
    parser.add_argument("x", nargs="?", type=int)
    parser.add_argument("y", nargs="?", type=int)
    parser.add_argument("--table", action="store_true", help="таблица примеров")
    parser.add_argument("--mu", action="store_true", help="версия с μ-оператором")
    parser.add_argument("--time", action="store_true", help="показать время вычисления")
    args = parser.parse_args()

    if args.table:
        _print_table(args.mu)
        return
    if args.x is None or args.y is None:
        parser.error("укажите x и y или параметр --table")
    started = time.perf_counter()
    try:
        value = variant7(args.x, args.y, args.mu)
    except ValueError as error:
        parser.error(str(error))
    print(f"f({args.x}, {args.y}) = {value}   ({describe(args.x, args.y)})")
    if args.time:
        print(f"время: {time.perf_counter() - started:.3f} с")


if __name__ == "__main__":
    sys.exit(main())
