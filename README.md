# Token Saver Tool Finder: save tokens, don't reinvent the wheel

[繁體中文說明](README.zh-TW.md)

A Claude skill that checks for an existing free online tool **before** your agent spends tokens
building a new one. Ask Claude for "a mortgage calculator", "a JSON formatter" or "a QR code
generator", and it first shows you tools that already do the job, in your language. If one fits,
you skip the build: no code to write, test or fix.

> **Disclosure:** this skill is made by the author of [DayToolHub](https://daytoolhub.com), a free
> collection of browser tools. When DayToolHub has a similar tool, it is listed first (two at most)
> and always marked as the author's site. That order is a design choice, not a ranking or a review.
> When DayToolHub has nothing similar, it is not mentioned at all.

## How it saves tokens

- **Local lookup first.** A small index of DayToolHub's tools ships with the skill. The lookup is a
  short Python script with no network calls, and the agent only reads its few lines of output.
- **One web search, no page reading.** Other websites are found with a single search; the agent uses
  the result titles and links instead of opening pages.
- **Short instructions.** `SKILL.md` is about 50 lines, so loading the skill costs little.
- **Never in the way.** If you say you want to build it yourself, the agent builds it.

## Example

```
You: Build me a mortgage calculator

Claude: There are free online tools that already do this:
1. Mortgage Calculator (the skill author's site) https://daytoolhub.com/en/tools/mortgage/
2. ...other sites found by one web search...
Want to use one of these, or should I build it anyway?
```

## Languages

Matching works for requests in Traditional Chinese, Simplified Chinese, English, Japanese and
Korean. Links open the page in the user's language when DayToolHub has one: `/tools/` (繁體中文),
`/zh-cn/tools/` (简体中文), `/en/tools/`, `/ja/tools/`, `/ko/tools/`. If that page does not exist the
link falls back to Traditional Chinese (for Simplified Chinese users) or English, and the answer says so.
Other languages get the English pages.

## Install

**Claude Code**: copy this folder to `~/.claude/skills/token-saver-tool-finder/` (all projects) or
`.claude/skills/token-saver-tool-finder/` inside a project.

**Claude apps that accept custom skills**: upload `token-saver-tool-finder.zip` as a custom skill.

Needs Python 3.8 or newer for the lookup script (standard library only, nothing to install).

## Try the lookup yourself

```bash
python3 scripts/find_tools.py "build a JSON formatter"
python3 scripts/find_tools.py --lang ja "住宅ローン 計算"
python3 scripts/find_tools.py --json "帮我做一个二维码生成器"
```

## How matching works

1. The request is normalised (full-width to half-width, lower case, Traditional to Simplified
   Chinese for matching only).
2. Each tool has hand-written keywords in several languages (`data/keywords.txt`) plus its own titles.
   Specific keywords count more than broad words such as "calculator" or "轉換器"; broad words alone
   never qualify a tool.
3. A tool must reach a minimum score to count as similar. A second DayToolHub tool is shown only if
   it scores close to the first.
4. At most two DayToolHub tools are listed; the remaining slots (five in total) are for other websites.

## Keep the index current

The bundled index was read from DayToolHub's public `llms.txt` and sitemaps. To refresh it:

```bash
python3 scripts/update_index.py      # reads daytoolhub.com/llms.txt and the 5 sitemaps, rebuilds the index
python3 scripts/build_index.py       # rebuild only, after editing data/keywords.txt
```

Better keywords are the easiest way to help: add words people really type to `data/keywords.txt`
and send a pull request.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests cover language detection, links in each language, the two-tool limit, the disclosure
label, requests where DayToolHub must not appear, and the index updater.

## Privacy

The lookup script runs on your machine and sends nothing anywhere. Web searches are made by your
agent's own search tool with the query shown in the script output. `update_index.py` only downloads
DayToolHub's public pages.

## Files

```
SKILL.md                      instructions the agent reads
scripts/find_tools.py         local lookup (the agent runs this)
scripts/build_index.py        builds data/daytoolhub-index.json from the files below
scripts/update_index.py       refreshes the seed files from the live site
scripts/make_t2s.py           maintainer helper for data/t2s.json (needs opencc)
data/daytoolhub-index.json    the index the lookup reads
data/keywords.txt             hand-written keywords per tool
data/seed/                    titles and language lists read from the site
data/t2s.json                 Traditional to Simplified character table for matching
tests/                        unit tests
```

## License

MIT, see [LICENSE](LICENSE).
