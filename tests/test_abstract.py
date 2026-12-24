import pathlib
import sys
import unittest

# тест находит нужные файлы и в репозитории (по папкам), и если всё лежит в одной папке
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FOLDERS = [HERE, ROOT, ROOT / "03_source_code", ROOT / "05_abstract_interpretation"]
for folder in FOLDERS:
    sys.path.insert(0, str(folder))

from analyzer import Analyzer, fmt, sign_of  # noqa: E402
from procedure import fraction_kind  # noqa: E402

SOURCE = next(f / "procedure.py" for f in FOLDERS if (f / "procedure.py").exists()).read_text(encoding="utf-8")


def observed_values(first, second):
    """Настоящие значения всех переменных при запуске процедуры."""
    seen = {}

    def tracer(frame, event, arg):
        if frame.f_code.co_name != "fraction_kind":
            return tracer
        for name, value in frame.f_locals.items():
            seen.setdefault(name, set()).add(value)
        return tracer

    sys.settrace(tracer)
    try:
        fraction_kind(first, second)
    finally:
        sys.settrace(None)
    return seen


class AbstractInterpretationTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = Analyzer(SOURCE)
        self.analyzer.run()

    def test_signs_at_return(self):
        env = self.analyzer.exit_env
        self.assertEqual(fmt(env["a"]), "{0, +}")
        self.assertEqual(fmt(env["b"]), "{0, +}")
        self.assertEqual(fmt(env["diff"]), "⊤")
        self.assertEqual(fmt(env["kind"]), "⊤")
        self.assertEqual(fmt(env["rest"]), "0")
        self.assertEqual(fmt(env["steps"]), "{0, +}")
        self.assertEqual(fmt(env["work"]), "{0, +}")

    def test_real_values_are_inside_abstract_values(self):
        """Каждое настоящее значение переменной должно входить в найденные знаки."""
        samples = [(x, y) for x in range(-6, 7) for y in range(-6, 7)]
        samples += [(40, 3), (-35, 90), (0, 0), (50, -50)]
        for first, second in samples:
            for name, values in observed_values(first, second).items():
                if name not in self.analyzer.overall:
                    continue
                for value in values:
                    self.assertTrue(sign_of(value) <= self.analyzer.overall[name],
                                    (name, value, first, second))


if __name__ == "__main__":
    unittest.main()
