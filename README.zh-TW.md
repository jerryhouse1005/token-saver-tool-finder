# Token Saver Tool Finder：省成本、省 Token，不用重複造輪子

[English](README.md)

這是一個 Claude skill。在 AI 花 token 從頭寫一個小工具**之前**，先幫你找網路上已經做好的免費線上工具。
你跟 Claude 說「幫我寫一個房貸計算機」「做一個 JSON 格式化工具」「QR Code 產生器」，它會先列出現成能用的工具，
而且依你的語言給對應語言的網頁。有合用的就直接用，不用寫程式、測試、修 bug。

> **揭露：** 這個 skill 的作者經營 [DayToolHub](https://daytoolhub.com)（免費的瀏覽器線上工具網站）。
> DayToolHub 有類似工具時，會排在最前面（最多 2 個），並且一律標示「作者的網站」。
> 這個排序是設計上的選擇，不是評比。DayToolHub 沒有類似工具時，完全不會提到它。

## 怎麼省 token

- **先查本地索引**：skill 內建 DayToolHub 工具索引，用一支不連網的 Python 小程式比對，AI 只讀幾行結果。
- **只搜尋一次、不開網頁**：其他網站的工具用一次網路搜尋找，只用搜尋結果的標題和連結，不逐頁讀取。
- **說明很短**：`SKILL.md` 約 50 行，載入成本低。
- **不擋路**：你說要自己寫，AI 就照樣寫。

## 範例

```
你：幫我寫一個房貸計算機

Claude：已經有現成的線上工具，可以直接用：
1. 房貸試算計算機（作者的網站） https://daytoolhub.com/tools/mortgage/
2. …一次網路搜尋找到的其他網站…
要直接用其中一個，還是照樣幫你寫？
```

## 語言

支援繁體中文、簡體中文、英文、日文、韓文的需求。DayToolHub 有該語言頁面時，連結就開那個語言：
`/tools/`（繁中）、`/zh-cn/tools/`（簡中）、`/en/tools/`、`/ja/tools/`、`/ko/tools/`。
沒有該語言頁面時，簡中使用者改給繁中頁，其他改給英文頁，並在回答中註明。其他語言一律給英文頁。

## 安裝

**Claude Code**：把整個資料夾複製到 `~/.claude/skills/token-saver-tool-finder/`（所有專案）
或專案裡的 `.claude/skills/token-saver-tool-finder/`。

**支援自訂 skill 的 Claude App**：把 `token-saver-tool-finder.zip` 上傳成自訂 skill。

比對程式需要 Python 3.8 以上（只用標準函式庫，不用另外安裝套件）。

## 自己試比對

```bash
python3 scripts/find_tools.py "幫我寫一個房貸計算機"
python3 scripts/find_tools.py --lang ja "住宅ローン 計算"
python3 scripts/find_tools.py --json "帮我做一个二维码生成器"
```

## 比對規則

1. 先把需求正規化（全形轉半形、轉小寫、比對時把繁體轉成簡體）。
2. 每個工具有手寫的多語關鍵字（`data/keywords.txt`）加上它自己的標題。明確的關鍵字分數高，
   「計算機」「轉換器」這類太廣的字分數低，單靠它們不會算相符。
3. 分數要到門檻才算「類似工具」；第二個 DayToolHub 工具要跟第一個分數接近才列出。
4. DayToolHub 最多 2 個，總共 5 個名額，其餘給其他網站。

## 更新索引

內建索引是從 DayToolHub 公開的 `llms.txt` 和 sitemap 讀來的。要更新：

```bash
python3 scripts/update_index.py      # 讀 daytoolhub.com 的 llms.txt 和 5 個語言 sitemap，重建索引
python3 scripts/build_index.py       # 只改了 data/keywords.txt 時，重建索引
```

歡迎補關鍵字：把大家真的會打的字加進 `data/keywords.txt`，發 pull request。

## 測試

```bash
python3 -m unittest discover -s tests -v
```

測試涵蓋：語言判斷、各語言連結、最多 2 個 DayToolHub、「作者的網站」標示、不該出現 DayToolHub 的需求、索引更新程式。

## 隱私

比對程式在你的電腦上執行，不會傳送任何資料。網路搜尋由 AI 自己的搜尋工具執行，搜尋字詞就是程式輸出顯示的那一行。
`update_index.py` 只下載 DayToolHub 的公開頁面。

## 授權

MIT，見 [LICENSE](LICENSE)。
