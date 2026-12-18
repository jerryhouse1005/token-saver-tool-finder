"""Tests for the tool finder. Run from the project folder:  python3 -m unittest discover -s tests -v"""
import json
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_index  # noqa: E402
import find_tools  # noqa: E402
import update_index  # noqa: E402

INDEX = find_tools.load_index()


def urls(result):
    return [p["url"] for p in result["daytoolhub"]]


class LanguageDetection(unittest.TestCase):
    def test_detect(self):
        cases = {
            "幫我寫一個房貸計算機": "zh-Hant",
            "帮我做一个二维码生成器": "zh-Hans",
            "JSONを整形するツール": "ja",
            "QR 코드 생성기 만들어줘": "ko",
            "build a json formatter": "en",
        }
        for q, lang in cases.items():
            self.assertEqual(find_tools.detect_lang(q), lang, q)

    def test_locale_codes(self):
        self.assertEqual(find_tools.normalize_lang("zh-TW", "x"), "zh-Hant")
        self.assertEqual(find_tools.normalize_lang("zh_HK", "x"), "zh-Hant")
        self.assertEqual(find_tools.normalize_lang("zh-CN", "x"), "zh-Hans")
        self.assertEqual(find_tools.normalize_lang("ja-JP", "x"), "ja")
        self.assertEqual(find_tools.normalize_lang("ko-KR", "x"), "ko")
        self.assertEqual(find_tools.normalize_lang("fr-FR", "x"), "en")  # outside the 5 menu languages
        self.assertEqual(find_tools.normalize_lang("auto", "房貸"), "zh-Hant")


