"""Практическая работа № 7, вариант 7.

f(x, y) =  1, если x/y - правильная дробь (|x| < |y|)
           0, если x/y - неправильная дробь (|x| >= |y|)
          -1, если y = 0

Вычисление идёт только через примитивную рекурсию (есть ещё версия с μ-оператором).
Целые числа хранятся как пара (знак, модуль), поэтому даже INT_MIN не переполняется.
"""

from __future__ import annotations

import argparse
import sys
import time

from recursive import P, S, Z, compose, mu, prim_rec

INT_MIN = -(2 ** 31)
INT_MAX = 2 ** 31 - 1

# функции на натуральных числах

ONE = compose(S, Z)                                    # число 1

pred = prim_rec(Z, P(1, 2), uses_previous=False)       # pred(0) = 0,  pred(n+1) = n
add = prim_rec(P(1, 1), compose(S, P(3, 3)))           # add(x, 0) = x,  add(x, y+1) = S(add(x, y))
monus = prim_rec(P(1, 1), compose(pred, P(3, 3)))      # x - y, но не меньше нуля
sg = prim_rec(Z, compose(S, Z), uses_previous=False)   # sg(0) = 0,  sg(n+1) = 1
sgbar = prim_rec(ONE, Z, uses_previous=False)          # sgbar(0) = 1,  sgbar(n+1) = 0

# less(x, y) равно 1, когда x < y, иначе 0
less = compose(sg, compose(monus, P(2, 2), P(1, 2)))

# сама функция варианта на модулях |x| и |y|:
#   z = sgbar(|y|)               равно 1, когда y = 0
#   знак результата = z          минус бывает только при y = 0
#   модуль результата = z + less(|x|, |y|)
is_zero_y = compose(sgbar, P(2, 2))
magnitude = compose(add, is_zero_y, less)


def core(abs_x: int, abs_y: int) -> tuple[int, int]:
    """По |x| и |y| возвращает (знак результата, модуль результата)."""
    return is_zero_y(abs_x, abs_y), magnitude(abs_x, abs_y)


# версия с μ-оператором: x < y проверяем через наименьшее z, при котором x + z >= y
_guard = compose(monus, P(2, 3), compose(add, P(1, 3), P(3, 3)))
less_mu = compose(sg, mu(_guard))
magnitude_mu = compose(add, is_zero_y, less_mu)


def core_mu(abs_x: int, abs_y: int) -> tuple[int, int]:
    return is_zero_y(abs_x, abs_y), magnitude_mu(abs_x, abs_y)


# ввод и вывод (это не вычисление, поэтому здесь обычные операции Python)

def check_int32(value: int, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} должен быть целым числом")
    if value < INT_MIN or value > INT_MAX:
        raise ValueError(f"{name}={value} не помещается в int32 [{INT_MIN}, {INT_MAX}]")


def to_sign_magnitude(value: int) -> tuple[int, int]:
    """Число -> (знак, модуль). Знак 1 значит минус."""
    return (1, -value) if value < 0 else (0, value)


def from_sign_magnitude(sign: int, magnitude_value: int) -> int:
    return -magnitude_value if sign == 1 else magnitude_value


def variant7(x: int, y: int, use_mu: bool = False) -> int:
    check_int32(x, "x")
    check_int32(y, "y")
    _, abs_x = to_sign_magnitude(x)      # знак x и y на ответ не влияет
    _, abs_y = to_sign_magnitude(y)
    sign, mag = (core_mu if use_mu else core)(abs_x, abs_y)
    return from_sign_magnitude(sign, mag)


def describe(x: int, y: int) -> str:
    value = variant7(x, y)
    return {1: "правильная дробь", 0: "неправильная дробь", -1: "y = 0 (делить нельзя)"}[value]


EXAMPLES = [(1, 2), (3, 4), (5, 5), (7, 3), (0, 5), (4, 0), (0, 0), (-3, 5), (-7, 2), (3, -5), (-4, -4)]


def print_table(use_mu: bool) -> None:
    print("Практическая работа № 7, вариант 7")
    print("f(x, y) = 1 / 0 / -1: правильная дробь / неправильная дробь / y = 0")
    print("способ:", "примитивная рекурсия и μ-оператор" if use_mu else "примитивная рекурсия")
    print("+-----+-----+------+--------------------------------+")
    print("|  x  |  y  | f    | пояснение                      |")
    print("+-----+-----+------+--------------------------------+")
    for x, y in EXAMPLES:
        print(f"| {x:3} | {y:3} | {variant7(x, y, use_mu):4} | {describe(x, y):<30} |")
    print("+-----+-----+------+--------------------------------+")


def main() -> None:
    parser = argparse.ArgumentParser(description="Вариант 7: правильная ли дробь x/y")
    parser.add_argument("x", nargs="?", type=int)
    parser.add_argument("y", nargs="?", type=int)
    parser.add_argument("--table", action="store_true", help="таблица примеров")
    parser.add_argument("--mu", action="store_true", help="версия с μ-оператором")
    parser.add_argument("--time", action="store_true", help="показать время работы")
    args = parser.parse_args()

    if args.table:
        print_table(args.mu)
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
