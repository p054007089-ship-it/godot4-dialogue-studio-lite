#!/usr/bin/env python3
"""
dialogue_lint.py - free MIT validator for branching dialogue graphs (Python 3.9+, standard library only).

Checks a dialogue graph saved in the Dialogue Studio JSON format and reports problems that otherwise only show up
as soft-locks or silent bugs in game: dead ends, broken links, unreachable nodes, orphan choices, undefined flags,
flag type mismatches, bad operators, endless loops and unused flags.

    python3 dialogue_lint.py scene.json
    python3 dialogue_lint.py scenes_folder/ --json

Exit code: 0 = no errors, 1 = at least one error, 2 = usage / file problem.

Graph format (schema "dialogue-studio/1"):
    {"schema": "dialogue-studio/1", "name": "...", "start": "n1", "flags": {"gold": 30, "met": false},
     "nodes": [ {"id": "n1", "type": "say", "speaker": "Mira", "portrait": "happy", "text": "Hi!", "next": "n2"},
                {"id": "n2", "type": "choice", "text": "...", "choices": [{"text": "A", "next": "n3",
                    "require": {"flag": "gold", "op": ">=", "value": 10}}]},
                {"id": "n3", "type": "condition", "flag": "met", "op": "==", "value": true, "then": "n4", "else": "n5"},
                {"id": "n4", "type": "set", "flag": "gold", "op": "add", "value": -10, "next": "n5"},
                {"id": "n5", "type": "event", "name": "open_shop", "args": {}, "next": "n6"},
                {"id": "n6", "type": "end"} ]}
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

NODE_TYPES = ("say", "choice", "condition", "set", "event", "end")
COMPARE_OPS = ("==", "!=", ">", ">=", "<", "<=")
SET_OPS = ("set", "add")


def _finding(severity: str, code: str, node: str | None, message: str) -> dict[str, Any]:
    return {"severity": severity, "code": code, "node": node, "message": message}


def _is_bool(v: Any) -> bool:
    return isinstance(v, bool)


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _kind(v: Any) -> str:
    return "bool" if _is_bool(v) else "int" if _is_int(v) else "other"


def edges_of(node: dict[str, Any]) -> list[str]:
    """Return every outgoing target id referenced by a node (may include unknown ids)."""
    t = node.get("type")
    if t in ("say", "set", "event"):
        return [node["next"]] if node.get("next") else []
    if t == "condition":
        return [x for x in (node.get("then"), node.get("else")) if x]
    if t == "choice":
        return [c["next"] for c in node.get("choices", []) if isinstance(c, dict) and c.get("next")]
    return []


def lint(graph: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    nodes = graph.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        return [_finding("error", "NO_NODES", None, "Graph has no nodes.")]
    flags = graph.get("flags") if isinstance(graph.get("flags"), dict) else {}

    ids: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for n in nodes:
        nid = n.get("id") if isinstance(n, dict) else None
        if not isinstance(nid, str) or not nid:
            out.append(_finding("error", "MISSING_ID", None, "A node has no string id."))
            continue
        if nid in by_id:
            out.append(_finding("error", "DUPLICATE_ID", nid, f"Node id '{nid}' is used more than once."))
            continue
        ids.append(nid)
        by_id[nid] = n
        if n.get("type") not in NODE_TYPES:
            out.append(_finding("error", "BAD_NODE_TYPE", nid, f"Unknown node type '{n.get('type')}'. Use one of: {', '.join(NODE_TYPES)}."))

    start = graph.get("start")
    if not start:
        out.append(_finding("error", "MISSING_START", None, "Graph has no 'start' node id."))
    elif start not in by_id:
        out.append(_finding("error", "START_NOT_FOUND", None, f"Start node '{start}' does not exist."))

    used_flags: set[str] = set()

    def check_flag(nid: str, flag: Any, op: Any, value: Any, compare: bool) -> None:
        if not isinstance(flag, str) or not flag:
            out.append(_finding("error", "UNDEFINED_FLAG", nid, "Flag name is empty."))
            return
        used_flags.add(flag)
        if flag not in flags:
            out.append(_finding("error", "UNDEFINED_FLAG", nid, f"Flag '{flag}' is not declared in 'flags'."))
            return
        declared = _kind(flags[flag])
        if compare:
            if op not in COMPARE_OPS:
                out.append(_finding("error", "BAD_OPERATOR", nid, f"Operator '{op}' is not one of {', '.join(COMPARE_OPS)}."))
            elif declared == "bool" and op not in ("==", "!="):
                out.append(_finding("error", "BAD_OPERATOR", nid, f"Bool flag '{flag}' only supports == and !=."))
        else:
            if op not in SET_OPS:
                out.append(_finding("error", "BAD_OPERATOR", nid, f"Set operator '{op}' must be 'set' or 'add'."))
            elif op == "add" and declared != "int":
                out.append(_finding("error", "BAD_OPERATOR", nid, f"'add' needs an int flag; '{flag}' is {declared}."))
        if _kind(value) != declared:
            out.append(_finding("error", "FLAG_TYPE_MISMATCH", nid, f"Flag '{flag}' is {declared} but the value {json.dumps(value)} is {_kind(value)}."))

    for nid in ids:
        n = by_id[nid]
        t = n.get("type")
        if t == "say":
            if not str(n.get("text", "")).strip():
                out.append(_finding("warning", "EMPTY_TEXT", nid, "Speaker line has no text."))
            if not n.get("next"):
                out.append(_finding("error", "DEAD_END", nid, "Speaker line has no 'next' link."))
        elif t in ("set", "event"):
            if not n.get("next"):
                out.append(_finding("error", "DEAD_END", nid, f"{t} node has no 'next' link."))
            if t == "set":
                check_flag(nid, n.get("flag"), n.get("op"), n.get("value"), compare=False)
            elif not str(n.get("name", "")).strip():
                out.append(_finding("error", "EMPTY_EVENT_NAME", nid, "Event node has no name."))
        elif t == "condition":
            check_flag(nid, n.get("flag"), n.get("op"), n.get("value"), compare=True)
            for branch in ("then", "else"):
                if not n.get(branch):
                    out.append(_finding("error", "DEAD_END", nid, f"Condition has no '{branch}' branch."))
        elif t == "choice":
            options = n.get("choices")
            if not isinstance(options, list) or not options:
                out.append(_finding("error", "DEAD_END", nid, "Choice node has no options."))
            else:
                for i, c in enumerate(options, 1):
                    if not isinstance(c, dict) or not str(c.get("text", "")).strip():
                        out.append(_finding("error", "ORPHAN_CHOICE", nid, f"Option {i} has no text."))
                        continue
                    if not c.get("next"):
                        out.append(_finding("error", "ORPHAN_CHOICE", nid, f"Option {i} ('{c.get('text')}') has no target."))
                    req = c.get("require")
                    if req is not None:
                        check_flag(nid, req.get("flag"), req.get("op"), req.get("value"), compare=True)

        for target in edges_of(n):
            if target not in by_id:
                out.append(_finding("error", "BROKEN_REF", nid, f"Link points to unknown node '{target}'."))

    # reachability
    if start in by_id:
        seen: set[str] = set()
        stack = [start]
        while stack:
            cur = stack.pop()
            if cur in seen or cur not in by_id:
                continue
            seen.add(cur)
            stack.extend(edges_of(by_id[cur]))
        for nid in ids:
            if nid not in seen:
                out.append(_finding("warning", "UNREACHABLE_NODE", nid, "Node can never be reached from the start node."))
        # nodes that can never reach an end node
        rev: dict[str, list[str]] = {i: [] for i in ids}
        for nid in ids:
            for tgt in edges_of(by_id[nid]):
                if tgt in rev:
                    rev[tgt].append(nid)
        can_end: set[str] = set()
        stack = [i for i in ids if by_id[i].get("type") == "end"]
        while stack:
            cur = stack.pop()
            if cur in can_end:
                continue
            can_end.add(cur)
            stack.extend(rev.get(cur, []))
        trapped = [i for i in ids if i in seen and i not in can_end]
        dead_end_ids = {f["node"] for f in out if f["code"] == "DEAD_END"}
        trapped = [i for i in trapped if i not in dead_end_ids]
        if trapped:
            out.append(_finding("warning", "INFINITE_LOOP", trapped[0], f"{len(trapped)} reachable node(s) can never reach an 'end' node (endless loop)."))

    for name in flags:
        if name not in used_flags:
            out.append(_finding("warning", "UNUSED_FLAG", None, f"Flag '{name}' is declared but never used."))
    return out


def summarize(findings: list[dict[str, Any]]) -> dict[str, Any]:
    errs = sum(1 for f in findings if f["severity"] == "error")
    return {"errors": errs, "warnings": len(findings) - errs, "clean": errs == 0, "findings": findings}


def load_graph(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lint branching dialogue graphs (Dialogue Studio JSON)")
    ap.add_argument("path", help="A .json graph or a folder of .json graphs")
    ap.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = ap.parse_args(argv)
    target = Path(args.path)
    files = sorted(target.rglob("*.json")) if target.is_dir() else [target]
    if not files or not all(f.is_file() for f in files):
        print(f"No graph found: {args.path}", file=sys.stderr)
        return 2
    results = {}
    code = 0
    for f in files:
        try:
            graph = load_graph(f)
        except (OSError, ValueError) as exc:
            print(f"Cannot read {f}: {exc}", file=sys.stderr)
            return 2
        res = summarize(lint(graph))
        results[str(f)] = res
        if not res["clean"]:
            code = 1
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for name, res in results.items():
            print(f"{name}: {res['errors']} error(s), {res['warnings']} warning(s)")
            for fd in res["findings"]:
                where = f" [{fd['node']}]" if fd["node"] else ""
                print(f"  {fd['severity'].upper():7} {fd['code']}{where}: {fd['message']}")
    return code


if __name__ == "__main__":
    sys.exit(main())
