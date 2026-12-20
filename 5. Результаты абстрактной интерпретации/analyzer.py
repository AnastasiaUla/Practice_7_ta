"""Абстрактная интерпретация подпрограммы на Python (область знаков).

Анализатор разбирает исходный код (модуль ast) и вычисляет абстрактные значения переменных:
подмножества {−, 0, +}.

Поддерживаются: присваивания, if/elif/else, while, return, выражения с +, -, *, унарным минусом,
условия вида «переменная <op> константа» (с уточнением значений по ветвям).
"""

from __future__ import annotations

import argparse
import ast
import pathlib
import sys
from typing import Optional

INF = float("inf")


# ============================================================================
# Область знаков
# ============================================================================
class SignDomain:
    name = "знаки"
    TOP = frozenset("-0+")
    BOTTOM: frozenset = frozenset()
    _atom_ranges = {"-": (-INF, -1), "0": (0, 0), "+": (1, INF)}

    def top(self):
        return self.TOP

    def bottom(self):
        return self.BOTTOM

    def const(self, c: int):
        return frozenset("-" if c < 0 else "0" if c == 0 else "+")

    def is_bottom(self, v) -> bool:
        return not v

    def join(self, a, b):
        return a | b

    def leq(self, a, b) -> bool:
        return a <= b

    def meet(self, a, b):
        return a & b

    def neg(self, a):
        return frozenset({"+": "-", "-": "+", "0": "0"}[s] for s in a)

    def add(self, a, b):
        out = set()
        for p in a:
            for q in b:
                if p == "0":
                    out.add(q)
                elif q == "0":
                    out.add(p)
                elif p == q:
                    out.add(p)
                else:
                    out |= set("-0+")
        return frozenset(out)

    def sub(self, a, b):
        return self.add(a, self.neg(b))

    def mul(self, a, b):
        out = set()
        for p in a:
            for q in b:
                out.add("0" if "0" in (p, q) else "+" if p == q else "-")
        return frozenset(out)

    # более точные +1 / -1 (знаки сами по себе их не различают)
    def succ(self, a):
        out = set()
        for s in a:
            out |= {"-": {"-", "0"}, "0": {"+"}, "+": {"+"}}[s]
        return frozenset(out)

    def pred(self, a):
        out = set()
        for s in a:
            out |= {"-": {"-"}, "0": {"-"}, "+": {"0", "+"}}[s]
        return frozenset(out)

    def add_const(self, a, c: int):
        if c == 1:
            return self.succ(a)
        if c == -1:
            return self.pred(a)
        return None

    def refine(self, v, op: str, c: int):
        keep = set()
        for s in v:
            lo, hi = self._atom_ranges[s]
            if _range_intersects(lo, hi, op, c):
                keep.add(s)
        return frozenset(keep)

    def contains(self, v, n: int) -> bool:
        return ("-" if n < 0 else "0" if n == 0 else "+") in v

    def fmt(self, v) -> str:
        if not v:
            return "⊥"
        if v == self.TOP:
            return "⊤"
        pretty = {"-": "−", "0": "0", "+": "+"}
        items = [pretty[s] for s in "-0+" if s in v]
        return items[0] if len(items) == 1 else "{" + ", ".join(items) + "}"


def _range_intersects(lo, hi, op: str, c: int) -> bool:
    """Есть ли целое n в [lo, hi], для которого верно «n op c»."""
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
        if lo == hi == c:
            return False
        return True
    return lo <= hi


# ============================================================================
# Интерпретатор
# ============================================================================
Env = Optional[dict]


