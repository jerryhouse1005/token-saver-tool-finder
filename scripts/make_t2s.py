#!/usr/bin/env python3
"""Maintainer helper: regenerate data/t2s.json (Traditional -> Simplified single-character map).

Needs `pip install opencc-python-reimplemented`. Users of the skill never run this;
find_tools.py only reads the JSON file it writes.
"""
import json
import pathlib

import opencc  # type: ignore

conv = opencc.OpenCC("t2s")
table = {}
for code in range(0x4E00, 0xA000):
    ch = chr(code)
    out = conv.convert(ch)
    if out != ch and len(out) == 1:
        table[ch] = out
path = pathlib.Path(__file__).resolve().parent.parent / "data" / "t2s.json"
path.write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
print(f"wrote {len(table)} characters to {path}")
