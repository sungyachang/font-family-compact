# font-family-compact

[English](README.md) · **繁體中文**

為支援**同家族直體補字**的電子書閱讀器精簡靜態 TrueType（`glyf`）與 OpenType CFF1 字型。CLI 可獨立執行，不需要閱讀器原始碼。

有些字型家族的西文有原生斜體，漢字在直體與斜體中則共用相同輪廓。這個工具保留完整的 Regular 和 Bold，從 Italic、BoldItalic 移除重複的 CJK 字元對應，同時保留西文斜體。

| 四檔家族 | 檔案總大小 | 最低 MMU pages |
|---|---:|---:|
| GenKiMin EB Garamond TW | 61.16 → 31.76 MB | 40 → 28 |
| GenKiMin Alegreya TW | 60.52 → 31.12 MB | 39 → 27 |

[主機測試](docs/results.md)每次模擬載入一個家族。Xteink X3 實際可用的記憶體與螢幕顯示效果仍待實機驗證。

**先確認閱讀器支援同家族補字。** 不支援時請使用原字型。若家族只有兩個檔案，工具預設保留完整的 Italic，避免合成粗斜體缺字。

## 安裝與使用

需要 Python 3.11 以上版本。已安裝 pipx 和 Git 時，可直接從 GitHub 安裝。

```sh
pipx install git+https://github.com/sungyachang/font-family-compact.git
```

也可以下載原始碼，在虛擬環境中安裝。

```sh
git clone https://github.com/sungyachang/font-family-compact.git
cd font-family-compact
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

將 `./Family` 換成字型目錄的實際路徑。建議先用 `--dry-run` 預覽結果。

```sh
font-family-compact --help
font-family-compact ./Family --dry-run
font-family-compact ./Family -o output
```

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

Regular 與 Italic 為必備樣式。相互配對的直體和斜體必須具有相同的 OS/2 字重。下表以 [Witch Reader 實驗分支](https://github.com/sungyachang/witchhunt-reader/tree/experiment/intra-family-glyph-fallback)為準。R、I、B、BI 分別代表 Regular、Italic、Bold、BoldItalic。

| 檔案 | 預設處理 | 閱讀器行為 |
|---|---|---|
| R I B BI | 以 R 為基準精簡 I，以 B 為基準精簡 BI | 保留西文原生樣式，缺字由同字重直體補上 |
| R I B | 以 R 為基準精簡 I | BI 改用 B，西文失去傾斜效果 |
| R I BI | 以 R 為基準精簡 I，完整保留 BI | B 可能改用 R |
| R I | 完整保留 I | 合成 BI 使用 I，無法由同字重直體補字 |

`--allow-synthetic-risk` 可強制精簡兩檔家族。僅建議用於實驗，或已確認能正確處理合成樣式的閱讀器。測試中，每組強制精簡的兩檔家族都在合成 BI 時出現中文缺字。工具不會以 R 為基準刪除 BI 的字元對應。

在受測版本中，EPUB 的 `BackupFont` 會在量測文字前，為已載入的 SD 卡輪廓字型選擇樣式。它會檢查基底字元及後續疊加記號，略過預設可忽略的字元，並假設可列印 ASCII 齊全。當斜體和同字重直體都有實體檔案時，閱讀器會先嘗試該直體，再使用外部備援字型。未經此流程的文字、介面文字、舊版韌體、其他閱讀器或不支援的字元組合，仍可能缺字或顯示錯誤字重。請保留原始字型。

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

選用的 Linux 主機測試需要 Git、CMake、Ninja、C++20、閱讀器的主機建置依賴，以及可信任的外部專案原始碼。腳本將指定版本的閱讀器和已初始化的配套 SDK 匯出到新的 `build/witch`，只替換副本內的效能測試進入點。上游 CMake 會下載 GoogleTest、ArduinoJson 和 SdFat。離線建置時可將 `READER_DEPS` 設為相容 CMake `_deps` 目錄的絕對路徑。只有閱讀器測試及 EPUB 產生工具依賴實驗分支。

參考環境使用 Python 3.13.5、[GenKiMin-EBGaramond](https://github.com/sungyachang/GenKiMin-EBGaramond) `49f1df8`、[GenKiMin-Alegreya](https://github.com/sungyachang/GenKiMin-Alegreya) `093f874` 及 genyo-font `880b7c9`。兩個 GenKiMin 專案的 `build/fonts` 下需備妥 TW、TC 與 TW-K10 目錄。CID 測試字型以 GenKiMin2 TW 的 R、B 兩份 OTF 兼作測試用斜體，調整名稱及樣式旗標。另以改名後的 OpenDyslexic 測試真正的西文 CFF 斜體。

```sh
sh tools/build-reader.sh ../witchhunt-reader ed6210d
python tools/cff_fixture.py ../genyo-font build/cid
python tools/matrix.py ../GenKiMin-EBGaramond ../GenKiMin-Alegreya build/matrix -j 3
python tools/package_x3.py build/matrix build/x3
(cd build/x3 && sha256sum -c SHA256SUMS)
```

請使用新的輸出目錄。報告中的 `four`、`three`、`no-bold`、`two` 依序對應上表四種配置。`risk` 強制精簡兩檔家族，`western` 則使用完整四檔。可查看[測試報告](docs/results.md)、[CSV](docs/summary.csv) 或 [JSON](docs/summary.json)。每個本機案例的 `result.json` 另含字型校驗值、各樣式的 SD 資料區大小、最低可載入頁數及其相鄰值、32 與 54 pages 的載入結果、字形快取紀錄區容量及渲染紀錄。

測試工具檢查檔案辨識、樣式分配、`fitsStore`、`planLayout`，並在 SimNorFlash 上實際執行 `TtfFontSet` 載入。可用空間為 54 pages 時，會在四種字級比較 AV 字距、ffi 連字、實際使用的樣式、字形前進量與點陣圖雜湊。補字結果必須與對應直體一致。MMU 用量受映射資料表、查找篩選器及儲存配置影響，無法單憑檔案大小推算。

[X3 實機驗證指南](docs/X3.zh-TW.md)說明如何安裝字型、檢查雙語 EPUB 及還原設定。建議先使用 `build/x3/four.zip`。各 ZIP 使用相同家族名稱，請分別測試，勿交疊安裝。工具不會修改韌體或裝置。
