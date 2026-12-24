"""Процедура для второй части: определение вида дроби x/y и подсчёт «работы»."""


def fraction_kind(x, y):
    a = x
    b = y
    if a < 0:
        a = -a
    if b < 0:
        b = -b
    diff = b - a
    kind = 0
    if b == 0:
        kind = -1
    elif diff > 0:
        kind = 1
    rest = a
    steps = 0
    while rest > 0:
        rest = rest - 1
        steps = steps + 1
    work = steps + b
    return kind


if __name__ == "__main__":
    examples = [(1, 2), (5, 5), (7, 3), (0, 4), (4, 0), (-3, 5), (-7, 2), (0, 0)]
    for first, second in examples:
        print(f"fraction_kind({first:2}, {second:2}) = {fraction_kind(first, second):2}")
