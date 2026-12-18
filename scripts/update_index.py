#!/usr/bin/env python3
"""Refresh the DayToolHub index from the live site, then rebuild data/daytoolhub-index.json.

Reads https://daytoolhub.com/llms.txt and the five language sitemaps, rewrites the files in
data/seed/, keeps data/keywords.txt as it is, and runs build_index.py.

  python3 scripts/update_index.py                 # fetch from the site
  python3 scripts/update_index.py --source-dir D  # use saved copies: D/llms.txt, D/sitemap-zh.xml, ...

Standard library only. It only reads public pages; nothing is sent anywhere.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "seed"
SITE = "https://daytoolhub.com/"
SITEMAPS = {"zh-Hant": "sitemap-zh.xml", "zh-Hans": "sitemap-zh-cn.xml", "en": "sitemap-en.xml",
            "ja": "sitemap-ja.xml", "ko": "sitemap-ko.xml"}
PREFIX_TO_LOCALE = {"": "zh-Hant", "zh-cn": "zh-Hans", "en": "en", "ja": "ja", "ko": "ko"}
USER_AGENT = "tool-finder-skill-index-updater/1.0"

ENTRY = re.compile(r"^\s*-\s*\[(?P<title>[^\]]+)\]\((?P<url>https://daytoolhub\.com/(?:(?P<prefix>[a-z-]+)/)?tools/(?P<slug>[a-z0-9-]+)/)\)\s*:?\s*(?P<desc>.*)$")
LOC = re.compile(r"<loc>\s*https://daytoolhub\.com/(?:(?P<prefix>[a-z-]+)/)?tools/(?P<slug>[a-z0-9-]+)/\s*</loc>")


def fetch(name: str, source_dir: pathlib.Path | None) -> str:
    if source_dir:
        return (source_dir / name).read_text(encoding="utf-8")
    req = urllib.request.Request(SITE + name, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 (fixed https URL)
        return resp.read().decode("utf-8", errors="replace")


def parse_llms(text: str) -> dict[str, dict[str, tuple[str, str]]]:
    """Return {locale: {slug: (title, description)}} from llms.txt tool lines."""
    out: dict[str, dict[str, tuple[str, str]]] = {}
    for line in text.splitlines():
        m = ENTRY.match(line)
        if not m:
            continue
        loc = PREFIX_TO_LOCALE.get(m.group("prefix") or "")
        if not loc:
            continue
        desc = re.sub(r"^(Free|免費|免费)\s*[·・]\s*", "", m.group("desc").strip())
        out.setdefault(loc, {}).setdefault(m.group("slug"), (m.group("title").strip(), desc))
    return out


def parse_sitemap(text: str, locale: str) -> list[str]:
    slugs = []
    for m in LOC.finditer(text):
        if PREFIX_TO_LOCALE.get(m.group("prefix") or "") == locale and m.group("slug") not in slugs:
            slugs.append(m.group("slug"))
    return slugs


def _clean(s: str) -> str:
    return s.replace("\t", " ").replace("\n", " ").strip()


def write_seed(llms: dict, sitemaps: dict[str, list[str]], when: str) -> int:
    en = llms.get("en", {})
    zh = llms.get("zh-Hant", {})
    order = list(en) + [s for s in zh if s not in en]
    lines = [f"# slug\tEnglish title\tshort description  (source: {SITE}llms.txt, read {when})"]
    for slug in order:
        title, desc = en.get(slug) or (zh[slug][0], zh[slug][1])
        lines.append(f"{slug}\t{_clean(title)}\t{_clean(desc)}")
    (SEED / "en_tools.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    zl = [f"# slug\t繁體中文標題 (source: {SITE}llms.txt, read {when})"]
    zl += [f"{slug}\t{_clean(t)}" for slug, (t, _) in zh.items()]
    (SEED / "zh_hant_titles.tsv").write_text("\n".join(zl) + "\n", encoding="utf-8")

    loc_lines = [f"# Locale pages listed in the live sitemaps, read {when} by update_index.py."]
    for loc, slugs in sitemaps.items():
        loc_lines.append(f"[{loc} complete]")
        loc_lines.append(", ".join(slugs))
    (SEED / "locales_confirmed.txt").write_text("\n".join(loc_lines) + "\n", encoding="utf-8")
    return len(order)


def main(argv: list[str] | None = None) -> int:
    import datetime as dt

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source-dir", type=pathlib.Path, help="read saved copies instead of the live site")
    args = ap.parse_args(argv)

    llms = parse_llms(fetch("llms.txt", args.source_dir))
    if not llms.get("en"):
        print("llms.txt had no English tool lines; nothing was changed.", file=sys.stderr)
        return 1
    sitemaps = {loc: parse_sitemap(fetch(name, args.source_dir), loc) for loc, name in SITEMAPS.items()}
    if not sitemaps["zh-Hant"] or not sitemaps["en"]:
        print("A sitemap came back empty; nothing was changed.", file=sys.stderr)
        return 1
    n = write_seed(llms, sitemaps, dt.date.today().isoformat())
    print(f"seed files updated: {n} tools; " + ", ".join(f"{k} {len(v)}" for k, v in sitemaps.items()))

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import build_index  # noqa: E402

    return build_index.main()


if __name__ == "__main__":
    sys.exit(main())