class Analyzer:
    def __init__(self, source: str, domain):
        self.d = domain
        self.source = source
        self.lines = source.splitlines()
        tree = ast.parse(source)
        funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        if not funcs:
            raise ValueError("в файле нет функции для анализа")
        self.func = funcs[0]
        self.params = [a.arg for a in self.func.args.args]
        self.log: list[dict] = []
        self.loops: list[dict] = []
        self.returns = self.d.bottom()
        self.exit_env: Env = None
        self.overall: dict[str, object] = {}
        self.record = True

    # ---------- служебное ----------
    def _text(self, node) -> str:
        return self.lines[node.lineno - 1].strip()

    def _emit(self, node, event: str, env: Env, names):
        if not self.record or env is None:
            return
        shown = {n: env[n] for n in names if n in env}
        self.log.append({"line": node.lineno, "text": self._text(node), "event": event, "vars": shown})

    def _note_overall(self, env: Env):
        if not self.record or env is None:
            return
        for name, value in env.items():
            self.overall[name] = self.d.join(self.overall.get(name, self.d.bottom()), value)

    @staticmethod
    def _assigned(node) -> list[str]:
        names: list[str] = []
        for n in ast.walk(node):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name) and t.id not in names:
                        names.append(t.id)
            elif isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and n.target.id not in names:
                names.append(n.target.id)
        return names

    @staticmethod
    def _tested(test) -> list[str]:
        return list(dict.fromkeys(n.id for n in ast.walk(test) if isinstance(n, ast.Name)))

    def join_env(self, a: Env, b: Env) -> Env:
        if a is None:
            return b
        if b is None:
            return a
        return {k: self.d.join(a.get(k, self.d.bottom()), b.get(k, self.d.bottom())) for k in {**a, **b}}

    def _map_env(self, a: Env, b: Env, fn) -> Env:
        if a is None:
            return b
        if b is None:
            return a
        return {k: fn(a.get(k, self.d.bottom()), b.get(k, self.d.bottom())) for k in {**a, **b}}

    def env_eq(self, a: Env, b: Env) -> bool:
        if a is None or b is None:
            return a is b
        return a == b

    # ---------- выражения ----------
    def eval(self, node, env: dict, lineno: int):
        d = self.d
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return d.const(node.value)
        if isinstance(node, ast.Name):
            return env[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            result = d.neg(self.eval(node.operand, env, lineno))
            return result
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
            return self.eval(node.operand, env, lineno)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
            left = self.eval(node.left, env, lineno)
            right = self.eval(node.right, env, lineno)
            if isinstance(node.op, ast.Mult):
                result = d.mul(left, right)
            else:
                sign = 1 if isinstance(node.op, ast.Add) else -1
                result = None
                if isinstance(node.right, ast.Constant):
                    result = d.add_const(left, sign * node.right.value)
                elif isinstance(node.left, ast.Constant) and sign == 1:
                    result = d.add_const(right, node.left.value)
                if result is None:
                    result = d.add(left, right) if sign == 1 else d.sub(left, right)
            return result
        raise NotImplementedError(f"выражение не поддерживается: {ast.dump(node)}")

    # ---------- условия ----------
    _flip = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
    _negate = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
    _ops = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}

    def refine_cond(self, test, env: Env, positive: bool) -> Env:
        if env is None:
            return None
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            return self.refine_cond(test.operand, env, not positive)
        if isinstance(test, ast.BoolOp):
            conj = isinstance(test.op, ast.And)
            if conj == positive:        # And истинно / Or ложно: все операнды обязаны выполняться
                for v in test.values:
                    env = self.refine_cond(v, env, positive)
                return env
            result = None               # And ложно / Or истинно: хотя бы один
            current = env
            for v in test.values:
                result = self.join_env(result, self.refine_cond(v, current, positive))
                current = self.refine_cond(v, current, not positive)
            return result
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and type(test.ops[0]) in self._ops:
            op = self._ops[type(test.ops[0])]
            left, right = test.left, test.comparators[0]
            if isinstance(left, ast.Name) and isinstance(right, ast.Constant):
                name, const = left.id, right.value
            elif isinstance(right, ast.Name) and isinstance(left, ast.Constant):
                name, const, op = right.id, left.value, self._flip[op]
            else:
                return dict(env)        # сравнение двух переменных не уточняем (безопасное приближение)
            if not positive:
                op = self._negate[op]
            refined = self.d.refine(env[name], op, const)
            if self.d.is_bottom(refined):
                return None
            new = dict(env)
            new[name] = refined
            return new
        return dict(env)

    # ---------- операторы ----------
    def exec_block(self, stmts, env: Env) -> Env:
        for s in stmts:
            if env is None:
                return None
            env = self.exec_stmt(s, env)
        return env

    def exec_stmt(self, s, env: dict) -> Env:
        d = self.d
        if isinstance(s, ast.Assign):
            if len(s.targets) != 1 or not isinstance(s.targets[0], ast.Name):
                raise NotImplementedError("поддерживается только присваивание переменной")
            value = self.eval(s.value, env, s.lineno)
            env = dict(env)
            env[s.targets[0].id] = value
            self._emit(s, "присваивание", env, [s.targets[0].id])
            self._note_overall(env)
            return env
        if isinstance(s, ast.AugAssign):
            fake = ast.Assign(targets=[s.target], value=ast.BinOp(left=ast.Name(id=s.target.id, ctx=ast.Load()), op=s.op, right=s.value), lineno=s.lineno)
            ast.fix_missing_locations(fake)
            return self.exec_stmt(fake, env)
        if isinstance(s, ast.Return):
            value = self.eval(s.value, env, s.lineno)
            if self.record:
                self.returns = d.join(self.returns, value)
                self.exit_env = self.join_env(self.exit_env, env)
            self._emit(s, "return", env, self._tested(s.value))
            return None
        if isinstance(s, ast.Expr):
            return env
        if isinstance(s, ast.Pass):
            return env
        if isinstance(s, ast.If):
            names = list(dict.fromkeys(self._tested(s.test) + self._assigned(s)))
            then_env = self.refine_cond(s.test, env, True)
            else_env = self.refine_cond(s.test, env, False)
            tested = self._tested(s.test)
            self._emit(s, "ветка «истина»", then_env if then_env is not None else None, tested)
            if then_env is None and self.record:
                self.log.append({"line": s.lineno, "text": self._text(s), "event": "ветка «истина»", "vars": {}, "dead": True})
            self._emit(s, "ветка «ложь»", else_env, tested)
            t_out = self.exec_block(s.body, then_env) if then_env is not None else None
            e_out = self.exec_block(s.orelse, else_env) if else_env is not None else None
            env = self.join_env(t_out, e_out)
            if env is not None and (s.orelse or True):
                end_line = max(getattr(n, "end_lineno", s.lineno) for n in ast.walk(s) if hasattr(n, "end_lineno"))
                if self.record:
                    shown = {n: env[n] for n in names if n in env}
                    self.log.append({"line": end_line, "text": f"конец if (строка {s.lineno})", "event": "слияние ветвей", "vars": shown})
                self._note_overall(env)
            return env
        if isinstance(s, ast.While):
            return self.exec_while(s, env)
        raise NotImplementedError(f"оператор не поддерживается: {type(s).__name__}")

    def exec_while(self, s: ast.While, init: dict) -> Env:
        d = self.d
        names = list(dict.fromkeys(self._tested(s.test) + self._assigned(s)))
        saved, self.record = self.record, False
        head = init
        history = [dict(init)]
        for _ in range(100):
            body_in = self.refine_cond(s.test, head, True)
            body_out = self.exec_block(s.body, body_in) if body_in is not None else None
            candidate = self.join_env(init, body_out)
            if self.env_eq(candidate, head):
                break
            head = candidate
            history.append(dict(head))
        else:
            raise RuntimeError("неподвижная точка не найдена")
        self.record = saved
        if self.record:
            self.loops.append({"line": s.lineno, "names": names, "history": history})
            self.log.append({"line": s.lineno, "text": self._text(s), "event": "инвариант цикла (неподвижная точка)", "vars": {n: head[n] for n in names if n in head}})
            body_in = self.refine_cond(s.test, head, True)
            self._emit(s, "тело цикла (условие истинно)", body_in, self._tested(s.test))
            self.exec_block(s.body, body_in) if body_in is not None else None   # финальный записывающий проход
            self._note_overall(head)
        exit_env = self.refine_cond(s.test, head, False)
        self._emit(s, "выход из цикла (условие ложно)", exit_env, names)
        self._note_overall(exit_env)
        return exit_env

    # ---------- запуск ----------
    def run(self):
        d = self.d
        env = {p: d.top() for p in self.params}
        self._note_overall(env)
        self.log.append({"line": self.func.lineno, "text": self._text(self.func), "event": "вход", "vars": dict(env)})
        final = self.exec_block(self.func.body, env)
        return final


