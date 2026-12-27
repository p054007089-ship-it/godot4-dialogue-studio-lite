# Godot 4 Dialogue Studio Lite — Schema, Graph Linter & Reader (MIT)

[![License: MIT](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![Python: 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B_zero_deps-blue.svg)](#quick-start)

A minimal, zero-dependency starter for branching NPC dialogue in **Godot 4**: a clean JSON schema, a Python graph validator (`dialogue_lint.py`) that catches dead-end choices and broken story flags, and a basic GDScript reader (`dialogue_reader.gd`).

<p align="center">
  <strong><a href="https://p054007089.itch.io/godot4-dialogue-cutscene-studio" target="_blank" rel="noopener">▶ Try the Free Visual Node Studio on itch.io (Zero Signup)</a></strong>
  &nbsp;&middot;&nbsp;
  <a href="https://hocheung5.gumroad.com/l/godot4-dialogue-cutscene-studio/LAUNCH" target="_blank" rel="noopener">Pro Pack: Offline Editor + 5 Templates + Runtimes ($4.99 w/ Code LAUNCH, Reg. $6.99)</a>
</p>

<p align="center">
  <a href="https://p054007089.itch.io/godot4-dialogue-cutscene-studio" target="_blank" rel="noopener">
    <img src="https://img.itch.zone/aW1nLzM1MDA3MzkxLmdpZg==/original/WMgilN.gif" alt="Godot 4 Dialogue & Branching Cutscene Studio preview" width="630" />
  </a>
</p>

## What Is Included (MIT)

| File | Purpose |
| :--- | :--- |
| `dialogue_lint.py` | Zero-dep Python stdlib linter catching dead-ends, unreachable nodes, orphan choices, and broken flag references |
| `dialogue_reader.gd` | Minimal Godot 4 GDScript reader (zero fake `uid://` strings) |
| Dialogue JSON schema + sample | Clean structure for Speaker, Choice, Condition/Flag, and Event nodes |

## Quick Start

```bash
python3 dialogue_lint.py sample_dialogue.json
```

## Lite (MIT) vs. Optional Pro Studio

| Capability | Lite (this repo) | [Pro Studio ($4.99 w/ `LAUNCH`, Reg. $6.99)](https://hocheung5.gumroad.com/l/godot4-dialogue-cutscene-studio/LAUNCH) |
| :--- | :---: | :---: |
| Dialogue JSON schema + `dialogue_lint.py` + `dialogue_reader.gd` | Included | Included |
| Offline Pro visual node editor (unlimited scenes, save/load JSON) | Browser 1-scene demo | **Included** |
| Full Godot 4 runtime (`dialogue_runner.gd`, `dialogue_box.gd`, `dialogue_flags.gd`) + Unity `DialogueRunner.cs` | — | **Included** |
| 5 genre templates (Shopkeeper, Detective, Boss Pre-Fight, Quest Turn-In, Tutorial NPC) | — | **Included** |
| Branching CSV localization export + automated `unittest` suite | — | **Included** |

## Honest Scope

The GDScript and C# runtimes are written to Godot 4.x and Unity specifications and verified via automated graph-validator and unit tests (not executed inside a live editor binary). AI coding and documentation assistants were used during authoring. MIT licensed.
