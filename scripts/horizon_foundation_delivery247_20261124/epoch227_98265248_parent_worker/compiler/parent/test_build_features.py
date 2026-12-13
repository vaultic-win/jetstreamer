"""Interpret build.rs feature guards from source; no Cargo, rustc or image reads."""
import json
import operator
from pathlib import Path
import re
import tomllib
import unittest

ROOT = Path('/home/ubuntu/.jetstreamer-private/foundation227-core-98265248-v1022-dec12')
BASE = "epoch227-v1-6-25-checkpoint-98095759"
NEW = "epoch227-v1-6-25-retained-98265248"


def cargo_key(feature):
    return "CARGO_FEATURE_" + feature.upper().replace("-", "_")


class Predicate:
    """Small fail-closed interpreter for the actual Rust Boolean expression."""

    TOKEN = re.compile(r'\s*("(?:[^"\\]|\\.)*"|[A-Za-z_][A-Za-z_0-9]*|::|&&|\|\||==|[!&().,])')

    def __init__(self, source):
        self.tokens = []
        offset = 0
        while source[offset:].strip():
            match = self.TOKEN.match(source, offset)
            if match is None:
                raise AssertionError(f"unsupported production predicate: {source[offset:offset + 80]}")
            self.tokens.append(match[1])
            offset = match.end()
        self.position = 0
        self.tree = self.expression()
        assert self.position == len(self.tokens), self.tokens[self.position:]

    def take(self, token):
        if self.position < len(self.tokens) and self.tokens[self.position] == token:
            self.position += 1
            return True
        return False

    def require(self, token):
        assert self.take(token), (token, self.tokens[self.position:])

    def expression(self, level=0):
        operators = ("||", "&&", "==")
        if level == len(operators):
            return self.atom()
        result = self.expression(level + 1)
        while self.take(operators[level]):
            result = (operators[level], result, self.expression(level + 1))
        return result

    def atom(self):
        if self.take("!"):
            return ("not", self.atom())
        if self.take("&"):
            return self.atom()
        if self.take("("):
            result = self.expression()
            self.require(")")
        else:
            token = self.tokens[self.position]
            self.position += 1
            if token.startswith('"'):
                result = ("literal", json.loads(token))
            elif token == "env" and self.take("::"):
                self.require("var_os")
                self.require("(")
                result = ("env", self.expression())
                self.require(")")
            else:
                assert re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", token), token
                result = ("name", token)
        while self.take("."):
            method = self.tokens[self.position]
            self.position += 1
            self.require("(")
            arguments = []
            if not self.take(")"):
                arguments.append(self.expression())
                while self.take(","):
                    arguments.append(self.expression())
                self.require(")")
            assert method in {"starts_with", "contains", "as_ref", "is_some"}, method
            result = ("method", method, result, arguments)
        return result

    def evaluate(self, names, environment):
        def visit(node):
            kind = node[0]
            if kind == "literal":
                return node[1]
            if kind == "name":
                return names[node[1]]
            if kind == "env":
                return environment.get(visit(node[1]))
            if kind == "not":
                return not visit(node[1])
            if kind in {"&&", "||", "=="}:
                left, right = visit(node[1]), visit(node[2])
                return {"&&": operator.and_, "||": operator.or_, "==": operator.eq}[kind](left, right)
            method, receiver, arguments = node[1], visit(node[2]), [visit(a) for a in node[3]]
            if method == "as_ref":
                assert not arguments
                return receiver
            if method == "is_some":
                assert not arguments
                return receiver is not None
            assert len(arguments) == 1
            return receiver.startswith(arguments[0]) if method == "starts_with" else arguments[0] in receiver
        return visit(self.tree)


