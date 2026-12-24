import pathlib
import sys
import unittest

# тест находит нужные файлы и в репозитории (по папкам), и если всё лежит в одной папке
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FOLDERS = [HERE, ROOT, ROOT / "03_source_code", ROOT / "05_abstract_interpretation"]
for folder in FOLDERS:
    sys.path.insert(0, str(folder))

from recursive import P, S, Z, compose, mu, mu_bounded, prim_rec  # noqa: E402
import variant7 as v7  # noqa: E402


def reference(x: int, y: int) -> int:
    """Эталон на обычной арифметике Python (только для проверки)."""
    if y == 0:
        return -1
    return 1 if abs(x) < abs(y) else 0


class RecursiveBuildingBlocks(unittest.TestCase):
    def test_basic_functions(self):
        self.assertEqual(Z(5, 6), 0)
        self.assertEqual(S(4), 5)
        self.assertEqual(P(2, 3)(7, 8, 9), 8)

    def test_arithmetic_primitives(self):
        for a in range(8):
            for b in range(8):
                self.assertEqual(v7.add(a, b), a + b)
                self.assertEqual(v7.monus(a, b), max(a - b, 0))
                self.assertEqual(v7.less(a, b), 1 if a < b else 0)
        self.assertEqual([v7.pred(n) for n in range(4)], [0, 0, 1, 2])
        self.assertEqual([v7.sg(n) for n in range(3)], [0, 1, 1])
        self.assertEqual([v7.sgbar(n) for n in range(3)], [1, 0, 0])

    def test_mu_operator(self):
        # μz[ y ∸ (x + z) = 0 ] = y ∸ x
        for x in range(6):
            for y in range(6):
                self.assertEqual(mu(v7._guard)(x, y), max(y - x, 0))

    def test_bounded_mu_always_terminates(self):
        never_zero = compose(S, P(1, 2))               # g(x, z) = x + 1 > 0
        self.assertEqual(mu_bounded(never_zero, P(1, 1))(3), 4)

    def test_prim_rec_lazy_flag_gives_same_values(self):
        slow = prim_rec(Z, P(1, 2), uses_previous=True)
        fast = prim_rec(Z, P(1, 2), uses_previous=False)
        for n in range(10):
            self.assertEqual(slow(n), fast(n))


class Variant7Tests(unittest.TestCase):
    def test_examples_from_report(self):
        expected = {(1, 2): 1, (3, 4): 1, (5, 5): 0, (7, 3): 0, (0, 5): 1, (4, 0): -1,
                    (0, 0): -1, (-3, 5): 1, (-7, 2): 0, (3, -5): 1, (-4, -4): 0}
        for (x, y), value in expected.items():
            with self.subTest(x=x, y=y):
                self.assertEqual(v7.variant7(x, y), value)

    def test_exhaustive_small_range_both_implementations(self):
        for x in range(-12, 13):
            for y in range(-12, 13):
                self.assertEqual(v7.variant7(x, y), reference(x, y), (x, y))
                self.assertEqual(v7.variant7(x, y, use_mu=True), reference(x, y), (x, y))

    def test_int32_range_is_enforced(self):
        with self.assertRaises(ValueError):
            v7.variant7(2 ** 31, 1)
        with self.assertRaises(ValueError):
            v7.variant7(1, -(2 ** 31) - 1)

    def test_int32_limits_convert_without_overflow(self):
        self.assertEqual(v7.to_sign_magnitude(v7.INT_MIN), (1, 2 ** 31))
        self.assertEqual(v7.to_sign_magnitude(v7.INT_MAX), (0, 2 ** 31 - 1))
        self.assertEqual(v7.from_sign_magnitude(1, 1), -1)
        self.assertEqual(v7.core(0, 1), (0, 1))          # (|x|=0, |y|=1) -> знак 0, модуль 1

    def test_medium_values(self):
        self.assertEqual(v7.variant7(30000, 30001), 1)
        self.assertEqual(v7.variant7(-30001, 30000), 0)
        self.assertEqual(v7.variant7(30000, 0), -1)


if __name__ == "__main__":
    unittest.main()
