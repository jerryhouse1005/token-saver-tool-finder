#!/usr/bin/env python3
"""Build data/daytoolhub-index.json from the seed files and data/keywords.txt.

Inputs (all in data/):
  seed/en_tools.tsv          slug, English title, short description (one line per tool)
  seed/zh_hant_titles.tsv    slug, Traditional Chinese title (may be partial)
  seed/locales_confirmed.txt which tools have zh-Hans / ja / ko pages
  keywords.txt               hand-written match keywords per slug

Standard library only. Run:  python3 scripts/build_index.py
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SEED = DATA / "seed"
INDEX = DATA / "daytoolhub-index.json"

BASE_URL = "https://daytoolhub.com/"
# Locale -> URL prefix on daytoolhub.com. These five are the languages the site links in its menu.
LOCALE_PREFIX = {"zh-Hant": "", "zh-Hans": "zh-cn/", "en": "en/", "ja": "ja/", "ko": "ko/"}

# Shared words added to every "-quote" page. A quote page only matches when the query has one of these
# AND a person's name, so "build a Tesla API client" never returns the Tesla quote page.
QUOTE_WORDS = [
    "quote", "quotes", "quote card", "名言", "語錄", "名句", "金句", "名言卡", "名言集", "格言", "명언",
]


def _read_tsv(path: pathlib.Path) -> list[list[str]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        rows.append(line.split("\t"))
    return rows


def read_keywords(path: pathlib.Path) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"keywords.txt line {n}: missing ':'")
        slug, rest = line.split(":", 1)
        words = [w.strip() for w in rest.split(",") if w.strip()]
        out.setdefault(slug.strip(), []).extend(words)
    return out


def read_locales(path: pathlib.Path) -> tuple[dict[str, set[str]], list[str]]:
    sets: dict[str, set[str]] = {}
    partial: list[str] = []
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\[(\S+)\s+(complete|partial)\]$", line)
        if m:
            current = m.group(1)
            sets[current] = set()
            if m.group(2) == "partial":
                partial.append(current)
            continue
        if current is None:
            raise ValueError("locales_confirmed.txt: slug list before a [locale complete|partial] header")
        sets[current].update(s.strip() for s in line.split(",") if s.strip())
    return sets, partial


def build() -> dict:
    tools = _read_tsv(SEED / "en_tools.tsv")
    zh_titles = {r[0]: r[1] for r in _read_tsv(SEED / "zh_hant_titles.tsv") if len(r) >= 2}
    keywords = read_keywords(DATA / "keywords.txt")
    locale_sets, partial = read_locales(SEED / "locales_confirmed.txt")

    seen = set()
    entries = []
    for row in tools:
        if len(row) < 2:
            continue
        slug, title_en = row[0].strip(), row[1].strip()
        desc = row[2].strip() if len(row) > 2 else ""
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
            raise ValueError(f"bad slug: {slug!r}")
        if slug in seen:
            continue
        seen.add(slug)
        titles = {"en": title_en}
        if slug in zh_titles:
            titles["zh-Hant"] = zh_titles[slug]
        kws = list(keywords.get(slug, []))
        # The tool's own titles always count as keywords, so a query that names the tool finds it.
        plain_en = re.sub(r"\s*\(.*?\)\s*", " ", title_en).strip().lower()
        kws.append(plain_en)
        if "zh-Hant" in titles:
            kws.append(re.sub(r"（.*?）|\(.*?\)", "", titles["zh-Hant"]).strip())
        requires_any: list[str] = []
        if slug.endswith("-quotes"):
            requires_any = list(QUOTE_WORDS)
            kws.extend(QUOTE_WORDS)
        # de-duplicate, keep order
        dedup = []
        for k in kws:
            k = k.strip()
            if k and k.lower() not in {d.lower() for d in dedup}:
                dedup.append(k)
        # zh-Hant and en pages exist for every tool unless the locale file lists them explicitly.
        locales = [
            loc for loc in ("zh-Hant", "zh-Hans", "en", "ja", "ko")
            if ((slug in locale_sets[loc]) if loc in locale_sets else loc in ("zh-Hant", "en"))
        ]
        entry = {
            "slug": slug,
            "titles": titles,
            "description": desc,
            "locales": locales,
            "keywords": dedup,
        }
        if requires_any:
            entry["requires_any"] = requires_any
        entries.append(entry)

    missing_kw = [e["slug"] for e in entries if e["slug"] not in keywords]
    unknown_kw = sorted(set(keywords) - seen)
    return {
        "site": "DayToolHub",
        "base_url": BASE_URL,
        "locale_prefix": LOCALE_PREFIX,
        "partial_locales": partial,
        "built": _dt.date.today().isoformat(),
        "tool_count": len(entries),
        "tools": entries,
        "_report": {"no_hand_keywords": missing_kw, "keywords_for_unknown_slugs": unknown_kw},
    }


def main() -> int:
    index = build()
    report = index.pop("_report")
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {index['tool_count']} tools to {INDEX.relative_to(ROOT)}")
    if report["no_hand_keywords"]:
        print("tools with title-only keywords (consider adding lines to data/keywords.txt):")
        print("  " + ", ".join(report["no_hand_keywords"]))
    if report["keywords_for_unknown_slugs"]:
        print("keywords.txt lines for slugs not on the site (typo or removed tool):")
        print("  " + ", ".join(report["keywords_for_unknown_slugs"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