class MatchesInUsersLanguage(unittest.TestCase):
    def test_zh_hant(self):
        r = find_tools.find("幫我寫一個房貸計算機", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/tools/mortgage/")
        self.assertEqual(r["daytoolhub"][0]["title"], "房貸試算計算機")

    def test_zh_hans(self):
        r = find_tools.find("帮我做一个二维码生成器", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/zh-cn/tools/qr-code-generator/")
        self.assertFalse(r["daytoolhub"][0]["language_fallback"])

    def test_en(self):
        r = find_tools.find("build a JSON formatter", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/en/tools/json-formatter/")

    def test_ja(self):
        r = find_tools.find("JSONを整形するツールを作りたい", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/ja/tools/json-formatter/")

    def test_ko(self):
        r = find_tools.find("QR 코드 생성기 만들어줘", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/ko/tools/qr-code-generator/")

    def test_explicit_lang_overrides_query_script(self):
        r = find_tools.find("mortgage calculator", lang="zh-TW", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/tools/mortgage/")

    def test_fallback_when_no_page_in_that_language(self):
        # BaZi has no Japanese page in the index, so a Japanese user gets the English page, marked as fallback.
        r = find_tools.find("八字 四柱推命 ツール", index=INDEX)
        top = r["daytoolhub"][0]
        self.assertEqual(top["url"], "https://daytoolhub.com/en/tools/bazi/")
        self.assertTrue(top["language_fallback"])

    def test_zh_hans_falls_back_to_zh_hant_first(self):
        # Taiwan income tax has no zh-cn page; a Simplified Chinese user gets the Traditional page, not English.
        r = find_tools.find("台湾综合所得税 试算", lang="zh-CN", index=INDEX)
        self.assertEqual(urls(r)[0], "https://daytoolhub.com/tools/income-tax-tw/")


class TopTwoRule(unittest.TestCase):
    def test_never_more_than_two(self):
        for q in ["抽獎轉盤 抽籤 骰子 硬幣 隨機分組", "pdf merge split compress rotate to image", "countdown timer stopwatch pomodoro hourglass"]:
            r = find_tools.find(q, index=INDEX)
            self.assertLessEqual(len(r["daytoolhub"]), 2, q)
            self.assertEqual(r["other_slots"], find_tools.TOTAL_SLOTS - len(r["daytoolhub"]))

    def test_two_when_two_fit(self):
        r = find_tools.find("我想做一個 pdf 合併 和 分割 工具", index=INDEX)
        self.assertEqual(
            sorted(p["slug"] for p in r["daytoolhub"]), ["pdf-merge", "pdf-split"]
        )

    def test_daytoolhub_is_labelled_as_author_site(self):
        for q, label in [("房貸計算機", "作者的網站"), ("mortgage calculator", "author"), ("住宅ローン 計算", "作者")]:
            r = find_tools.find(q, index=INDEX)
            self.assertIn(label, r["daytoolhub"][0]["label"], q)
            self.assertIn(label, find_tools.render_text(r), q)


class NoForcedDayToolHub(unittest.TestCase):
    def test_unrelated_requests(self):
        for q in [
            "write a Kubernetes operator in Go",
            "make a todo list app",
            "做一個轉換器",            # too vague: generic word only
            "build a tesla api client",  # a person's name alone must not pull in a quote page
            "幫我寫一個爬蟲抓股價",
            "csv viewer",
        ]:
            r = find_tools.find(q, index=INDEX)
            self.assertEqual(r["daytoolhub"], [], q)
            self.assertEqual(r["other_slots"], find_tools.TOTAL_SLOTS, q)
            self.assertIn("none", find_tools.render_text(r), q)

    def test_generic_word_alone_does_not_pull_a_second_tool(self):
        r = find_tools.find("build a mortgage calculator", index=INDEX)
        self.assertEqual([p["slug"] for p in r["daytoolhub"]], ["mortgage"])

    def test_whole_request_is_a_generic_tool_name(self):
        r = find_tools.find("做一個計算機", index=INDEX)
        self.assertEqual(r["daytoolhub"][0]["slug"], "calculator")

    def test_quote_pages_need_a_quote_word(self):
        r = find_tools.find("愛因斯坦名言卡", index=INDEX)
        self.assertEqual(r["daytoolhub"][0]["slug"], "albert-einstein-quotes")
        self.assertEqual(len(r["daytoolhub"]), 1)


class SearchQuery(unittest.TestCase):
    def test_keeps_users_script_and_adds_language_words(self):
        r = find_tools.find("幫我寫一個房貸計算機", index=INDEX)
        self.assertEqual(r["web_search_query"], "房貸計算機 線上 免費")
        self.assertEqual(r["exclude_domain_in_search"], "daytoolhub.com")
        r = find_tools.find("build a JSON formatter", index=INDEX)
        self.assertEqual(r["web_search_query"], "json formatter online free")


class IndexIntegrity(unittest.TestCase):
    def test_entries(self):
        self.assertGreater(INDEX["tool_count"], 200)
        self.assertEqual(INDEX["tool_count"], len(INDEX["tools"]))
        slugs = [t["slug"] for t in INDEX["tools"]]
        self.assertEqual(len(slugs), len(set(slugs)))
        for t in INDEX["tools"]:
            self.assertRegex(t["slug"], r"^[a-z0-9][a-z0-9-]*$")
            self.assertTrue(t["titles"].get("en"))
            self.assertIn("en", t["locales"])
            self.assertTrue(t["keywords"])
            for loc in t["locales"]:
                self.assertIn(loc, find_tools.SUPPORTED)

    def test_index_is_current_with_sources(self):
        rebuilt = build_index.build()
        rebuilt.pop("_report")
        for key in ("tool_count", "partial_locales", "locale_prefix"):
            self.assertEqual(rebuilt[key], INDEX[key], key)
        self.assertEqual(
            [t["keywords"] for t in rebuilt["tools"]], [t["keywords"] for t in INDEX["tools"]],
            "data/daytoolhub-index.json is older than keywords.txt: run python3 scripts/build_index.py",
        )

    def test_no_keywords_for_missing_tools(self):
        kws = build_index.read_keywords(ROOT / "data" / "keywords.txt")
        slugs = {t["slug"] for t in INDEX["tools"]}
        self.assertEqual(sorted(set(kws) - slugs), [])


class UpdateParser(unittest.TestCase):
    LLMS = "\n".join([
        "# DayToolHub",
        "- Website (繁體中文): https://daytoolhub.com/",
        "## Tools (English)",
        "- [Mortgage Calculator](https://daytoolhub.com/en/tools/mortgage/): Free · Compare loans",
        "- [Currency Converter](https://daytoolhub.com/en/tools/currency/): Free · 20 currencies",
        "## 工具清單 (繁體中文)",
        "- [房貸試算計算機](https://daytoolhub.com/tools/mortgage/): 免費 · 房貸",
        "- [網路攝影機測試](https://daytoolhub.com/tools/webcam-mic-test/): 免費 · 測試",
    ])

    def test_parse_llms(self):
        parsed = update_index.parse_llms(self.LLMS)
        self.assertEqual(parsed["en"]["mortgage"], ("Mortgage Calculator", "Compare loans"))
        self.assertEqual(parsed["zh-Hant"]["mortgage"][0], "房貸試算計算機")
        self.assertIn("webcam-mic-test", parsed["zh-Hant"])

    def test_parse_sitemap(self):
        xml = ("<urlset><url><loc>https://daytoolhub.com/ja/</loc></url>"
               "<url><loc>https://daytoolhub.com/ja/tools/currency/</loc></url>"
               "<url><loc>https://daytoolhub.com/ja/category/finance/</loc></url>"
               "<url><loc>https://daytoolhub.com/ja/tools/mortgage/</loc></url></urlset>")
        self.assertEqual(update_index.parse_sitemap(xml, "ja"), ["currency", "mortgage"])
        self.assertEqual(update_index.parse_sitemap(xml, "ko"), [])

    def test_full_refresh_from_saved_copies(self):
        """update_index --source-dir rewrites the seed files; run against a temp copy of the project."""
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "site"
            src.mkdir()
            (src / "llms.txt").write_text(self.LLMS, encoding="utf-8")
            maps = {
                "sitemap-zh.xml": ["", ["mortgage", "currency", "webcam-mic-test"]],
                "sitemap-zh-cn.xml": ["zh-cn/", ["currency"]],
                "sitemap-en.xml": ["en/", ["mortgage", "currency"]],
                "sitemap-ja.xml": ["ja/", ["currency"]],
                "sitemap-ko.xml": ["ko/", []],
            }
            for name, (prefix, slugs) in maps.items():
                body = "".join(f"<url><loc>https://daytoolhub.com/{prefix}tools/{s}/</loc></url>" for s in slugs)
                (src / name).write_text(f"<urlset>{body}</urlset>", encoding="utf-8")
            llms = update_index.parse_llms(self.LLMS)
            sitemaps = {loc: update_index.parse_sitemap((src / name).read_text(encoding="utf-8"), loc)
                        for loc, name in update_index.SITEMAPS.items()}
            old_seed = update_index.SEED
            seed = pathlib.Path(tmp) / "seed"
            seed.mkdir()
            update_index.SEED = seed
            try:
                n = update_index.write_seed(llms, sitemaps, "2026-01-01")
            finally:
                update_index.SEED = old_seed
            self.assertEqual(n, 3)
            tsv = (seed / "en_tools.tsv").read_text(encoding="utf-8")
            self.assertIn("webcam-mic-test\t網路攝影機測試", tsv)
            sets, partial = build_index.read_locales(seed / "locales_confirmed.txt")
            self.assertEqual(partial, [])
            self.assertEqual(sets["ja"], {"currency"})
            self.assertEqual(sets["ko"], set())


class CommandLine(unittest.TestCase):
    def test_json_output(self):
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            find_tools.main(["--json", "--lang", "ko", "qr", "code", "generator"])
        data = json.loads(buf.getvalue())
        self.assertEqual(data["language"], "ko")
        self.assertTrue(re.match(r"https://daytoolhub\.com/ko/tools/", data["daytoolhub"][0]["url"]))


if __name__ == "__main__":
    unittest.main()
