# font-family-compact

[English](README.md) · **繁體中文**

為支援**同家族直體補字**的電子書閱讀器精簡靜態 TrueType（`glyf`）與 OpenType CFF1 字型。CLI 可獨立執行，不需要閱讀器原始碼。

有些字型家族的西文有原生斜體，漢字在直體與斜體中則共用相同輪廓。這個工具保留完整的 Regular 和 Bold，從 Italic、BoldItalic 移除重複的 CJK 字元對應，同時保留西文斜體。

## 我需要精簡字型嗎？

先用 `--dry-run` 預覽。斜體檔和直體檔差不多大，又想省下 SD 卡空間時，最值得一試。若兩者含有成千上萬個重複的中日韓字形，通常能省下不少空間。

| 四檔家族 | 原始大小 | 精簡後 | 節省比例 |
|---|---:|---:|---:|
| GenKiMin EB Garamond TW | 61.16 MB | 31.76 MB | 48.1% |
| GenKiMin Alegreya TW | 60.52 MB | 31.12 MB | 48.6% |

[實測檔案大小](docs/results.md)採十進位 MB。[單一樣式映射](https://github.com/jpirnay/witchhunt-reader/pull/1539)要求每個樣式都能單獨載入。若超出上限的是斜體檔，精簡可能有幫助。Regular 和 Bold 仍完整保留，直體檔過大的問題會繼續存在。舊版 MMU 數據無法預測現行韌體的 RAM 用量或翻頁速度。

若原字型可正常載入且空間充裕、只有直體檔，或使用西文主字型搭配獨立的中文備援字型就能滿足需求，可以跳過精簡。預設模式保留具有獨特輪廓的中日韓斜體字形，這類家族可能只會縮小一點。

## 先確認閱讀器相容性

| 閱讀器 | 建議 |
|---|---|
| Witch Reader 2.60 及更早版本 | 請用原始字型。移除的字元可能顯示為 �。 |
| 僅含 #1539 的版本 | 請用原始字型。一次映射一個樣式並未提供同家族補字功能。 |
| 含 [#1547](https://github.com/jpirnay/witchhunt-reader/pull/1547) 的版本 | 可在 EPUB、TXT 或 Markdown 試用 Compact。下方列出 X3 實測版本。 |
| KOReader、其他閱讀器、桌面或手機應用程式 | 本專案尚未驗證。確認各樣式都能正確補字前，請使用原始字型。 |

### X3 實機預覽

| 樣本 | Compact 作為主字型 | Compact 作為備援字型 |
|---|---|---|
| 繁中 · 樣式 | <img width="300" alt="X3 · 繁中 · 樣式 · Compact 作為主字型" src="https://github.com/user-attachments/assets/62b67212-b3bf-4386-806f-c127981ae6f6" /> | <img width="300" alt="X3 · 繁中 · 樣式 · Compact 作為備援字型" src="https://github.com/user-attachments/assets/c2bf68a5-f871-4993-97fe-ea49af547797" /> |

[查看八張照片與實測紀錄](docs/X3.zh-TW.md) · 兩欄分別使用 Compact 作為主字型與備援字型。

## 安裝與使用

需要 Python 3.11 以上版本。已安裝 pipx 和 Git 時，可直接從 GitHub 安裝。

```sh
pipx install git+https://github.com/sungyachang/font-family-compact.git@v0.2.0
```

也可使用 Git 和虛擬環境安裝（macOS 或 Linux）。

```sh
git clone --branch v0.2.0 https://github.com/sungyachang/font-family-compact.git
cd font-family-compact
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Windows PowerShell 可直接執行虛擬環境內的程式（以下以 Python 3.11 為例）。可用這組指令取代上方的安裝步驟。

```powershell
git clone --branch v0.2.0 https://github.com/sungyachang/font-family-compact.git
cd font-family-compact
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\font-family-compact.exe .\Family --dry-run
.\.venv\Scripts\font-family-compact.exe .\Family -o output
```

若使用 pipx 或已啟用虛擬環境，請用下方指令。將 `./Family` 或 `.\Family` 換成同一家族的靜態 Regular、Italic 及選用粗體檔案所在目錄。

```sh
font-family-compact --help
font-family-compact ./Family --dry-run
font-family-compact ./Family -o output
```

### 在 Witch Reader 試用

1. 找到 `output` 底下的新子目錄。預設家族名稱以 `Compact` 結尾。請在電腦上保留原檔。
2. 在網頁介面開啟 **Font Manager → Upload a font**，一次上傳新家族的所有字型檔。
3. 將新家族設為 **Reading Font**（主字型）或 **Backup Font**（備援字型）。開啟有斜體及粗斜體的中西文混排 EPUB，與原始字型比對後再決定是否移除卡上的舊字型。

### 更多 CLI 範例

以下跨行指令適用於 POSIX shell。

如果授權檔放在其他位置，而且你想產生 JSON 報告，可以用新的輸出目錄試跑。

```sh
font-family-compact ./Family -o output-with-report \
  --license ./OFL.txt --report output-with-report/report.json
```

工具只掃描指定目錄當層的 `.ttf` 和 `.otf`。它會略過能辨識的額外樣式，例如 Medium。如果同一樣式有多個候選檔案，請逐一指定。

```sh
font-family-compact --regular Family-Regular.otf --italic Family-Italic.otf \
  --bold Family-Bold.otf --bold-italic Family-BoldItalic.otf \
  --family-name "My Reader" --keep-unicodes U+3040-309F,30A0-30FF \
  --keep-text keep.txt -o output
```

上例會產生 `output/MyReader/MyReader-Regular.otf` 及其他樣式。家族子目錄和報告檔都必須尚未存在，報告檔應放在家族子目錄外。所有樣式通過驗證後才會建立最終目錄，原檔保持不變。

選用的 JSON 報告包含 SHA-256、檔案大小、字形數、Unicode 對應數、移除數量、總計及警告。`--dry-run` 在記憶體內完成驗證，不寫入檔案。結束碼 0 代表成功，1 代表處理失敗，2 代表參數語法錯誤。

## 字型配置與補字行為

Regular 與 Italic 為必備樣式。相互配對的直體和斜體必須具有相同的 OS/2 字重。下表以 [Witch Reader PR #1547](https://github.com/jpirnay/witchhunt-reader/pull/1547) 的補字功能為準。R、I、B、BI 分別代表 Regular、Italic、Bold、BoldItalic。

| 檔案 | 預設處理 | 閱讀器行為 |
|---|---|---|
| R I B BI | 以 R 為基準精簡 I，以 B 為基準精簡 BI | 保留西文原生樣式，缺字由同字重直體補上 |
| R I B | 以 R 為基準精簡 I | BI 的合成方式取決於閱讀器 |
| R I BI | 以 R 為基準精簡 I，完整保留 BI | B 可能改用 R |
| R I | 以 R 為基準精簡 I | 合成 BI 缺字時也需要同家族直體補字 |

兩檔家族可加上 `--keep-full-italic` 保留完整 Italic。舊指令的 `--allow-synthetic-risk` 仍可使用，效果與預設相同。工具不會以 R 為基準刪除 BI 的字元對應。

在支援此功能的韌體上，EPUB、TXT 與 Markdown 會在主字型及每個備援字型家族內先嘗試指定樣式，再尋找對應直體。使用精簡檔前也請確認閱讀器支援合成粗斜體補字，並保留原始檔。

## 常見問題與排除方法

**兩檔還是四檔？** 閱讀器支援合成粗斜體補字時，Regular + Italic 就夠用。需要原生粗體與粗斜體時，請一併提供 Bold 和 BoldItalic。v0.2.0 起預設精簡兩檔家族，`--keep-full-italic` 只適用於兩檔配置。

**為什麼中文仍是直體？** 斜體缺字時，閱讀器會取用對應的直體字形。西文仍會傾斜，中文可能看不出強調效果。若需要保留原有差異，請用原始字型。

**出現 � 或跳到其他字型怎麼辦？** 先切回原字型。確認韌體支援補字、一次上傳所有產生的樣式，並檢查主字型及備援字型設定。含 #1547 的版本也能用 Compact 作為備援字型。請另測粗斜體。

**為什麼檔案幾乎沒變小？** 預設的 `cjk` 模式保留輪廓或度量不同的字形，共用元件也可能留下。`western` 處理範圍較廣，可能改變間距及符號形狀，使用前請查看警告。

**翻頁會更快或更省 RAM 嗎？** 兩者都無法保證。首頁表格量測的是儲存空間。

**如何還原？** 重新安裝原始字型即可。工具不會更動原檔。單靠精簡檔無法可靠地還原已移除的字元對應。

**輸出路徑已存在怎麼辦？** 改用新的輸出路徑。若需要 JSON，請在產生的家族子目錄外指定新報告檔名，並移除 `--dry-run`。

## 精簡策略與驗證

- 預設的 `--profile cjk` 處理漢字、平假名、片假名、韓文和注音。若水平或垂直度量、垂直原點或展開後的輪廓不同，就保留斜體字形。即使輪廓相同，字型微調與點陣化方式仍可能造成像素差異。
- `--profile western` 也會替換其他非拉丁字元，包括符號及需要依上下文排版的文字。此模式允許輪廓與度量不同，並會提出警告，版面可能因此改變。
- 兩種模式都保護 ASCII、拉丁字母、標點、組合記號、分隔符號、控制字元、私用區字元、常見西文連字、異體字序列的基底字元，以及直體缺少的字元。移除前會確認兩個樣式都涵蓋可列印 ASCII。
- 使用 `--keep-unicodes` 指定以逗號分隔的十六進位碼位或含首尾的範圍，或用 `--keep-text` 保留 UTF-8 檔案中的字元。兩個選項都能重複使用，只對原本存在的字元對應生效。
- FontTools 保留相關 OpenType 排版功能及其依賴、傳統字距調整和字型微調。移除字元對應後，共用字形、元件與替代字形仍可能保留。工具會重新開啟輸出檔，檢查對應、輪廓、度量及中繼資料，並以 HarfBuzz 比對開關字距調整與連字時的範例。這些範例無法涵蓋所有語系或跨字型的上下文排版。
- 直體保留原始字形順序與資料表，僅調整命名、必要的標頭校驗值、CFF 命名及失效的數位簽章。請使用 Unicode cmap 一致的獨立靜態 sfnt 字型。不支援可變字型、字型集合、CFF2 或網頁字型。精簡過程可能移除自訂資料表、點陣字形、彩色圖層或非 Unicode 編碼，請避免用於依賴這些資料的字型。

## 命名與授權

預設在家族名稱後加上空格和 `Compact`。可用 `--family-name NAME` 自訂名稱，或以 `--keep-name` 保留原名及原本的樣式連結。保留原名可能與已安裝的字型或快取衝突。檔名主體和 PostScript 名稱使用 ASCII，過長或含非 ASCII 字元時會加上可重現的雜湊值。工具同步更新 CFF 名稱，並保留原字重、樣式旗標、作者、著作權與授權紀錄。

請只處理你有權修改的字型。工具會複製字型同目錄的常見授權檔，也可重複使用 `--license PATH` 補充其他聲明。若偵測到與保留字型名稱（Reserved Font Name）衝突，即使指定 `--keep-name` 也會停止。自動檢查無法判定完整授權或辨識所有命名限制。重新散布前請核對來源條款、[OFL 授權規定](https://openfontlicense.org/open-font-license-official-text/)、各語系名稱及必要聲明，並依規定另取新名稱。

## 開發與測試

```sh
python -m pip install -r requirements-dev.txt
python -m pip install --no-build-isolation -e .
python -m pytest -q
```

測試在本機建立小型 TTF 與 CFF 字型，涵蓋 Unicode 異體字序列、複合字形、字距調整、連字、斜體獨有字元、字重及度量差異、多語系命名、自訂保留範圍與輸出路徑安全。

## 閱讀器整合測試

**僅供重現舊版結果。** `ed6210d` 的 `risk` 組必須出現缺字才會通過舊測試。請勿用此條件判斷 #1547。

選用的 Linux 主機測試需要 Git、CMake、Ninja、C++20、閱讀器的主機建置依賴，以及可信任的外部專案原始碼。腳本將指定版本的閱讀器和已初始化的配套 SDK 匯出到新的 `build/witch`，只替換副本內的效能測試進入點。上游 CMake 會下載 GoogleTest、ArduinoJson 和 SdFat。離線建置時可將 `READER_DEPS` 設為相容 CMake `_deps` 目錄的絕對路徑。只有閱讀器測試及 EPUB 產生工具依賴實驗分支。

參考環境使用 Python 3.13.5、[GenKiMin-EBGaramond](https://github.com/sungyachang/GenKiMin-EBGaramond) `49f1df8`、[GenKiMin-Alegreya](https://github.com/sungyachang/GenKiMin-Alegreya) `093f874` 及 genyo-font `880b7c9`。兩個 GenKiMin 專案的 `build/fonts` 下需備妥 TW、TC 與 TW-K10 目錄。CID 測試字型以 GenKiMin2 TW 的 R、B 兩份 OTF 兼作測試用斜體，調整名稱及樣式旗標。另以改名後的 OpenDyslexic 測試真正的西文 CFF 斜體。

```sh
sh tools/build-reader.sh ../witchhunt-reader ed6210d
python tools/cff_fixture.py ../genyo-font build/cid
python tools/matrix.py ../GenKiMin-EBGaramond ../GenKiMin-Alegreya build/matrix -j 3
python tools/package_x3.py build/matrix build/x3
(cd build/x3 && sha256sum -c SHA256SUMS)
```

請使用新的輸出目錄。報告中的 `four`、`three`、`no-bold`、`two` 對應舊版測試。`two` 加上 `--keep-full-italic` 作對照，`risk` 使用目前的兩檔預設，`western` 則使用完整四檔。可查看[測試報告](docs/results.md)、[CSV](docs/summary.csv) 或 [JSON](docs/summary.json)。每個本機案例的 `result.json` 另含字型校驗值、各樣式的 SD 資料區大小、最低可載入頁數及其相鄰值、32 與 54 pages 的載入結果、字形快取紀錄區容量及渲染紀錄。

測試工具檢查檔案辨識、樣式分配、`fitsStore`、`planLayout`，並在 SimNorFlash 上實際執行 `TtfFontSet` 載入。可用空間為 54 pages 時，會在四種字級比較 AV 字距、ffi 連字、實際使用的樣式、字形前進量與點陣圖雜湊。補字結果必須與對應直體一致。MMU 用量受映射資料表、查找篩選器及儲存配置影響，無法單憑檔案大小推算。

[X3 實機指南](docs/X3.zh-TW.md)列出新版測試流程。[舊版套件說明](docs/historical/X3.zh-TW.md)僅供重現實驗。
