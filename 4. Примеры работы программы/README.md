# 4. Примеры работы программной реализации

Команды выполняются из корня репозитория. Нужен только Python 3.10 или новее, сторонние библиотеки не требуются.

## 4.1. Таблица примеров

```bash
python3 "3. Исходный код программной реализации/variant7.py" --table
```

```text
Практическая работа № 7, вариант 7
f(x, y) = 1 / 0 / -1: правильная дробь / неправильная дробь / y = 0
реализация: примитивная рекурсия
+-----+-----+------+--------------------------------+
|  x  |  y  | f    | пояснение                      |
+-----+-----+------+--------------------------------+
|   1 |   2 |    1 | правильная дробь               |
|   3 |   4 |    1 | правильная дробь               |
|   5 |   5 |    0 | неправильная дробь             |
|   7 |   3 |    0 | неправильная дробь             |
|   0 |   5 |    1 | правильная дробь               |
|   4 |   0 |   -1 | y = 0 (деление невозможно)     |
|   0 |   0 |   -1 | y = 0 (деление невозможно)     |
|  -3 |   5 |    1 | правильная дробь               |
|  -7 |   2 |    0 | неправильная дробь             |
|   3 |  -5 |    1 | правильная дробь               |
|  -4 |  -4 |    0 | неправильная дробь             |
+-----+-----+------+--------------------------------+
```

![Таблица примеров](screens/01_table.png)

Покрыты все случаи: правильные дроби (`1/2`, `3/4`, `0/5`, `-3/5`, `3/-5`), неправильные (`5/5`, `7/3`, `-7/2`, `-4/-4`) и y = 0 (`4/0`, `0/0`).

## 4.2. Одиночные запуски

```text
$ python3 3. Исходный код программной реализации/variant7.py 3 5
$ python3 3. Исходный код программной реализации/variant7.py 7 3
$ python3 3. Исходный код программной реализации/variant7.py 4 0
$ python3 3. Исходный код программной реализации/variant7.py -3 5
```

```text
f(3, 5) = 1   (правильная дробь)
f(7, 3) = 0   (неправильная дробь)
f(4, 0) = -1   (y = 0 (деление невозможно))
f(-3, 5) = 1   (правильная дробь)
```

![Одиночные запуски](screens/02_single_runs.png)

## 4.3. Версия с μ-оператором

```bash
python3 "3. Исходный код программной реализации/variant7.py" --table --mu
```

Таблица значений совпадает с таблицей из п. 4.1 (реализация другая: разность вычисляется минимизацией).

```text
f(5, 9) = 1   (правильная дробь)
```

![Версия с μ-оператором](screens/03_mu_version.png)

## 4.4. Большие значения и ошибки ввода

```text
f(1000000, 1000001) = 1   (правильная дробь)
время: 1.943 с

usage: variant7.py [-h] [--table] [--mu] [--time] [x] [y]
variant7.py: error: x=2147483648 выходит за диапазон int32 [-2147483648, 2147483647]
```

![Большие значения и ошибка диапазона](screens/04_big_and_errors.png)

Числа вне диапазона int32 отклоняются. Для значений порядка 10⁶ время около секунды (число шагов линейно по значению аргумента).

## 4.5. Автоматические тесты

```bash
python3 -m unittest discover -s tests -v
```

Тесты проверяют: базовые функции, арифметику (`add`, `monus`, `less`, `pred`, `sg`, `sgbar`) на малых значениях, μ-оператор, **обе версии** функции варианта 7 на всех парах x, y ∈ [−12, 12] против эталона, границы int32, а также анализатор из части 2.

```text
test_loop_reaches_fixpoint_in_few_steps (test_abstract.AbstractInterpretationTests.test_loop_reaches_fixpoint_in_few_steps) ... ok
test_sign_results (test_abstract.AbstractInterpretationTests.test_sign_results) ... ok
test_soundness_against_real_execution (test_abstract.AbstractInterpretationTests.test_soundness_against_real_execution)
Каждое реально встреченное значение лежит в абстрактном значении. ... ok
test_arithmetic_primitives (test_variant7.RecursiveBuildingBlocks.test_arithmetic_primitives) ... ok
test_basic_functions (test_variant7.RecursiveBuildingBlocks.test_basic_functions) ... ok
test_bounded_mu_always_terminates (test_variant7.RecursiveBuildingBlocks.test_bounded_mu_always_terminates) ... ok
test_mu_operator (test_variant7.RecursiveBuildingBlocks.test_mu_operator) ... ok
test_prim_rec_lazy_flag_gives_same_values (test_variant7.RecursiveBuildingBlocks.test_prim_rec_lazy_flag_gives_same_values) ... ok
test_examples_from_report (test_variant7.Variant7Tests.test_examples_from_report) ... ok
test_exhaustive_small_range_both_implementations (test_variant7.Variant7Tests.test_exhaustive_small_range_both_implementations) ... ok
test_int32_limits_convert_without_overflow (test_variant7.Variant7Tests.test_int32_limits_convert_without_overflow) ... ok
test_int32_range_is_enforced (test_variant7.Variant7Tests.test_int32_range_is_enforced) ... ok
test_medium_values (test_variant7.Variant7Tests.test_medium_values) ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.110s

OK
```

![Результат тестов](screens/05_tests.png)