# ============================================================================
# Вывод
# ============================================================================
def render_text(an: Analyzer) -> str:
    d = an.d
    out = [f"Абстрактная интерпретация, область: {d.name}", "=" * 78]
    for e in an.log:
        vars_text = "; ".join(f"{k} = {d.fmt(v)}" for k, v in e["vars"].items())
        if e.get("dead"):
            vars_text = "ветка недостижима (⊥)"
        out.append(f"{e['line']:>3} | {e['text']:<34} | {e['event']}: {vars_text}")
    out.append("=" * 78)
    for lp in an.loops:
        out.append(f"Цикл (строка {lp['line']}): итерации приближения инварианта")
        for i, h in enumerate(lp["history"]):
            out.append(f"   шаг {i}: " + "; ".join(f"{n} = {d.fmt(h[n])}" for n in lp["names"] if n in h))
    out.append("-" * 78)
    if an.exit_env:
        out.append("Состояние в точке return (после всех операторов):")
        for name, v in an.exit_env.items():
            out.append(f"   {name:<6} {d.fmt(v)}")
        out.append("-" * 78)
    out.append("Значения переменных на всех точках программы (объединение):")
    for name, v in an.overall.items():
        out.append(f"   {name:<6} {d.fmt(v)}")
    out.append(f"   возврат: {d.fmt(an.returns)}")
    return "\n".join(out)


def render_markdown_rows(an: Analyzer) -> str:
    d = an.d
    rows = ["| Строка | Код | Событие | Абстрактное состояние |", "|---:|---|---|---|"]
    for e in an.log:
        vars_text = ", ".join(f"`{k} = {d.fmt(v)}`" for k, v in e["vars"].items()) or "—"
        if e.get("dead"):
            vars_text = "недостижимо (⊥)"
        rows.append(f"| {e['line']} | `{e['text']}` | {e['event']} | {vars_text} |")
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Абстрактная интерпретация подпрограммы")
    parser.add_argument("file", nargs="?", default=str(pathlib.Path(__file__).with_name("procedure.py")))
    parser.add_argument("--markdown", action="store_true", help="вывести таблицу в формате Markdown")
    args = parser.parse_args()
    source = pathlib.Path(args.file).read_text(encoding="utf-8")
    domain = SignDomain()
    an = Analyzer(source, domain)
    an.run()
    print(render_markdown_rows(an) if args.markdown else render_text(an))


if __name__ == "__main__":
    sys.exit(main())
