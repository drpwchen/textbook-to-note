# textbook-to-note

把你自己的 PDF 教科書變成 AI 可搜尋的知識庫，以及結構化、逐條引用的筆記，連圖片一起處理。轉檔由你電腦上的程式做；需要眼睛和判斷的事交給 AI：逐頁比對圖片和文字（600 頁約 1 美元），以及綜合出一份你真的學得進去的筆記。

[English README → README.md](README.md)

**先看你是哪一種人：**

| 你有什麼 | 走這條 |
|---|---|
| Windows 或 Mac 電腦，加上付費的 Claude（Pro 以上） | **[從零到第一份筆記](#第一次用從零到第一份筆記)**。沒寫過程式也可以，照著貼，約 30 分鐘。 |
| 只有手機或平板、Claude 是免費帳號，或電腦不能裝東西 | 這個工具的安裝步驟走不完。改走表格下面的**免安裝路線**，只要瀏覽器和 Google 帳號。 |
| 有 ChatGPT、Gemini 等其他訂閱，沒有付費的 Claude | 步驟是照 Claude Code 寫的，沒有用別家的 AI 試過，不能保證走得完。先走**免安裝路線**。 |
| 熟悉終端機 | [5 分鐘快速上手](examples/quickstart.md#繁體中文快速上手)，或[以 Claude Code plugin 安裝](#以-claude-code-plugin-安裝)。 |

**免安裝路線（Gemini Notebook，就是以前的 NotebookLM）**

1. 用瀏覽器打開 [notebook.google.com](https://notebook.google.com/)，登入個人的 Google 帳號（學校或醫院的帳號可能被管理員關掉），按「新增筆記本」。
2. 按「上傳檔案」，選一本 PDF。第一次可以先用[這份範例章節](https://github.com/drpwchen/textbook-to-note/raw/main/examples/sample/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf)（按了就會下載，在「下載」資料夾；手機在「檔案」App 裡找）。
3. 等來源清單出現這本書（電腦上在左邊），把下面整段貼進對話框，按 Enter 或送出鈕：

   ```text
   用 OpenStax 那一章，整理一份「體內恆定（homeostasis）」的繁體中文筆記：先一句話重點，再分負回饋、正回饋兩段，每一條都附出處。最後出三題考我，先不要給答案。
   ```

4. 點筆記裡的出處數字，會跳到原文，拿來核對。換成自己的書時，把書名、主題和要分的段落改掉。

它和這個工具不一樣的地方：**沒有印刷頁碼**，也不會檢查 PDF 的文字和書上印的是否相符。整本書會上傳到 Google，不要放有病人資料的檔案。一個檔案最多 200 MB 或 50 萬字。這條路線在電腦的瀏覽器、用付費的 Google 帳號實際做過，約 1 分鐘出筆記；手機和免費帳號沒有試過，畫面和速度可能不同。

> 🧋 省了你時間的話，[請我喝杯飲料](https://drpwchen.com/support/)。

## 第一次用：從零到第一份筆記

沒寫過程式也可以照著做。裝好之後，對 Claude 說一句「把這本書轉成你能讀的，收進書庫」，它就會把書轉好、檢查好。你會先用隨附的範例章節（OpenStax《Anatomy and Physiology》第 1 章，開放授權）練習一次，做出一份有頁碼、有附圖的筆記，之後換成自己的書。整段約 30 分鐘，多半在等下載。

### 開始前先知道

| | |
|---|---|
| **電腦** | Windows 10／11 或 Mac（Apple 晶片、Intel 都可以）。手機、平板不能用。不需要顯示卡。硬碟留 1 GB。 |
| **會下載什麼** | Python、Claude Code、這個工具（約 4 MB）、它的套件（約 120 MB，裝好約 310 MB）。 |
| **費用** | 工具免費。收書時的檢查和寫筆記用 Claude Code，要有付費的 Claude 訂閱（Pro 以上），免費帳號不能用；ChatGPT 等其他訂閱沒有試過。以 600 頁的書、2026 年 12 月的 API 牌價算：每一頁都比對約 1 美元，重抄三成的頁約 5 美元，整本掃描書重抄約 18 美元；字多的頁會再貴一點。用訂閱不會另外收費，會占掉一部分每週額度；Pro **估計**比對占 1–4%，整本重抄占 11–20%。Claude 開始前會報這本書的數字，問你一次。 |
| **什麼會離開你的電腦** | 轉檔在自己電腦上做，接著 Claude 會問你。如果是投影片、講義、自己掃描的檔案或來自醫院的檔案，問你之前會先在你的電腦上查有沒有病人資料；出版的書不需要查。**你同意的話，每一頁的圖片和文字都會送到 Anthropic**，比對時送一次，要重做的頁再送一次；你可以指定哪幾頁不送。你不同意，就不會為了檢查送出任何一頁，書會標成「沒檢查過」。不管選哪個，寫筆記和提問時 Claude 讀到的內容也會送出。完全不能離開電腦的書，就不要交給 Claude，改成[自己跑指令](#備援不靠-claude自己跑指令)，指令不會送出書的任何內容。另外，工具一天最多問 GitHub 一次有沒有新版，不附帶你的任何資料。 |
| **不要放進來的** | 病歷、檢查報告、任何可以認出病人的資料。病人資料檢查（給投影片、講義、自己掃描的檔案用）一定會漏（手寫、臉、沒有標題的名字），不能因為它沒找到就把這種檔案送出去。 |
| **書要什麼樣子** | 可以用滑鼠選取文字的 PDF 最好。舊掃描檔裡的文字常常是壞的，逐頁比對會看出來，那些頁會重做。整本都是圖片時，它會給你幾條路選。有密碼的 PDF 不能用。 |

### 1. 安裝 Python

到 [python.org/downloads](https://www.python.org/downloads/) 按下載按鈕，打開下載的檔案，一路按「下一步」或「Install」。

### 2. 下載這個工具

1. 按[這個連結下載 ZIP](https://github.com/drpwchen/textbook-to-note/archive/refs/heads/main.zip)，在「下載」資料夾裡解壓縮。Windows：對 ZIP 按右鍵 →「解壓縮全部」；Mac：點兩下。不要放在 OneDrive 或 iCloud 會同步的資料夾。
2. 打開解壓後的資料夾，一直點進去，直到看見 `README.md` 和 `requirements.txt`（Windows 可能只顯示 `README` 和 `requirements`）。這一層就是下面說的「工具資料夾」。
3. 在工具資料夾裡打開終端機（輸入指令的視窗）：
   - **Windows 11**：在資料夾空白處按右鍵 →「在終端機中開啟」。**Windows 10**：點檔案總管上方的網址列，輸入 `powershell` 按 Enter。
   - **Mac**：打開「終端機」App，輸入 `cd` 和一個空格，把工具資料夾拖進視窗，按 Enter。

以後每次要用，都是先在工具資料夾裡打開終端機。

### 3. 安裝套件（只做一次，約 1–5 分鐘，看網速）

一次貼一行（Windows 按 `Ctrl+V`，Mac 按 `Cmd+V`），按 Enter，等它跑完再貼下一行。最下面又出現和一開始一樣、可以打字的那一行（Windows 結尾是 `>`，Mac 是 `%`），就是跑完了。畫面跑出很多英文是正常的。

**Windows**

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**Mac**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

最後看到 `Successfully installed` 就成功了。後面若有黃色的 `[notice] A new release of pip`，不用理它。

### 4. 安裝 Claude Code，說一句話把書收進書庫（約 5–10 分鐘）

先安裝 Claude Code（只做一次）。貼上一行，安裝時畫面不會動，等到出現 `Installation complete!`，然後**關掉終端機，回到工具資料夾重新打開**：

- **Windows**：`irm https://claude.ai/install.ps1 | iex`
- **Mac**：`curl -fsSL https://claude.ai/install.sh | bash`

輸入 `claude` 按 Enter，第一次會打開瀏覽器請你登入，用有付費的那個 Claude 帳號。登入後回到終端機，它會問你信不信任這個資料夾，選「Yes」。然後貼這一句，按 Enter，先用隨附的範例章節練習：

```text
把 examples/sample 裡的 PDF 轉成你能讀的，收進書庫
```

Claude 要執行指令或寫檔案時會先問你，看過之後選「Yes」。它會自己做完這些事：

1. 先看是哪一種檔案。像這本出版的書就直接往下做；投影片、講義、自己掃描的檔案、來自醫院的檔案，會先在你的電腦上找病人資料，列出可疑的頁碼。這時還沒有送出任何東西。
2. 把 PDF 轉成文字。
3. **問你一次**：趕不趕時間、能不能送出頁面、要花多少。不趕的話，也會告訴你自己的電腦能做到哪裡、要多久。
4. 每一頁都拿圖片和文字比對。文字可能看起來正常，其實和書上印的不一樣，看圖才知道。
5. 只重做有錯的頁，做完再比對一次。真的救不回來的頁會留白並註明，不讓亂碼混進書庫。
6. 收進書庫（工具資料夾裡的 `corpus`），然後告訴你：這本幾頁、重做了哪幾頁、哪幾頁有疑慮、哪些內容送到了 Anthropic、可以怎麼問這本書。

比對抓得到大部分的錯，不是全部：測試時 42 頁有錯的抓到 38 頁。劑量和閾值請對照 PDF。

### 5. 請 Claude 寫第一份筆記（約 5–10 分鐘）

在同一個視窗把下面整段貼進去，按 Enter（中途它仍可能問你能不能執行指令，照樣選「Yes」）：

```text
工具已經裝好，不用重裝。請照 workflows/note-writing.md 寫一份「體內恆定（Homeostasis）」的繁體中文筆記，中間不用停下來問我。
- 只用 corpus/ 裡的教科書內容。每一條都附書名、章節和印刷頁碼（用 _manifest.json 的 page_labels 換算）；書上沒有的不要寫。
- 放進 Figure 1.10 和 Figure 1.11：用 figures/figure_remap.py extract 抽圖，原始 PDF 在 examples/sample/，Python 用 .venv 裡的那一個。放進筆記前先打開圖，確認和圖說相符。
- 存成 notes/homeostasis.md，圖片放 notes/images/，另外存一份可以用瀏覽器打開的 notes/homeostasis.html。
- 寫完後逐條對回原文，告訴我檔案在哪裡、哪幾條需要我自己對 PDF。
```

完成後，到工具資料夾的 `notes` 裡，點兩下 `homeostasis.html` 就能看（有兩個都叫 `homeostasis` 時，選瀏覽器圖示的那個）。

AI 還是可能寫錯。劑量、閾值、禁忌症一定要翻回 PDF 對照，頁碼就是為了這件事附上的。

### 6. 換成自己的書

1. 在工具資料夾裡新增一個 `books` 資料夾，把 PDF 放進去。
2. 在工具資料夾打開終端機，輸入 `claude`，說這一句，把【】換成你的檔名：

   ```text
   把 books/【檔名】.pdf 這本書轉成你能讀的，收進書庫
   ```

   整本都是掃描圖片、電腦又沒裝辨識工具時，它會讓你選：換成可以選取文字的電子版、在自己電腦上辨識（會先檢查電腦跑不跑得動、說要多久），或走線上（會先說花費）。
3. 書收好以後可以直接問它問題，或貼這段寫筆記，把【】換成你要的內容：

   ```text
   工具已經裝好，不用重裝。請照 workflows/note-writing.md 寫一份「【主題】」的繁體中文筆記，中間不用停下來問我。
   - 只用 corpus/【書的資料夾名稱】/ 裡的內容。每一條都附書名、章節和頁碼；書上沒有的不要寫。
   - 頁碼用 _manifest.json 的 page_labels 換算成書上印的頁碼。page_labels 是空的，就用 .venv 裡的 pymupdf 打開 PDF，看那一頁印的頁碼；看不到就寫「PDF 第幾頁」，不要用猜的。
   - 從書裡挑 1 到 3 張最有助於理解的圖：用 figures/figure_remap.py extract 抽圖，原始 PDF 在 books/，Python 用 .venv 裡的那一個。放進筆記前先打開圖，確認和圖說相符。
   - 存成 notes/【檔名】.md，圖片放 notes/images/，另外存一份可以用瀏覽器打開的 notes/【檔名】.html。
   - 寫完後逐條對回原文，告訴我檔案在哪裡、哪幾條需要我自己對 PDF。
   ```

### 備援：不靠 Claude，自己跑指令

結果和上面第 4 步的轉檔相同，只是沒有人看過頁面，所以最後會多一行提醒「還沒檢查文字和頁面是否相符」。書照樣能用；之後想檢查，對 Claude 說「檢查這本書」就好。

這些指令不會把書的內容送給任何人。之後只要請 Claude 檢查這本書、用它寫筆記或回答問題，Claude 讀到的內容就會送到 Anthropic。

#### 範例章節（約 10 秒）

**Windows**

```powershell
.venv\Scripts\python converter/convert.py --batch-dir examples/sample --glossary-pairs
.venv\Scripts\python converter/convert.py --resplit output --out corpus --pdf-root examples/sample --split-config examples/sample/_split_config.json
```

**Mac**

```bash
.venv/bin/python converter/convert.py --batch-dir examples/sample --glossary-pairs
.venv/bin/python converter/convert.py --resplit output --out corpus --pdf-root examples/sample --split-config examples/sample/_split_config.json
```

第一條指令的結果裡要有 `Converted: 1`，第二條要有 `{'valid': 1}`。其他像 `Failed`、`Errors`、`BLOCKED` 的字，後面是 0 就代表沒有問題。工具資料夾裡會多出 `corpus` 資料夾，每一節是一個文字檔。

#### 自己的書

PDF 放在 `books` 裡，跑這兩行。書超過 200 頁時，工具會先告訴你大約要等多久。之前轉過的書會顯示 `skipped`，代表不用重做，不是錯誤。

**Windows**

```powershell
.venv\Scripts\python converter/convert.py --batch-dir books --glossary-pairs
.venv\Scripts\python converter/convert.py --resplit output --out corpus --pdf-root books
```

**Mac**

```bash
.venv/bin/python converter/convert.py --batch-dir books --glossary-pairs
.venv/bin/python converter/convert.py --resplit output --out corpus --pdf-root books
```

### 卡住的時候

| 看到什麼 | 怎麼做 |
|---|---|
| `py` 或 `python3` 找不到 | Python 沒裝好，或裝完沒有重開終端機。關掉重開再試；還是不行就重做第 1 步。 |
| Mac 跳出「需要命令列開發者工具」 | 按「取消」，先完成第 1 步，再重開終端機。 |
| `needs Python 3.10 or newer` | 電腦裡的 Python 太舊。做第 1 步裝新版，刪掉 `.venv` 資料夾，重做第 3 步。 |
| `CouldNotAutoLoadModule`、`No such file or directory`、找不到 `requirements.txt` | 終端機不在工具資料夾裡。回第 2 步的第 3 點。 |
| 結果有 `invalid` | 這本書的章節沒有切準，但內容都在，可以繼續寫筆記，章節名稱自己對一下。 |
| Claude 說引用 `UNVERIFIABLE` | 自動檢查章節的小工具認不出這本書的檔名，不代表寫錯。照頁碼對 PDF 就好。 |
| `應用程式控制原則已封鎖此檔案` | 看[這一段說明](examples/quickstart.md#windows出現應用程式控制原則已封鎖此檔案)。 |
| `claude` 找不到：Windows 寫「無法辨識 'claude' 詞彙」，Mac 寫 `command not found: claude` | 把終端機視窗全部關掉，回工具資料夾重開。還是不行，照表格下面的「`claude` 找不到」做。 |
| 其他看不懂的訊息 | 在工具資料夾輸入 `claude`，把整段訊息貼給它，加一句「請幫我解決，用中文說明」。 |

**`claude` 找不到**：多半是裝好了，但電腦不知道去哪裡找它。安裝程式有時只提醒、不會自己設定，要補這一次。

Windows，在終端機一次貼一行：

1. 先看它在不在：

   ```powershell
   Test-Path "$env:USERPROFILE\.local\bin\claude.exe"
   ```

   出現 `False` 是沒裝成功，重做第 4 步的安裝。出現 `True` 就往下做。
2. 把它的位置加進電腦的尋找清單。兩行依序貼；第二行可能要等半分鐘。成功時不會顯示任何字，又出現可以打字的那一行就是好了：

   ```powershell
   $currentPath = [Environment]::GetEnvironmentVariable('PATH', 'User')
   [Environment]::SetEnvironmentVariable('PATH', ("$currentPath;$env:USERPROFILE\.local\bin" -replace ';+', ';').TrimStart(';'), 'User')
   ```

3. 把終端機視窗全部關掉，回工具資料夾重新打開，輸入 `claude`。

Mac，在「終端機」一次貼一行，然後輸入 `claude`（照官方文件寫的，沒有在 Mac 上實際試過）：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

還是不行，看官方的[安裝排解](https://code.claude.com/docs/en/troubleshoot-install)（英文）。

## 為什麼做這個

我從醫學生時代就很愛做筆記，這些年累積了幾千份，但已經很難再把每一份都按自己的架構做到相同品質。在資訊越來越多的時代，能信任的高品質來源反而變得珍貴，而教科書就是其中最好的——可是光專科指定參考書就四十多本，同個概念散在好幾本書的不同章節，要全部念過幾乎不可能。LLM 擅長處理長上下文，可是一次丟他幾百本書也不切實際；真正的解法是搭配好的內容搜尋與資料庫，再把我做筆記的流程調教給 AI，讓它有根據、有架構地產出筆記，我只要專心把整理好的高密度資料吸收進腦袋就好。

![左邊是筆記模板，右邊是這套 pipeline 依模板產出的實際筆記](docs/assets/template-vs-note.png)

*左：[`templates/`](templates/) 裡的其中一份模板。右：我 vault 裡照著它寫出來的真實筆記——每條主張都追得到出處，每個段落都在我預期的位置。*

## 你要走哪一條線？

不是每個人都需要整套 pipeline，而且這些零件是往同一個方向疊上去的——下面每一條線都等於「上一條線 + 再多一件事」。挑能解決你問題的最小那條就好，之後要往上加不用重做。

| 路線 | 你會得到什麼 | 要裝什麼 |
|---|---|---|
| **A · 只要轉檔** | 你的 PDF/EPUB 變成乾淨、可 grep 的 markdown，含頁碼標記、表格、圖表引用標記。用 `grep` 搜。 | `pip install -r requirements.txt`，然後跑 `converter/convert.py`。就這樣——不用 GPU、不用 ollama、不用索引。 |
| **B · A ＋ 筆記工作流** | 讓 AI 從這個語料庫寫出結構化、逐條引用的筆記，圖片經 QC gate 抽出。 | A，再加 [`skills/`](skills/) 兩個 skill 與 [`workflows/note-writing.md`](workflows/note-writing.md)。 |
| **C · B ＋ 語意搜尋** | 跨書用「意思」而不是關鍵字檢索——當你開始想不起來「那段在哪一本」時才值得做。 | B，再加姊妹專案 [ask-your-library](https://github.com/drpwchen/ask-your-library) 與本機 embedding 模型。之後三個指令：`convert.py` → `convert.py --resplit <output> --out <corpus>` → `corpus.py add <corpus>`（在 ask-your-library 裡跑）。 |

**這個 repo 不含索引器，也不呼叫任何索引器**：它只產出一個語料資料夾；要讓這個資料夾可搜尋，是 ask-your-library 的選配步驟，一個指令 `server/corpus.py add <corpus>`。把轉好的輸出變成這種語料的是 `--resplit`（每本書一個 `_manifest.json`，根目錄一個 `corpus.json`，格式見 [`t2n-corpus/1`](https://github.com/drpwchen/ask-your-library/blob/main/docs/corpus-format.md)）。路線 A、B 完全不需要 RAG——不用索引、不用 embedding 模型、不用 ask-your-library。路線 A 是完整支援的終點，不是次級選項——幾十本書的規模，直接 grep 轉好的 markdown 真的就夠了。

如果你是叫 AI 幫你裝，直接告訴它你要哪一條線；[`AGENTS.md`](AGENTS.md) 第一件事就是問這個，然後跳過你這條線用不到的步驟。

## 為什麼這件事很難（以及為什麼直覺做法會失敗）

把原始 PDF 丟給大模型看似簡單，直到你撞上真正的問題：

- **成本與延遲** — 600 頁的書就是 1-2M token，每次提問都重讀一次撐不住
- **靜默資料遺失** — 掃描頁和壞掉的字型編碼會產生亂碼，模型會安靜地跳過，你永遠不知道筆記少了半章
- **文字錯亂** — 教科書多半雙欄，預設抽取會把左右欄交錯，而「這是亂碼嗎」的簡單檢查會**通過**這種洗牌後的輸出，因為單一字元本身沒問題
- **圖片消失** — 解剖圖、分類表、治療流程圖，往往是一章最精華的部分，文字抽取全部丟掉
- **沒有根據的輸出** — AI 憑記憶寫筆記會產生幻覺，每條主張都得能追溯到來源

這套 pipeline 把上面每一項當成獨立的工程問題，各有刻意的解法，分成五關。

## 設計哲學

- **本機優先、省 token** — 昂貴的 AI 留給檢查頁面和綜合；抽取文字只要電腦上的程式做得到，就交給程式
- **關卡不靠 AI 感覺** — 每張圖、每個 OCR 頁面都先過阻擋型 QC，而且 QC 鏈全是純計算、沒有模型參與。閾值**永遠不為了讓失敗案例過關而調整**
- **沒有引用就不算數** — 每條主張都追溯到書＋章節；AI 推論的內容明確標記

## 五道關卡

### 第一關 · 轉檔 — PDF/EPUB → 乾淨 markdown

PyMuPDF 文字抽取，每頁約 130 毫秒。轉檔不花 token，轉完請 AI 逐頁比對才會（見[費用](#費用)）。三個不那麼直覺的設計：

- **文字層要看過才算數** — 原生文字層會**說謊**：舊 OCR 讀錯、字型對照表壞掉、文字整整錯位一頁，每個字元看起來都正常。程式只做兩個便宜的檢查（前 5 頁幾乎沒有字、抽樣頁多半是怪字元）來決定要不要先送 OCR，通過不代表文字正確。所以轉完後，你同意的話，由便宜的模型把每一頁的圖片和文字放在一起比，只重做有錯的頁（`converter/page_check.py look`）。沒看過的書會被點名「還沒檢查」
- **雙欄閱讀順序** — line-level 欄位分群重建雙欄的真實閱讀順序，並保留 exact-fallback，讓單欄頁面與最單純的抽取結果 byte-identical（`T2N_COLUMN_SORT=0` 可關閉）
- **出版社符號字型的符號會保留** — 有些書用沒有 Unicode 對照表的字型印 `<`、`≥`、`±`、`−`，抽出來的文字會無聲無息少掉符號：「< 25 mmHg」變成「25 mmHg」。轉檔程式認得常見的字符名稱，遇到不認得的會印一行說明。（`T2N_SYMBOL_FONTS=0` 可恢復舊輸出。）
- **欄間距不在正中央時，先量再切**（0.9.0）— 欄位排序過去一律從頁面正中央切開。BMJ 這類頁面的欄間距在寬度 0.59 處，左欄每一行都跨過中線，輸出變成左右欄一行一行交錯（某篇論文 1,348 對相鄰正文行有 1,005 對跨欄）。現在先從欄寬的行量出真正的欄間距；中線切法會把行分錯邊時，該頁改用單純抽取（等於它的 `T2N_COLUMN_SORT=0` 輸出）（`T2N_COLUMN_GUTTER_CHECK=0` 恢復舊輸出）
- **章節檔從標題那一行開始**（0.9.0）— 過去書籤切在該頁頂端，上一章的最後一句會掉進下一章的檔案。現在從印著章名的那一行切（正上方的 `Chapter 5`／`PART II` 標籤一起帶走），上面的文字留在上一個檔。作者 285 本書的 corpus 中有 142 本書的相鄰檔案之間有文字搬動（`T2N_SPLIT_AT_HEADING=0` 恢復舊輸出）
- **批次轉檔最後做一次分診，含閱讀順序檢查**（0.9.0）— `--batch-dir` 會寫出 `OUTPUT_DIR/batch_manifest.json`，並對這次轉的書寫出 `batch_triage.json`。除了 OCR、表格、切分的判定，分診還用 PDF 本身的幾何量出每個雙欄頁的閱讀順序，任何一頁讀起來是交錯的，整本書就標成 `REVIEW`——這是其他檢查全部會放過的缺陷。只出報告（`T2N_BATCH_TRIAGE=0` 可略過）
- **同頁書籤不再產生空章節檔** — Part 書籤和它的第一章常指向同一頁，過去會替 Part 留下 0-byte 的 `chNN_*.md`。現在落在同一頁的書籤合併成一個章節檔；留下的檔案檔名與內容不變，所以 `chNN` 編號會跳號。37 本真實書籍量測：空檔 1,220 → 1（頁碼倒退的書籤，刻意不處理）（`T2N_SPLIT_SAME_PAGE_MERGE=0` 恢復舊輸出）
- **重轉會先清掉自己的舊章節檔** — 過去 `--batch-dir` 重轉一本書時，新章節檔只會依檔名覆蓋舊檔，新切法不再產生的章節就一直留在磁碟上、繼續被索引。現在 `full_text.md` 重寫成功後，會先刪掉這本書先前的切分檔（`chNN*.md`、`pages_NNNN-NNNN.md`，只限該書資料夾第一層）；轉檔失敗則保留舊檔，log 會列出每個被刪的檔名。39 本真實書籍量測：重轉原本會留下 1,214 個殘檔，全部沒有文字（`T2N_CLEAR_STALE_CHAPTERS=0` 可關閉）
- **表格 pass 加閘門** — `pdfplumber` 的表格偵測是轉檔最慢的部分。我們用便宜的 `fitz` 前置檢查（框線特徵含三線表，加上多語 Table/表 關鍵字）先過濾，讓表格稀疏的書轉檔**快約 3.4 倍**又不漏表（`T2N_TABLE_GATE=0` 可關閉）
- **跨頁表格合併** — 課本表格常常跨頁。設 `T2N_TABLE_MERGE=1` 可把「結束在頁面底部」的表格與「下一頁頂端、欄位幾何相符」的表格縫成一張（欄數／欄 x 邊界一致、中間無標題），並去除重複的表頭列，留下 `<!-- table continues from page N -->` 追溯註解。同樣採 exact-fallback：預設關閉時輸出 byte-identical
- **頁框假表格剔除** — 頁面裝飾（內容外框加上頁首橫線）就足以讓 `pdfplumber` 在整頁範圍「找到」一張表：1 欄、整頁文字全部塞進同一個 cell。這種輸出比「漏掉表格」更糟——真正的多欄表格會被壓成一欄、逐行交錯，但標題與每個數值都還在，看起來像乾淨可引用的資料，實際上 row↔column 的對應已經毀了。只有 1 欄、且最大 cell 超過 500 字元，或 bbox 本身就佔半頁以上的候選會被丟棄，並留下 `<!-- ⚠️ page-frame pseudo-table rejected on page N -->` 註解——該頁的正文本來就保有這些文字。實測在**上百本書中佔抽出表格的 9.9%**；人工判讀 10 本書共 34 頁的樣本中，28 頁確為缺陷，剩下 6 頁合法的方框清單完全沒有損失（token 100% 都仍在頁面正文中）。預設**開啟**（這是修正錯誤輸出，不是新功能）；`T2N_TABLE_FRAME_REJECT=0` 可還原舊行為
- **錯綁表格的複查佇列** — QC gate 擋得住*結構性*損壞，卻看不到**錯綁**：數值被併進乾淨表格的**錯誤列**（續頁把某類固醇劑量融進下一個藥的列、檢驗值的臨床判讀掛到錯誤病況）。結構上毫無破綻，gate 就放行了——而它讀起來像乾淨可引用的資料。沒有安全的自動修法（正確的「值→列」對應正是待疑之處，硬修不是漏抓就是把好表格弄壞），所以我們不猜、改為**把高風險子集標記出來交二審**：續頁表格（孤兒列融合的溫床）與劑量/閾值表格（`mg`、`mL`、`mg/kg`、`IU`、劑量範圍——這裡綁錯是本工具能產出的最嚴重錯誤）。每張標上 `<!-- ⚠️ table needs out-of-band review … verify against PDF page N -->` 註解並記入佇列；二審是自帶模型的一趟（先快速文字模型、視覺模型當升級）。實測中，續頁×劑量交集的表格約 **6 張有 1 張**帶高嚴重度錯綁，隨機表格樣本則趨近 0——危害正好集中在兩個觸發條件的交集。以 `T2N_REVIEW_QUEUE=1` 開啟（預設關；臨床語料建議開）。失敗模式細節與一份 hazard-primed 驗證器 prompt 見 [`docs/table-review.md`](docs/table-review.md)。
- **跨欄類別標頭收合** — 密集的 drug×屬性網格（復健藥理參考書是最糟案例）裡有像「Corticosteroids: Used to reduce inflammation.」這種段落標頭，被抽取器複製到*每一欄*，變成一整列的幽靈全寬資料列，還會位移到真正資料列的對齊。真正的資料列絕不會把一句話重複在所有欄，所以這個簽章毫不含糊：任何一列只要 ≥3 個非空 cell 是同一段 ≥15 字元的字串，就收合成單一標頭 cell。純結構修正——絕不在列與列之間搬動數值，因此不可能製造錯綁。單本實測：**232 張表中 130 張（56%）**帶此模式。預設**開啟**（修正錯誤輸出）；`T2N_TABLE_HEADER_COLLAPSE=0` 可還原 byte-identical 輸出。
- **整本書表格失敗偵測** — 表格遺失是雙峰分布：一本書要嘛抽得好好的，要嘛整本無聲全滅。若 `pdfplumber` 讀到 0 頁而 `fitz` 開得起來，或整本有 ≥10 個表格 caption 卻抽出 0 張表，轉檔報告與 markdown 本身都會出現明確警告，而不是什麼都沒有。純偵測，不改變抽取行為。在本語料庫 34 本零表格書中觸發 22 本，正常抽表的書則一本都不誤報（`T2N_BOOK_TABLE_CHECK=0` 可關閉）
- **書層級表格可靠度旗標** — 有些書天生對表格抽取充滿敵意：當一本書很大比例的表格觸發結構 QC flag 時，個別的 `⚠️` 標記無法傳達出「*整本書*的表格都不可信」。QC gate 看得到結構、看不到「值綁到錯的列」的錯綁，因此高 flag 率正是「這裡任何一張表沒對過 PDF 都別信」的代理指標。觸發判準是**內容遺失**而非「任何 QC flag」：6 本試點實測顯示，任何-flag 率在每本密集臨床書都落在 39-64%，根本分不出好壞；而 content-retention（頁面文字層有、卻沒進到任何 cell 的文字）則是 40/27/17/12/2/0%。若一本書 ≥`BOOK_CONTENT_LOSS_RATE`（25%）的表格（且至少 10 張）有內容遺失，markdown 最上方會掛一個 `> [!caution]` banner，告訴下游 LLM 每張表都要對照原始 PDF 查核，並把 `reliability_flagged` / `content_loss_rate` / `flag_rate` 寫進 per-book 統計。純偵測。

掃描書與字型損壞的書會落入 **OCR 階梯** — Surya → PaddleOCR-VL → 本地視覺模型。請線上模型重抄是另一條路，由你決定：價格和你電腦要花的時間會並排列出來。`--batch-dir` 的自動路由**以整本書為單位**：一個 PDF 觸發兩個便宜檢查之一，整份檔案就送去 OCR，工具不會自己在同一本書裡混用引擎。只有幾頁壞掉時，用 `page_check.py replace` 或 `retype` 換掉那幾頁，其他頁一個位元組都不動。沒有顯示卡的電腦可以用 RapidOCR（每頁約 5 秒）。專案**附一份參考 OCR adapter**（`converter/surya_adapter.py`，對應 Surya 0.22.x），介面有明文規格，換別的引擎不必動到 converter — 見 [`docs/surya-adapter.md`](docs/surya-adapter.md)，裡面也寫了**第一次啟動前就該設好的推論伺服器記憶體上限**。階梯本身詳見 [`docs/ocr-ladder.md`](docs/ocr-ladder.md)，內含**硬體分級的模型選擇表**（無 GPU／Apple Silicon／NVIDIA 8GB／16GB+），讓你按自己的 VRAM 選引擎與 ollama 模型，而不是轉到一半 OOM。

### 第二關 · 切塊 — 切成可語意搜尋的單位

目錄（index）太粗（一個主題橫跨多章）；手動 tag 維護不完也切不夠細。答案是**語意 embedding**。但切塊是設計決策，不是固定視窗：切太小失去脈絡，切太大稀釋語意。我們**照標題結構切塊**，並帶上每塊的上層章節脈絡，讓撈回來的每一塊都是有出處、自成一體的完整概念。

### 第三關 · 檢索 — 在幾十本書裡找到對的那本

跨書搜尋跑在與姊妹專案 [**ask-your-library**](https://github.com/drpwchen/ask-your-library) 相同的引擎上 — 本地 LanceDB + `qwen3-embedding:0.6b` embeddings（它對教科書 corpus 的預設）。搜尋本身不會送出資料；Claude 從結果裡讀到的段落會送到 Anthropic。在單純相似度之上，我們加了**來源加權**：把你最信任的參考書（考試指定用書、學會官方教科書）分數調高，並依版本新舊調整，讓 AI 在任何主題上優先取用**你**信任的來源。

### 第四關 · 撰寫 — 一套筆記演算法，不只是一段 prompt

筆記品質來自流程，不是模型：

- **先盲寫** — AI 先完整地從教科書 corpus 查完資料，**才**去看既有筆記，讓舊筆記的結構與內容無法干擾新草稿，合併放在最後
- **Template 驅動抓取** — 每種主題有固定模板。這是關鍵：它告訴 AI 該去書裡找什麼，也讓每份筆記形狀一致，讓**你**讀得更快。像開頭的 Summary、Management algorithm 這種段落，存在本身就是為了幫助理解，不只是放資料。每天實際使用的模板收在 [`templates/`](templates/)，含原始繁體中文版與英文翻譯
- **沒有引用就不算數** — 每條主張都帶書名＋章節；AI 用自己知識補的一律標記為推論
- **非破壞性合併** — 覆寫既有筆記前，會先確認你的 vault 有版本控制，否則改成在旁邊寫 draft，絕不靜默蓋掉你手寫的筆記

詳見 [`workflows/note-writing.md`](workflows/note-writing.md)。

### 第五關 · 抽圖片 — 最難的一關

每本書的圖片排版邏輯都不同，沒有單一裁切規則。我們用**通用的幾何比對方法**（圖說認領最近的可指派圖像），後面接一道**決定論 QC 閘門**：兩項檢查——留白填充與文字滲入——都是純計算，所以同一張圖永遠得到同一個判定。QC 全程沒有模型參與：問模型的檢查曾讓同一張圖這次過、下次不過（issue #16），所以模型檢查被整段移出 QC 鏈，抽圖路徑完全不需要本地視覺模型。閘門**寧可 hard-fail 也不亂猜**，所以指錯頁碼會得到拒絕而不是錯圖。至於一張過了 QC 的圖「值不值得嵌入」是另一個問題，由 frontier 級模型在嵌入前逐張閱讀分類（見 workflow 的分類步驟）。

通過閘門的裁切圖還要面對第二個、性質不同的問題：*這到底是不是一張圖？* **決定論式的雜訊前置閘**（`figures/pregate.py`）只憑頁面 metadata 就殺掉章名橫幅與空白裁切——不用模型、不做逐書調參——並告訴呼叫端跳過這個 fig_id，而不是重試。它的校正要求是好圖零誤殺，因為被殺掉的圖沒有第二次機會；兩個評測集上實測皆為 0。

當某本書抽錯時，你修正**那本書**的邏輯一次，之後從它抽的每張圖都正確。這一關迭代過很多版，目前仍屬**實驗性質**，還無法涵蓋所有書，非常歡迎改良 PR。詳見 [`figures/CALIBRATION.md`](figures/CALIBRATION.md)。

### Bonus · 可插拔的證據補充

筆記流程有選用的 hook 點，可從外部來源補強草稿 — 臨床實證 API、給付／規範資料庫、文獻搜尋。為了控制專案規模，這些放在本 repo 之外；流程文件標明它們接入的位置，讓你接上自己領域的來源。

其中我每天在用的臨床實證 hook 另外開源成 [**openevidence-tools**](https://github.com/drpwchen/openevidence-tools)：一組 OpenEvidence 提問工具，加上一個檢查回傳引用的 verify 工具。它的參考來源是 [htlin222/openevidence-mcp](https://github.com/htlin222/openevidence-mcp)，不是 fork。提醒**一定要跑 verify**，引用是會出錯的。

## 設計成讓 AI 幫你部署

你大概是想讓**你的** AI 來裝這套，這正是預設路徑：

> 把 Claude Code（或任何有能力的 coding agent）指到這個 repo，說：
> **「讀 AGENTS.md，幫我把它裝起來。」**

[`AGENTS.md`](AGENTS.md) 是寫給 agent 看的：裝依賴、設定、轉第一本書、安裝兩個 Claude Code skill、跑筆記流程，還有 token 護欄，避免天真的 agent 把整本書讀進 context 燒掉上百萬 token。

## 以 Claude Code plugin 安裝

兩個 skill 也包成 Claude Code plugin，這個 repo 本身就是 marketplace。在 Claude Code 裡：

```
/plugin marketplace add drpwchen/textbook-to-note
/plugin install textbook-to-note@drpwchen
```

裝好後是 `/textbook-to-note:textbook-to-md` 與 `/textbook-to-note:figure-remap`，會直接指向 plugin 自帶的腳本，不用再替換 `{REPO}`。plugin 不會幫你裝 Python 套件：skill 執行的是 `python`，那個 Python 要有轉檔器的依賴（在 clone 下來的 repo 裡 `pip install -r requirements.txt`）。語意搜尋不在 plugin 裡，是[快速上手](examples/quickstart.md#5-選配用-ask-your-library-做語意搜尋約-23-分鐘)第 5 步的選配。

請用上面的 GitHub 寫法。本機路徑的 marketplace（`/plugin marketplace add <資料夾>`）會把整個資料夾複製進 Claude Code 的 plugin 快取，連同你在那裡跑過轉檔留下的 `.venv/`、`output/`、`corpus/`（一次實測 312 MB）；要從本機試 plugin，請指向一份乾淨的 `git clone`，不要指向你的工作目錄。

## 目錄結構

```
converter/    PDF/EPUB → markdown（convert.py）、看頁與換頁（page_check.py）、
              病人資料與電腦檢查（patient_check.py、pc_check.py）
figures/      圖片抽取 + 決定論 QC 閘門 + 雜訊前置閘（進入點 figure_remap.py）
citations/    章節引用回查——證明每個「Author Ch.N」真的指向存在的章節
skills/       可直接放入 Claude Code 的 skill 定義（textbook-to-md、figure-remap）
workflows/    筆記撰寫演算法（可改造成你自己的筆記系統）
docs/         架構、OCR 階梯 + 硬體分級模型表、OCR adapter 介面規格
examples/     快速上手、可轉換的範例章節（OpenStax，CC BY 4.0）、目標筆記格式範例
shared/       環境變數驅動的設定（config.py）
```

## 需求

- Python 3.10+，裝在虛擬環境裡：`python3 -m venv .venv`（Windows：`py -m venv .venv`），啟用後再 `pip install -r requirements.txt`（或 `pip install -e .`，會多出 `t2n-convert` / `t2n-post-convert` 指令）。Homebrew 的 Python 與新版 Debian／Ubuntu 會擋下裝到系統的 `pip install`（PEP 668）；逐步做法見 [`examples/quickstart.md`](examples/quickstart.md)
- **純 CPU 是一等公民路徑**（數位原生 PDF，最常見的情況），不需要 GPU
- 選用（處理掃描書的 OCR 階梯與語意搜尋）：NVIDIA GPU 或 Apple Silicon + [Surya OCR](https://github.com/VikParuchuri/surya)、[ollama](https://ollama.com) 加小視覺模型與 `qwen3-embedding:0.6b` embeddings，全部在本機執行，本身不會送出資料。之後 Claude 為了檢查或回答問題而打開的圖片和文字，會送到 Anthropic。抽圖與其 QC 閘門完全不需要這些（0.7.1 起為純計算）。見 [`docs/ocr-ladder.md`](docs/ocr-ladder.md) 的硬體分級表
- Intel Mac 用同樣的指令安裝，見 [Intel Mac](examples/quickstart.md#intel-mac-1)（尚未在實機上試過）。Windows 的智慧型應用程式控制若擋下 Python（`uv` 下載的那份沒有簽章），改裝 [python.org](https://www.python.org/downloads/windows/) 的版本：[說明](examples/quickstart.md#windows出現應用程式控制原則已封鎖此檔案)
- CI 在 Windows、macOS、Linux 上用 Python 3.10 與 3.12 跑測試，並在這三個系統外加 Intel Mac runner 上從全新 checkout 跑 quickstart；另有一個 Windows job 用 cp1252 主控台（不開 UTF-8 模式）跑。Windows 特有的坑都在程式碼裡處理掉了（cp950 subprocess 解碼、路徑操作）

## 更新

轉檔工具會自己告訴你：GitHub 上有新版時，執行結束會印一行
`textbook-to-note 有新版 X（你現在是 Y），對 AI 說『幫我更新轉檔工具』 · New version X (you have Y): ask your AI agent to update textbook-to-note`。檢查是工具裡的
一般 Python 程式（`shared/update_check.py`）：一天最多一次（時間記在 `~/.cache/textbook-to-note/`），
對 GitHub 公開的 releases API 發一個不需登入的請求，逾時 3 秒，不送出任何關於你或你的書的資料，
不需要 GitHub 帳號。API 被限流時（每個 IP 每小時 60 次，一間教室共用一個對外 IP 很快就用完），改讀
`main` 分支上 `pyproject.toml` 的版本，只多讀一次。沒有網路就什麼都不印。`T2N_UPDATE_CHECK=0`
完全關閉（輸出與沒有這個功能的版本 byte-identical）。

要更新，跟你的 AI agent 說「幫我更新轉檔工具」：[`AGENTS.md` § Updating](AGENTS.md#updating) 會帶它
pull、重裝相依套件，並摘要你的版本之後 `CHANGELOG.md` 的變更。自己手動：在啟用的 venv 裡
`git pull --ff-only`，再 `pip install -r requirements.txt`，然後讀 `CHANGELOG.md`。當初是下載 ZIP、不是 git clone？那就沒有東西可以 pull：AI 會把新版解壓縮到
新資料夾，再把你的 `books/`、`output/`、`corpus/`、`cache/`、`.env` 搬過去（同樣寫在
`AGENTS.md` 那一節），或幫你改成 git clone，之後更新只要一個指令。版本號承諾什麼：
[`docs/versioning.md`](docs/versioning.md)。

## 費用

轉檔器免費、在本機跑，不花 LLM token。會花錢的是 AI 做的事：逐頁比對、寫筆記（第 4 關）和回答問題。這些都跑在你本來就在用的 AI coding agent 裡（例如 Claude Code 訂閱），由該 agent 計費，不是這個 repo 收費。以 600 頁、2026 年 12 月的 API 牌價算：Claude Haiku 每頁比對約 1 美元，Claude Sonnet 重抄三成約 5 美元，整本重抄約 18 美元，字多的頁會再貴一點。占訂閱每週額度多少是推估，Anthropic 沒有公布；表在 [`docs/ocr-ladder.md`](docs/ocr-ladder.md#what-it-costs)。OCR 與語意搜尋用本機模型，只花電費與硬碟空間，沒有 API 費用。

## 限制

- 抽圖（第 5 關）仍是實驗性質，不是每本書都能處理；QC 閘門沒過時它選擇拒絕而不是亂猜。
- 逐頁比對抓得到大部分的錯，不是全部：拿真的書頁測試，42 頁有錯的抓到 38 頁，81 個不見或看反的符號與方向指出 75 個。大約每 5 頁好的會有 1 頁被誤判、白抄一次。圖和流程圖裡的字，哪條路都不會抄。
- 病人資料檢查是給投影片、講義、自己掃描和來自醫院的檔案用的，出版的書不查。它只在文字裡找病歷號、身分證字號、生日、姓名欄和電話。手寫、臉、寫成故事的病例都會漏，不能當保證。
- 自動送 OCR 以「整本書」為單位，不是逐頁；只壞幾頁時，事後單獨換掉那幾頁。
- QC 閘門看得到表格結構，看不到「數值被放到錯的列」。高風險表格只會被標記待覆核（需自行開啟），不會自動修正；劑量與閾值請對照 PDF。
- 轉出來的文字品質取決於 PDF。掃描或字型損壞的書要靠 OCR：有表格或很難讀的掃描檔，需要顯示卡或 Apple Silicon；一般內文用處理器就可以（RapidOCR）。
- 不附任何教科書內容，也不含索引器；語意搜尋要靠 ask-your-library。
- 必要依賴 PyMuPDF 是 AGPL-3.0（見英文版的授權說明）。

## 請用你自己的書

這個工具**不含任何教科書內容**，唯一例外是[快速上手](examples/quickstart.md#繁體中文快速上手)用的一章開放授權範例（[出處與授權](examples/sample/ATTRIBUTION.md)）。它處理你已擁有的 PDF：買的電子書、機構授權下載、開放授權教材（[OpenStax](https://openstax.org)），或在當地法律允許下自己掃描的紙本書。請尊重書籍的授權條款。

## 相關專案

- [**ask-your-library**](https://github.com/drpwchen/ask-your-library)（舊名 vault-search）— 第三關所基於的本地語意搜尋引擎
- [**openevidence-tools**](https://github.com/drpwchen/openevidence-tools) — 接在 Bonus 關的 OpenEvidence 提問 + verify 工具組
- [**note-supplement**](https://github.com/drpwchen/note-supplement) — 反方向的工具：把新素材補進**已經寫好**的筆記，內建衝突偵測與分級寫入

## 授權

MIT © 陳柏威 Po-Wei Chen（[drpwchen](https://github.com/drpwchen)）

## Support 支持

覺得這個工具有幫助嗎？歡迎[請我喝飲料](https://drpwchen.com/support/) 🧋
If this tool helped you, you can [buy me a drink](https://drpwchen.com/en/support/).
