# 3. Исходный код программной реализации

Файлы:

- [`recursive.py`](recursive.py) — «конструктор» рекурсивных функций: `Z`, `S`, проекции `P`, суперпозиция `compose`, примитивная рекурсия `prim_rec`, μ-оператор `mu` и ограниченная минимизация `mu_bounded`;
- [`variant7.py`](variant7.py) — функция варианта 7, слой «компьютерных чисел» и командная строка.

## Построение функции

Базовые функции: нулевая `Z`, следования `S(x) = x + 1`, проекции `P`. Остальное строится схемой примитивной рекурсии `F(x, 0) = g(x)`, `F(x, n+1) = h(x, n, F(x, n))` и суперпозицией.

```text
pred(0) = 0,          pred(S(n)) = n                     предшественник
add(x, 0) = x,        add(x, S(y)) = S(add(x, y))        сложение
monus(x, 0) = x,      monus(x, S(y)) = pred(monus(x, y)) усечённая разность x ∸ y
sg(0) = 0,            sg(S(n)) = 1                       «не ноль»
sgbar(0) = 1,         sgbar(S(n)) = 0                    «ноль»
less(x, y) = sg(monus(y, x))                              1, если x < y, иначе 0
```

Функция варианта 7 по модулям аргументов (|x| и |y| — натуральные числа):

```text
z(|x|, |y|)    = sgbar(|y|)                  1, если y = 0
знак результата = z                           отрицателен только при y = 0
модуль          = add(z, less(|x|, |y|))      z + [|x| < |y|]
f(x, y) = (−1)^z · (z + less(|x|, |y|))
```

**Почему это верно.**

- y = 0: z = 1, а less(|x|, 0) = sg(0 ∸ |x|) = 0, значит результат (−1)¹ · 1 = −1;
- y ≠ 0 и |x| < |y|: z = 0, less = 1, результат 1 (правильная дробь);
- y ≠ 0 и |x| ≥ |y|: z = 0, less = 0, результат 0 (неправильная дробь).

Все использованные функции получены из базовых суперпозицией и примитивной рекурсией, значит `f` — примитивно-рекурсивная (в частности, всюду определённая).

## Версия с μ-оператором (частичная рекурсия)

Разность можно получить и минимизацией:

```text
w(x, y) = μz [ y ∸ (x + z) = 0 ]        наименьшее z, при котором x + z ≥ y
w(x, y) = y ∸ x,    less_mu(x, y) = sg(w(x, y))
```

Минимизация здесь всегда завершается (при z = y условие выполняется), поэтому функция остаётся всюду определённой. Обе версии сравниваются между собой тестами.

## Ядро вычислений (фрагмент `variant7.py`)

```python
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
```

## Слой «компьютерных чисел» (фрагмент `variant7.py`)

```python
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
```

## Особенности реализации

- в ядре нет операторов `+ - * // %` и сравнений значений; единственное «+1» — функция следования `S`;
- цикл внутри `prim_rec` — это вычисление схемы рекурсии «снизу вверх» (рекурсия Python упёрлась бы в предел глубины стека);
- параметр `uses_previous=False` ставится для функций, у которых `h` не использует предыдущее значение (`pred`, `sg`, `sgbar`): результат тот же, но вычисляется за один шаг;
- диапазон int32 проверяется на входе; число хранится как пара «знак, модуль», поэтому `|INT_MIN| = 2³¹` не переполняет;
- **ограничение по времени.** Унарная рекурсия делает порядка |x| шагов, поэтому для значений порядка 10⁶ время около секунды, а для чисел порядка 2³¹ вычисление теоретически корректно, но занимает десятки минут. Это свойство самой примитивной рекурсии, а не ошибка реализации.