class BuildFeatureGate:
    def __init__(self, source):
        # Stop before build metadata, worker validation and all external commands.
        start = source.index("fn main() {") + len("fn main() {")
        stop = source.index('    println!("cargo:rerun-if-env-changed=', start)
        guard = source[start:stop]
        self.constants = dict(re.findall(r'const\s+(\w+):\s*&str\s*=\s*"([^"]+)";', guard))
        table, = re.findall(r'const EPOCH227_WINDOWS: \[&str; (\d+)\] = \[(.*?)\];', guard, re.S)
        symbols = re.findall(r"\bEPOCH227_\w+\b", table[1])
        assert len(symbols) == int(table[0]) and len(set(symbols)) == len(symbols)
        self.windows = [self.constants[name] for name in symbols]
        self.constants["EPOCH227_WINDOWS"] = self.windows
        count, = re.findall(
            r'EPOCH227_WINDOWS\s*\.iter\(\)\s*\.filter\(\|feature\|\s*(.*?)\)\s*\.count\(\)\s*(<=|<|==|>=|>)\s*(\d+)\s*,',
            guard, re.S)
        self.present = Predicate(count[0])
        self.compare_count = {"<=": operator.le, "<": operator.lt, "==": operator.eq,
                              ">=": operator.ge, ">": operator.gt}[count[1]]
        self.limit = int(count[2])
        # The generic exclusive branch is selected for EPOCH227; the preceding
        # special branch is explicitly only feature == EPOCH231.
        assert '(EPOCH227, "epoch 227 hourly checkpoint")' in guard
        assert 'if feature == EPOCH231 && env::var_os(EPOCH231_ADJACENT).is_some()' in guard
        closures = re.findall(
            r'env::vars_os\(\)\.all\(\|\(key, _\)\| \{\s*let key = key.to_string_lossy\(\);\s*(.*?)\s*\}\)',
            guard, re.S)
        assert len(closures) == 2, "build feature guard structure changed"
        self.exclusive = Predicate(closures[1])

    def accepts(self, environment):
        present = sum(self.present.evaluate(self.constants | {"feature": name}, environment)
                      for name in self.windows)
        if not self.compare_count(present, self.limit):
            return False
        base = self.constants["EPOCH227"]
        assert base in environment, "test the actual Cargo base-feature closure"
        return all(self.exclusive.evaluate(self.constants | {"feature": base, "key": key}, environment)
                   for key in environment)


class ParentBuildFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = BuildFeatureGate((ROOT / "jetstreamer-node/build.rs").read_text())
        cls.features = tomllib.loads((ROOT / "jetstreamer-node/Cargo.toml").read_text())["features"]

    def environment(self, *features):
        return {cargo_key(feature): "1" for feature in features}

    def test_actual_cargo_closure_accepts_base_and_new(self):
        self.assertEqual(self.features[NEW], [BASE])
        self.assertEqual(self.features[BASE], [])
        self.assertTrue(self.gate.accepts(self.environment(BASE, NEW)))
        self.assertTrue(self.gate.accepts(self.environment(BASE, NEW, "default")))
        self.assertTrue(self.gate.accepts(self.environment(BASE)))
        self.assertIn(cargo_key(NEW), self.gate.windows)

    def test_existing_windows_remain_accepted(self):
        expected = ["adjacent-98155903", "adjacent-98163407", "retained-98170549",
                    "retained-98178132", "retained-98186081", "retained-98233224", "retained-98241655", "retained-98249569", "retained-98257605"]
        expected = [cargo_key("epoch227-v1-6-25-" + feature) for feature in expected]
        self.assertEqual(self.gate.windows, expected + [cargo_key(NEW)])
        for old in expected:
            with self.subTest(old=old):
                self.assertTrue(self.gate.accepts(self.environment(BASE) | {old: "1"}))

    def test_new_and_every_old_window_are_rejected(self):
        for old in self.gate.windows:
            if old == cargo_key(NEW):
                continue
            with self.subTest(old=old):
                self.assertFalse(self.gate.accepts(self.environment(BASE, NEW) | {old: "1"}))

    def test_new_and_any_unrelated_cargo_feature_are_rejected(self):
        for feature in self.features:
            if feature in {BASE, NEW, "default"}:
                continue
            with self.subTest(feature=feature):
                self.assertFalse(self.gate.accepts(self.environment(BASE, NEW, feature)))
        self.assertFalse(self.gate.accepts(self.environment(BASE, NEW, "unregistered-feature")))

    def test_presence_semantics_and_nonfeature_environment(self):
        environment = self.environment(BASE, NEW) | {"PATH": "/usr/bin", "JETSTREAMER_TEST": "1"}
        self.assertTrue(self.gate.accepts(environment))
        old = cargo_key("epoch227-v1-6-25-retained-98241655")
        for value in ("", "0", "false"):
            with self.subTest(value=value):
                self.assertFalse(self.gate.accepts(environment | {old: value}))


if __name__ == "__main__":
    unittest.main()
