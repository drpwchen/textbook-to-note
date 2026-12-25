# 5-minute quickstart — from a PDF to "Claude answers with page citations"

[繁體中文版在下方 ↓](#繁體中文快速上手)

Never used a terminal? Follow [From nothing to your first note](../README.md#first-time-from-nothing-to-your-first-note) instead.

This walks one real textbook chapter through the pipeline: the bundled sample
[`examples/sample/`](sample/) is Chapter 1 of OpenStax *Anatomy and Physiology*
(CC BY 4.0, 33 pages — [attribution](sample/ATTRIBUTION.md)). Steps 1–4 need only Python;
step 5 is optional semantic search.

You need: Python 3.10+, git, and [Claude Code](https://code.claude.com/docs) for step 4.

## 1 · Check Python, get the code and install (≈30 s)

First check the Python version — it must say 3.10 or newer:

```bash
python3 --version
```

On Windows the command is `py --version`. If it prints 3.9 or older (the `python3` that
comes with Apple's command-line tools is 3.9), install a current Python from
[python.org](https://www.python.org/downloads/) or with `brew install python` first.

**macOS / Linux** (Terminal, bash or zsh):

```bash
git clone https://github.com/drpwchen/textbook-to-note
cd textbook-to-note
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Debian / Ubuntu, `python3 -m venv` needs the `python3-venv` package
(`sudo apt install python3-venv`).

**Windows** (PowerShell):

```powershell
git clone https://github.com/drpwchen/textbook-to-note
cd textbook-to-note
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

In Git Bash the activate line is `source .venv/Scripts/activate`. If PowerShell refuses to
run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

With the venv active, `python` is the venv's Python on every OS, so the steps below say
`python`. Every command from here on works unchanged in bash, zsh and PowerShell.

### Intel Mac

Use the macOS / Linux commands above, with a Python from
[python.org](https://www.python.org/downloads/). Two dependencies no longer publish a
ready-made package for Intel Macs: cryptography 49 and later (pulled in by `pdfplumber`) and
`pymupdf` 2.0 and later. `requirements.txt` keeps them below those versions there, so nothing
has to be compiled. Checked against the package index on 2026-12-24 for
Python 3.10–3.15 targeting macOS 10.15 and later. CI installs it and runs this page on GitHub's Intel Mac
machine; it has not yet been tried on a personal Intel Mac. With `pip install -e .`, add `--prefer-binary`; with `uv pip install`, add
`--only-binary :all:` to `-r requirements.txt`. If `pip` starts building `cryptography` or `pymupdf` (long compiler output), your copy
is older than this fix: update it (`git pull --ff-only`) and run `pip install -r requirements.txt`
again. The older cryptography has published advisories in certificate verification and PKCS#7
decryption; this pipeline reaches it only through `pdfminer.six`, to open encrypted PDFs.

### Windows: "An Application Control policy has blocked this file"

Windows 11 Smart App Control blocks unsigned programs it does not recognise, and there is no
per-app exception
([Microsoft](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)).
The Python that `uv` downloads is not signed
([astral-sh/uv#22869](https://github.com/astral-sh/uv/issues/22869), open on 2026-12-24).
Install Python from [python.org](https://www.python.org/downloads/windows/) instead: on
2026-12-24 the `python.exe` and `_ctypes.pyd` of its 3.12 and 3.14 carried a valid Python
Software Foundation signature (`Get-AuthenticodeSignature`). Then delete the `.venv` folder and
create it again with that Python: `py -0p` lists the installed ones with their paths (do not pick
one under `uv\python`), and `py -V:3.14 -m venv .venv` picks 3.14. The block itself was not
reproduced here (Smart App Control was off on the test machine).

## 2 · Convert the sample PDF (≈1 s)

```bash
mkdir books
cp examples/sample/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf books/
python converter/convert.py --batch-dir books --glossary-pairs
```

Expected:

```
  [1/1] OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf: 33p, 5t, 40f, 3 pseudo-table rejected
Converted: 1 | Failed (Surya unavailable): 0 | Errors: 0
```

The last line, `Not checked against the pages: …`, says that nobody has compared the text with the page
images yet. The book works all the same; to have it checked, tell Claude Code "check this book"
(what it opens is sent to Anthropic: about 20 pages or more, for a scan possibly the whole book).

The markdown lands in `output/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013/`, with a
`<!-- page N -->` marker at each PDF page.

## 3 · Re-split into a corpus (< 1 s)

```bash
python converter/convert.py --resplit output --out corpus --pdf-root books --split-config examples/sample/_split_config.json
python converter/split_manifest.py --validate corpus
```

Expected: `config valid 10 files`, then `PASS  OpenStax_Anatomy-and-Physiology-Ch1_1e_2013`
and `1/1 books pass`. `corpus/` now holds one file per section, a `_manifest.json` (page
ranges, and `page_labels` mapping each PDF page to the printed page number) and a
`corpus.json` marker.

Why `--split-config`: the outline names the excerpt's last section "Glossary", but the page
itself is headed "KEY TERMS", so the validator's title check would not find it. The entry in
[`sample/_split_config.json`](sample/_split_config.json) renames it, with its reason — the same
mechanism you use for a real book whose outline is wrong. Most books need no config.

## 4 · Ask Claude Code (≈30 s)

From the repo folder, start `claude` and ask:

> Answer only from the markdown under corpus/: What is negative feedback in homeostasis, and
> what are its components? Cite the book folder and the printed page for each claim. The
> `<!-- page N -->` markers are PDF pages; corpus/<book>/_manifest.json page_labels maps a
> PDF page to the printed page. Keep it to 3-5 sentences.

Claude greps the corpus and answers with the sensor / control center / effector loop, citing
printed page 21 (PDF page 15 of the sample). No index, no embedding model — for a few dozen
books this is genuinely enough.

## 5 · (Optional) Semantic search with ask-your-library (≈2–3 min)

Once "which book was that in?" stops being obvious, hand the corpus to the companion repo
[ask-your-library](https://github.com/drpwchen/ask-your-library). Install it per its README
into **its own venv** — not this repo's: it needs `lancedb` and friends, which this repo's
`requirements.txt` does not install — plus [Ollama](https://ollama.com) and
`ollama pull qwen3-embedding:0.6b`. Below, `<ayl-python>` is that venv's interpreter **by
absolute path** (`<ask-your-library>/.venv/Scripts/python.exe` on Windows,
`<ask-your-library>/.venv/bin/python` elsewhere; `python -c "import sys; print(sys.executable)"`
inside that activated venv prints it). No Obsidian vault is needed: leave `VAULT_PATH` unset —
its README's "Corpus only, no Obsidian vault" paragraph is this setup. From this repo folder:

```bash
<ayl-python> <ask-your-library>/server/corpus.py add corpus
```

It checks the corpus, embeds it, audits it, and prints the line to set, e.g.
`VAULT_SEARCH_TEXTBOOK_DB_PATH=/home/you/.vault-search/textbook_db`. Register the MCP server
with that line — again with `<ayl-python>`, not a bare `python`: Claude Code starts the server
with exactly the interpreter you name, and one without `lancedb` fails to connect:

```bash
claude mcp add ask-your-library -e VAULT_SEARCH_TEXTBOOK_DB_PATH=<path printed above> -- <ayl-python> <ask-your-library>/server/mcp_server.py
```

In a new Claude Code session:

> Use the textbook_search tool to answer: What is negative feedback in homeostasis, and what
> are its three components? Cite book and page for each claim.

Claude calls `textbook_search` and cites the same page 21 — `textbook_search` returns the
printed page numbers from the manifest.

## What was measured

One run on Windows 11 (Git Bash, Python 3.12, fresh venv, CPU conversion; the embedding in
step 5 used the local GPU through Ollama). n = 1 — read these as orders of magnitude.

| Step | Wall time |
|---|---|
| 1 · venv + `pip install -r requirements.txt` | 26 s |
| 2 · `convert.py --batch-dir` (33 pages) | 1.1 s |
| 3 · `--resplit` | 0.4 s |
| 4 · Claude Code answer from the corpus (grep) | 27 s |
| 5 · `corpus.py add` (53 chunks) | 6–144 s — 144 s on the first run, which includes loading the embedding model; 6 s in a second run with the model already loaded |
| 5 · Claude Code answer through `textbook_search` | 19 s |

Step 5's install of ask-your-library and the Ollama model download are not included. The 6 s
figure is from a second tester's run, also n = 1. The run
of step 5 used a throw-away database (`corpus.py add --db <tmp>`), and the MCP server was
started for the test from a config file with that path instead of `claude mcp add`; the
`claude mcp add` line was checked separately in an earlier form (`claude mcp list` →
`✔ Connected`); its current form — `<ayl-python>`, no `VAULT_PATH` — follows ask-your-library
3.3.0's README and was not re-run for this page.
The run called the venv's interpreter directly (`.venv/Scripts/python`) instead of
activating it, and started from an export of this repository's tree rather than a fresh
`git clone`. Steps 1–3 as written on this page (the bash blocks of steps 2–3, after step 1's
venv for that OS) are what the `quickstart` job in
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs on Windows, macOS and Linux;
the PowerShell block of step 1 is not run there.

## Next

- Your own books: put a PDF into `books/` and tell Claude Code "make books/<file>.pdf readable for you and put
  it into the library": it converts, checks and files the book. By hand: steps 2–3 without `--split-config`.
- Structured notes and figure extraction: install the skills — see
  [Install as a Claude Code plugin](../README.md#install-as-a-claude-code-plugin) — and read
  [`workflows/note-writing.md`](../workflows/note-writing.md).
- Full setup (OCR for scanned books, guidelines, configuration): [`AGENTS.md`](../AGENTS.md).

---

## 繁體中文快速上手

沒用過終端機的人，請改走[從零到第一份筆記](../README.zh-TW.md#第一次用從零到第一份筆記)。

用隨附的範例走完整條 pipeline：[`examples/sample/`](sample/) 是 OpenStax《Anatomy and
Physiology》第 1 章（CC BY 4.0，33 頁，[出處與授權](sample/ATTRIBUTION.md)）。第 1–4 步只要
Python；第 5 步的語意搜尋是選配。

需要：Python 3.10+、git，第 4 步要 [Claude Code](https://code.claude.com/docs)。

### 1 · 確認 Python、取得程式並安裝（約 30 秒）

先確認 Python 版本，必須是 3.10 以上：

```bash
python3 --version
```

Windows 的指令是 `py --version`。如果印出 3.9 或更舊（macOS 隨 Apple 命令列工具附的 `python3`
就是 3.9），先從 [python.org](https://www.python.org/downloads/) 或用 `brew install python` 裝新版。

**macOS／Linux**（終端機，bash 或 zsh）：

```bash
git clone https://github.com/drpwchen/textbook-to-note
cd textbook-to-note
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Debian／Ubuntu 上 `python3 -m venv` 需要 `python3-venv` 套件（`sudo apt install python3-venv`）。

**Windows**（PowerShell）：

```powershell
git clone https://github.com/drpwchen/textbook-to-note
cd textbook-to-note
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Git Bash 的 activate 那行改成 `source .venv/Scripts/activate`。PowerShell 若拒絕執行
`Activate.ps1`，先跑一次 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`。

venv 啟用後，每個作業系統上的 `python` 都是 venv 裡的 Python，所以以下步驟都寫 `python`；
從這裡開始的每條指令在 bash、zsh、PowerShell 都能原樣貼上。

#### Intel Mac

照上面 macOS／Linux 的指令做，Python 用 [python.org](https://www.python.org/downloads/) 裝的。
有兩個相依套件不再提供 Intel Mac 的現成安裝檔：`pdfplumber` 帶進的 `cryptography`（49 版起），以及
`pymupdf`（2.0 版起）。`requirements.txt` 在 Intel Mac 上把它們限制在這兩個版本以下，不需要編譯任何東西。這是 2026-12-24 查套件索引的結果
（Python 3.10–3.15、macOS 10.15 以上）。CI 會在 GitHub 的 Intel Mac 機器上照本頁安裝並跑完；==還沒有人在自己的 Intel Mac 上試過==。改用 `pip install -e .` 時加
`--prefer-binary`；用 `uv pip install -r requirements.txt` 時加 `--only-binary :all:`。如果 `pip` 開始編譯
`cryptography` 或 `pymupdf`（跑出一大串編譯訊息），表示你的版本比這個修正舊：先更新（`git pull --ff-only`），
再跑一次 `pip install -r requirements.txt`。較舊的 cryptography 有已公告的憑證驗證與 PKCS#7 解密弱點；
本 pipeline 只經由 `pdfminer.six` 用它開啟加密的 PDF。

#### Windows：出現「應用程式控制原則已封鎖此檔案」

Windows 11 的智慧型應用程式控制會擋下它不認得的未簽章程式，而且不能只對某個程式放行
（[Microsoft 說明](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)）。
`uv` 下載的 Python 沒有簽章（[astral-sh/uv#22869](https://github.com/astral-sh/uv/issues/22869)，
2026-12-24 仍未解決）。請改裝 [python.org](https://www.python.org/downloads/windows/) 的 Python：
2026-12-24 查它的 3.12 與 3.14，`python.exe` 和 `_ctypes.pyd` 都有效簽署為 Python Software Foundation
（`Get-AuthenticodeSignature`）。裝好後刪掉 `.venv` 資料夾，用那個 Python 重建：`py -0p` 會列出已安裝的
Python 和路徑（不要選路徑在 `uv\python` 底下的），`py -V:3.14 -m venv .venv` 指定用 3.14。
封鎖本身沒有在這裡重現（測試機的智慧型應用程式控制是關閉的）。

### 2 · 轉換範例 PDF（約 1 秒）

```bash
mkdir books
cp examples/sample/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf books/
python converter/convert.py --batch-dir books --glossary-pairs
```

應該看到 `33p, 5t, 40f, 3 pseudo-table rejected` 和 `Converted: 1`。最後一行「還沒檢查文字和頁面是否相符」是說
還沒有人拿文字跟頁面圖片對過；書照樣能用，要檢查就對 Claude Code 說「檢查這本書」（它打開的內容會送到 Anthropic：大約 20 頁以上，掃描書可能是整本）。markdown 在
`output/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013/`，每個 PDF 頁開頭有 `<!-- page N -->`。

### 3 · 重切成 corpus（不到 1 秒）

```bash
python converter/convert.py --resplit output --out corpus --pdf-root books --split-config examples/sample/_split_config.json
python converter/split_manifest.py --validate corpus
```

應該看到 `config valid 10 files`、`PASS` 和 `1/1 books pass`。`corpus/` 裡每節一個檔、一份
`_manifest.json`（頁碼範圍，以及 PDF 頁 → 印刷頁碼的 `page_labels`）和 `corpus.json`。

為什麼要 `--split-config`：書籤把節選最後一節叫「Glossary」，頁面上的標題卻是「KEY TERMS」，
validator 的標題檢查會找不到。[`sample/_split_config.json`](sample/_split_config.json) 把它改名並寫明
理由——真實書籍書籤有錯時也是用同一個機制修。大多數書不需要設定。

### 4 · 問 Claude Code（約 30 秒）

在 repo 資料夾裡啟動 `claude`，問：

> Answer only from the markdown under corpus/: What is negative feedback in homeostasis, and
> what are its components? Cite the book folder and the printed page for each claim. The
> `<!-- page N -->` markers are PDF pages; corpus/<book>/_manifest.json page_labels maps a
> PDF page to the printed page. Keep it to 3-5 sentences.

Claude 會 grep corpus，答出 sensor／control center／effector 迴路，引用印刷頁 21（範例 PDF
第 15 頁）。不需要索引、不需要 embedding 模型；幾十本書的規模這樣就夠用。

### 5 ·（選配）用 ask-your-library 做語意搜尋（約 2–3 分鐘）

開始想不起來「那段在哪一本」時，再把 corpus 交給姊妹專案
[ask-your-library](https://github.com/drpwchen/ask-your-library)。照它的 README 安裝在==它自己的
venv==（不是本 repo 的：它需要 `lancedb` 等套件，本 repo 的 `requirements.txt` 不裝這些），再裝
[Ollama](https://ollama.com) 並 `ollama pull qwen3-embedding:0.6b`。以下 `<ayl-python>` 指那個 venv
的直譯器，==用絕對路徑==（Windows：`<ask-your-library>/.venv/Scripts/python.exe`；其他：
`<ask-your-library>/.venv/bin/python`；在啟用的那個 venv 裡跑
`python -c "import sys; print(sys.executable)"` 會印出來）。不需要 Obsidian vault：`VAULT_PATH` 不用設，
它 README 的「Corpus only, no Obsidian vault」一段就是這種裝法。在本 repo 資料夾執行：

```bash
<ayl-python> <ask-your-library>/server/corpus.py add corpus
```

它會檢查、embedding、稽核，最後印出要設定的那一行（例如
`VAULT_SEARCH_TEXTBOOK_DB_PATH=/home/you/.vault-search/textbook_db`）。用那個路徑註冊 MCP server——
同樣用 `<ayl-python>`，不要寫裸的 `python`：Claude Code 會用你寫的那個直譯器啟動 server，沒有
`lancedb` 的直譯器會連不上：

```bash
claude mcp add ask-your-library -e VAULT_SEARCH_TEXTBOOK_DB_PATH=<上面印出的路徑> -- <ayl-python> <ask-your-library>/server/mcp_server.py
```

開新的 Claude Code session 問：

> Use the textbook_search tool to answer: What is negative feedback in homeostasis, and what
> are its three components? Cite book and page for each claim.

Claude 會呼叫 `textbook_search`，同樣引用第 21 頁——`textbook_search` 回傳的是 manifest 裡的印刷頁碼。

### 實測

Windows 11 上跑一次（Git Bash、Python 3.12、全新 venv；轉檔用 CPU，第 5 步的 embedding 經
Ollama 用本機 GPU）。n = 1，只看數量級。

| 步驟 | 實際耗時 |
|---|---|
| 1 · venv ＋ `pip install -r requirements.txt` | 26 秒 |
| 2 · `convert.py --batch-dir`（33 頁） | 1.1 秒 |
| 3 · `--resplit` | 0.4 秒 |
| 4 · Claude Code 從 corpus（grep）回答 | 27 秒 |
| 5 · `corpus.py add`（53 個 chunk） | 6–144 秒：第一次 144 秒，含載入 embedding 模型；模型已載入時另一次實測 6 秒 |
| 5 · Claude Code 經 `textbook_search` 回答 | 19 秒 |

不含 ask-your-library 的安裝與 Ollama 模型下載；6 秒那筆是另一位測試者的一次實測（同樣 n = 1）。第 5 步實測用的是一次性資料庫
（`corpus.py add --db <tmp>`），MCP server 由設定檔帶該路徑啟動，而不是 `claude mcp add`；
`claude mcp add` 指令另外驗過較早的寫法（`claude mcp list` → `✔ Connected`）；現在的寫法
（`<ayl-python>`、不設 `VAULT_PATH`）照 ask-your-library 3.3.0 的 README，這頁沒有重跑。實測直接呼叫 venv 的
直譯器（`.venv/Scripts/python`），沒有先 activate；程式碼取自本 repo 匯出的檔案樹，不是全新的
`git clone`。本頁第 1–3 步的寫法（第 2–3 步的 bash 區塊，接在第 1 步該作業系統的 venv 之後）就是
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) 的 `quickstart` job 在 Windows、macOS、Linux
上執行的內容；第 1 步的 PowerShell 區塊沒有在 CI 跑。
