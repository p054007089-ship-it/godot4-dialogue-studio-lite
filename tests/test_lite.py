#!/usr/bin/env python3
"""Tests for the free MIT Lite pack (dialogue_lint.py, sample_dialogue.json, dialogue_reader.gd). Python 3.9+ stdlib only.

Run from the repo root:   python3 -m unittest discover -s tests -v
Honest scope: dialogue_reader.gd is written to Godot 4.x specifications and is not executed inside an editor here.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dialogue_lint as dl  # noqa: E402

SAMPLE = json.loads((ROOT / "sample_dialogue.json").read_text(encoding="utf-8"))
READER = (ROOT / "dialogue_reader.gd").read_text(encoding="utf-8")
RULES = {"start": "a", "flags": {"gold": 10, "met": False}, "nodes": [
    {"id": "a", "type": "say", "speaker": "A", "text": "hi", "next": "m"},
    {"id": "m", "type": "set", "flag": "met", "op": "set", "value": True, "next": "pay"},
    {"id": "pay", "type": "set", "flag": "gold", "op": "add", "value": -5, "next": "c"},
    {"id": "c", "type": "choice", "text": "?", "choices": [{"text": "x", "next": "fin"}, {"text": "y", "next": "fin"}]},
    {"id": "fin", "type": "end"}]}


def codes(g: dict) -> set[str]:
    return {f["code"] for f in dl.lint(g)}


def node(g: dict, nid: str) -> dict:
    return next(n for n in g["nodes"] if n["id"] == nid)


class TestLinter(unittest.TestCase):
    def test_sample_and_rules_graph_are_clean(self) -> None:
        self.assertEqual(dl.lint(SAMPLE), [])
        self.assertEqual(dl.lint(RULES), [])
        self.assertEqual(SAMPLE["schema"], "dialogue-studio/1")

    def test_every_error_rule_fires(self) -> None:
        cases = {
            "DEAD_END": lambda g: node(g, "a").update(next=""),
            "BROKEN_REF": lambda g: node(g, "a").update(next="nope"),
            "ORPHAN_CHOICE": lambda g: node(g, "c")["choices"][1].update(next=""),
            "UNDEFINED_FLAG": lambda g: node(g, "m").update(flag="ghost"),
            "FLAG_TYPE_MISMATCH": lambda g: node(g, "m").update(value=3),
            "BAD_OPERATOR": lambda g: node(g, "pay").update(op="multiply"),
            "DUPLICATE_ID": lambda g: g["nodes"].append(copy.deepcopy(g["nodes"][0])),
            "MISSING_START": lambda g: g.update(start=""),
            "START_NOT_FOUND": lambda g: g.update(start="zzz"),
            "BAD_NODE_TYPE": lambda g: node(g, "a").update(type="shout"),
        }
        for code, mutate in cases.items():
            g = copy.deepcopy(RULES)
            mutate(g)
            self.assertIn(code, codes(g), code)

    def test_warnings_fire(self) -> None:
        g = copy.deepcopy(RULES)
        g["nodes"].append({"id": "stray", "type": "say", "speaker": "X", "text": "lost", "next": "fin"})
        g["flags"]["spare"] = 0
        node(g, "a")["text"] = ""
        found = {f["code"]: f["severity"] for f in dl.lint(g)}
        self.assertEqual(found["UNREACHABLE_NODE"], "warning")
        self.assertEqual(found["UNUSED_FLAG"], "warning")
        self.assertEqual(found["EMPTY_TEXT"], "warning")

    def test_endless_loop_detected(self) -> None:
        loop = {"start": "a", "flags": {}, "nodes": [{"id": "a", "type": "say", "speaker": "A", "text": "x", "next": "b"}, {"id": "b", "type": "say", "speaker": "B", "text": "y", "next": "a"}]}
        self.assertIn("INFINITE_LOOP", codes(loop))

    def test_cli_exit_codes_and_json(self) -> None:
        lint_py = ROOT / "dialogue_lint.py"
        with tempfile.TemporaryDirectory() as td:
            bad = copy.deepcopy(SAMPLE)
            node(bad, "greet")["next"] = ""
            self.assertIn("DEAD_END", codes(bad))
            p = Path(td) / "bad.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            ok = subprocess.run([sys.executable, str(lint_py), str(ROOT / "sample_dialogue.json")], capture_output=True, text=True)
            ko = subprocess.run([sys.executable, str(lint_py), str(p), "--json"], capture_output=True, text=True)
            missing = subprocess.run([sys.executable, str(lint_py), str(Path(td) / "none.json")], capture_output=True, text=True)
        self.assertEqual((ok.returncode, ko.returncode, missing.returncode), (0, 1, 2))
        self.assertFalse(list(json.loads(ko.stdout).values())[0]["clean"])


class TestReaderScript(unittest.TestCase):
    def test_reader_structure(self) -> None:
        for token in ["extends Node", "signal line", "signal options", "signal finished", "func load_file", "func start", "func next", "func pick",
                      '"say":', '"choice":', '"end":', "needs the Pro runner"]:
            self.assertIn(token, READER)
        self.assertNotIn("uid://", READER)
        self.assertNotIn("\n    ", READER.replace("\n    #", ""), "indent with tabs")
        for line in READER.splitlines():
            if line.strip().startswith("func "):
                self.assertTrue(line.rstrip().endswith(":"), line)
        stripped = READER
        self.assertEqual(stripped.count("("), stripped.count(")"))
        self.assertEqual(stripped.count("["), stripped.count("]"))

    def test_lite_stays_lite(self) -> None:
        text = READER + (ROOT / "dialogue_lint.py").read_text(encoding="utf-8")
        for pro_only in ["DialogueRunner", "export_godot", "export_unity", "export_csv", "simulate", "dialogue-runtime", "visible_characters"]:
            self.assertNotIn(pro_only, text)


if __name__ == "__main__":
    unittest.main()
