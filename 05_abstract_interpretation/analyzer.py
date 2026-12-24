"""Анализ знаков переменных в функции на Python (абстрактная интерпретация).

Вместо чисел программа хранит для каждой переменной набор возможных знаков:
минус (-), ноль (0), плюс (+). Умеет присваивания, if/elif/else, while и return.
"""

import ast
import pathlib
import sys

ALL = frozenset("-0+")                      # знак неизвестен
RANGES = {"-": (-float("inf"), -1), "0": (0, 0), "+": (1, float("inf"))}
OPPOSITE = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
OPS = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}


def sign_of(n):
    return frozenset("-" if n < 0 else "0" if n == 0 else "+")


def neg(a):
    return frozenset({"-": "+", "+": "-", "0": "0"}[s] for s in a)


def add(a, b):
    result = set()
    for p in a:
        for q in b:
            if p == "0":
                result.add(q)
            elif q == "0":
                result.add(p)
            elif p == q:
                result.add(p)
            else:
                result |= ALL               # плюс и минус: знак суммы неизвестен
    return frozenset(result)


def mul(a, b):
    return frozenset("0" if "0" in (p, q) else "+" if p == q else "-" for p in a for q in b)


def plus_one(a):                            # v + 1 считаем точнее, чем общее сложение
    table = {"-": "-0", "0": "+", "+": "+"}
    return frozenset(c for s in a for c in table[s])


def minus_one(a):                           # v - 1
    table = {"-": "-", "0": "-", "+": "0+"}
    return frozenset(c for s in a for c in table[s])


def fits(sign, op, c):
    """Есть ли число с таким знаком, для которого верно: число op c."""
    lo, hi = RANGES[sign]
    if op == "<":
        hi = min(hi, c - 1)
    elif op == "<=":
        hi = min(hi, c)
    elif op == ">":
        lo = max(lo, c + 1)
    elif op == ">=":
        lo = max(lo, c)
    elif op == "==":
        lo, hi = max(lo, c), min(hi, c)
    elif op == "!=":
        return not (lo == hi == c)
    return lo <= hi


def fmt(v):
    if not v:
        return "⊥"
    if v == ALL:
        return "⊤"
    items = [{"-": "−", "0": "0", "+": "+"}[s] for s in "-0+" if s in v]
    return items[0] if len(items) == 1 else "{" + ", ".join(items) + "}"


def join(a, b):
    """Объединение состояний двух веток (None значит, что ветка недостижима)."""
    if a is None:
        return b
    if b is None:
        return a
    return {k: a.get(k, frozenset()) | b.get(k, frozenset()) for k in {**a, **b}}


def assigned(node):
    return list(dict.fromkeys(t.id for n in ast.walk(node) if isinstance(n, ast.Assign) for t in n.targets))


def names_in(node):
    return list(dict.fromkeys(n.id for n in ast.walk(node) if isinstance(n, ast.Name)))


class Analyzer:
    def __init__(self, source):
        self.lines = source.splitlines()
        self.func = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef))
        self.rows = []              # строки для печати: (номер строки, код, состояние)
        self.overall = {}           # все знаки, которые встретились у каждой переменной
        self.exit_env = None        # состояние в точке return
        self.quiet = False

    def run(self):
        env = {a.arg: ALL for a in self.func.args.args}
        self.note(self.func, "вход", env, list(env))
        self.block(self.func.body, env)

    def note(self, node, event, env, names):
        if self.quiet or env is None:
            return
        for k, v in env.items():
            self.overall[k] = self.overall.get(k, frozenset()) | v
        state = "; ".join(f"{n} = {fmt(env[n])}" for n in names if n in env)
        self.rows.append((node.lineno, self.lines[node.lineno - 1].strip(), f"{event}: {state}"))

    def eval(self, node, env):
        if isinstance(node, ast.Constant):
            return sign_of(node.value)
        if isinstance(node, ast.Name):
            return env[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return neg(self.eval(node.operand, env))
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
            left, right = self.eval(node.left, env), self.eval(node.right, env)
            if isinstance(node.op, ast.Mult):
                return mul(left, right)
            k = 1 if isinstance(node.op, ast.Add) else -1
            if isinstance(node.right, ast.Constant) and node.right.value * k in (1, -1):
                return plus_one(left) if node.right.value * k == 1 else minus_one(left)
            return add(left, right) if k == 1 else add(left, neg(right))
        raise NotImplementedError("такое выражение анализатор не поддерживает")

    def refine(self, test, env, truth):
        """Сужает знаки переменной по условию вида «переменная сравнить с числом»."""
        left, right = test.left, test.comparators[0]
        op = OPS[type(test.ops[0])]
        if isinstance(left, ast.Name) and isinstance(right, ast.Constant):
            name, c = left.id, right.value
        elif isinstance(right, ast.Name) and isinstance(left, ast.Constant):
            name, c, op = right.id, left.value, FLIP[op]
        else:
            return dict(env)                # две переменные друг с другом не сравниваем
        if not truth:
            op = OPPOSITE[op]
        left_signs = frozenset(s for s in env[name] if fits(s, op, c))
        return {**env, name: left_signs} if left_signs else None

    def block(self, stmts, env):
        for s in stmts:
            if env is None:
                return None
            env = self.stmt(s, env)
        return env

    def stmt(self, s, env):
        if isinstance(s, ast.Assign):
            name = s.targets[0].id
            env = {**env, name: self.eval(s.value, env)}
            self.note(s, "присваивание", env, [name])
            return env
        if isinstance(s, ast.Return):
            self.exit_env = join(self.exit_env, env)
            return None
        if isinstance(s, ast.If):
            yes, no = self.refine(s.test, env, True), self.refine(s.test, env, False)
            self.note(s, "ветка «истина»", yes, names_in(s.test))
            self.note(s, "ветка «ложь»", no, names_in(s.test))
            out = join(self.block(s.body, yes) if yes else None, self.block(s.orelse, no) if no else None)
            self.note(s, "после if", out, assigned(s))
            return out
        if isinstance(s, ast.While):
            return self.loop(s, env)
        raise NotImplementedError("такой оператор анализатор не поддерживает")

    def loop(self, s, env):
        # ищем состояние, которое больше не меняется после прохода по телу цикла
        quiet, self.quiet = self.quiet, True
        head = env
        while True:
            inside = self.refine(s.test, head, True)
            new = join(env, self.block(s.body, inside) if inside else None)
            if new == head:
                break
            head = new
        self.quiet = quiet
        names = names_in(s.test) + [n for n in assigned(s) if n not in names_in(s.test)]
        self.note(s, "цикл: состояние на каждой итерации", head, names)
        inside = self.refine(s.test, head, True)
        self.note(s, "тело цикла", inside, names_in(s.test))
        if inside:
            self.block(s.body, inside)          # ещё раз, чтобы записать состояния внутри цикла
        out = self.refine(s.test, head, False)
        self.note(s, "выход из цикла", out, names)
        return out


def main():
    default = pathlib.Path(__file__).with_name("procedure.py")
    path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else default
    analyzer = Analyzer(path.read_text(encoding="utf-8"))
    analyzer.run()
    print("Абстрактная интерпретация: знаки переменных\n")
    for line, code, state in analyzer.rows:
        print(f"{line:>3} | {code:<30} | {state}")
    print("\nСостояние в точке return:")
    for name, value in analyzer.exit_env.items():
        print(f"   {name:<6} {fmt(value)}")


if __name__ == "__main__":
    main()
