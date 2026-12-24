import pathlib
import sys
import unittest

# тест находит нужные файлы и в репозитории (по папкам), и если всё лежит в одной папке
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FOLDERS = [HERE, ROOT, ROOT / "03_source_code", ROOT / "05_abstract_interpretation"]
for folder in FOLDERS:
    sys.path.insert(0, str(folder))

from analyzer import Analyzer, SignDomain  # noqa: E402
from procedure import fraction_kind  # noqa: E402

SOURCE = next(f / "procedure.py" for f in FOLDERS if (f / "procedure.py").exists()).read_text(encoding="utf-8")


def observed_values(first, second):
    """Все значения локальных переменных при реальном выполнении (через трассировку)."""
    seen: dict[str, set] = {}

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
    def analyze(self, domain):
        an = Analyzer(SOURCE, domain)
        an.run()
        return an

    def test_sign_results(self):
        an, d = self.analyze(SignDomain()), SignDomain()
        exit_env = an.exit_env
        self.assertEqual(d.fmt(exit_env["a"]), "{0, +}")
        self.assertEqual(d.fmt(exit_env["b"]), "{0, +}")
        self.assertEqual(d.fmt(exit_env["diff"]), "⊤")
        self.assertEqual(d.fmt(exit_env["kind"]), "⊤")
        self.assertEqual(d.fmt(exit_env["rest"]), "0")
        self.assertEqual(d.fmt(exit_env["steps"]), "{0, +}")
        self.assertEqual(d.fmt(exit_env["work"]), "{0, +}")

    def test_soundness_against_real_execution(self):
        """Каждое реально встреченное значение лежит в абстрактном значении."""
        samples = [(x, y) for x in range(-6, 7) for y in range(-6, 7)]
        samples += [(40, 3), (-35, 90), (0, 0), (50, -50)]
        for domain in (SignDomain(),):
            an = self.analyze(domain)
            for first, second in samples:
                for name, values in observed_values(first, second).items():
                    if name not in an.overall:
                        continue
                    for value in values:
                        self.assertTrue(domain.contains(an.overall[name], value),
                                        (domain.name, name, value, first, second))

    def test_loop_reaches_fixpoint_in_few_steps(self):
        an = self.analyze(SignDomain())
        self.assertLessEqual(len(an.loops[0]["history"]), 3)


if __name__ == "__main__":
    unittest.main()
