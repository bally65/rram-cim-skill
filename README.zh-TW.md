# 可改寫憶阻器存算一體設計與驗證

## 先試試看

**[下載 Skill](https://github.com/bally65/rram-cim-skill/releases/download/skill-2026-12-30/rram-cim.skill) · [通用 ZIP](https://github.com/bally65/rram-cim-skill/releases/download/skill-2026-12-30/rram-cim.zip) · [下載離線互動頁](https://github.com/bally65/rram-cim-skill/releases/download/skill-2026-12-30/bit-demo.html)**

沒有設計軟體也能試。下載 HTML 後直接用瀏覽器開啟。先翻轉選定的位元，再還原，看看為什麼 11 號和 15 號會交換名次。圖上的 1,024 格代表兩個輸入符號的所有組合，預設有 37 格改變。這是固定合成權重的整數實驗。

要在 Codex 使用，將通用 ZIP 解壓後的 `rram-cim` 資料夾放入 `$CODEX_HOME/skills`，預設為 `~/.codex/skills`。若已有同名資料夾，請先保留自訂內容。也可以在解壓後的 `rram-cim` 內執行 `python3 scripts/bit_demo.py --lang zh-TW`。需要 Python 3.10 以上，無須安裝套件。

> 用 $rram-cim 重現 128 B 的例子。為什麼只改一個位元就會改變預測？還原後核對全部輸入，告訴我哪些結論還缺實體量測。

## 專案內容

這個專案把晶片研究拆成三個可獨立使用的部分。

- **Codex Skill** 整理容量計算、反覆寫入、鄰近干擾、波形積分與版圖檢查。單獨安裝即可使用基本稽核工具。
- **RTL 控制器** 支援逐位元組寫入、清零、讀回、兩個門檻校驗、有限重試與連續字元輸出。
- **版圖生成器** 畫出互補傳輸閘、欄選擇、行驅動、取樣電容、自動歸零感測器、門檻產生器與讀取供電電路。另附選用的頂層整合工具。

本專案採 MIT 授權。氧化鈦接點使用額外研究圖層。所有結果都屬於模擬或版圖檢查，沒有實體晶片量測、耐久度保證或製造報價。

[八維特徵版本](docs/SINGLE_ENDED.md#eight-feature-example) 在單格版圖中放入 128 B，能表示 1,024 個二值參數。完整電路使用 1,600 個假設電阻元件，已重跑整片繞線、連線比對和指定的數位時序檢查。這是兩字元輸入的預測器。關於材料切換和可製造性，請先看[驗證紀錄](docs/VALIDATION.md#balanced-eight-feature-implementation)。

## 製造評估與公開下載

[研究版下載](https://github.com/bally65/rram-cim-skill/releases/tag/research-2026-12-30) 包含原始碼、可單獨安裝的 Skill 及繁體中文費用試算。下載 [試算工具](docs/fabrication-cost.zh-TW.html) 後，直接用瀏覽器開啟即可調整面積、匯率和預算。

這顆氧化鈦晶片尚無確定製造報價。工具採用 IHP 氧化鉿製程的 2027 公開費率作為改材後的比較基準。請參閱[製造條件與計價方式](skills/rram-cim/references/fabrication.md)及[中英文詢價範本](docs/quote-request.md)，分開詢問材料試片、完整晶片與替代製程。

## 先跑軟體和 RTL

```sh
git clone https://github.com/bally65/rram-cim-skill.git
cd rram-cim-skill
make check
make rtl
```

第一項檢查只需 Python 3.10 以上。第二項需要 Icarus Verilog 和 vvp。合成測試資料由固定種子生成，不需要下載私人模型。

| 維度 | 二值權重 | 寫入映像 | 記憶元件數 |
| ---: | ---: | ---: | ---: |
| 4 | 512 | 64 B | 1,024 |
| 5 | 640 | 80 B | 1,280 |
| 6 | 768 | 96 B | 1,536 |

這張表是可生成的記憶陣列規格。判斷單格晶片可用容量時，還要確認包含數位控制的頂層佈線能否通過檢查，以及改寫後能否正確推論。

## 畫版圖和測試脈衝

```sh
python3 -m pip install -r requirements.txt
make macro
make spice
```

生成器的輸出在 `build/macro4/`。再次執行時請指定新的空目錄。脈衝測試需要 ngspice，以連續狀態完成寫 1、寫 0，再給不足以設定的電壓。範例使用假設的切換時間常數，無法推定真實元件的寫入速度。

若要進一步整合，請參閱 [接腳協定](docs/INTERFACE.md) 和 [實體設計說明](docs/PHYSICAL.md)。製程套件需要自行取得，上游規則、標準元件和工具有各自的授權條件。

## 減少輸入表所需的元件

[單端輸入表版本](docs/SINGLE_ENDED.md) 把一對元件分開，用來保存兩個不同的輸入位元。輸出矩陣仍用互補對。768 個參數需要 384 個輸入元件、64 個參考元件與 768 個矩陣元件，共 1,216 個。共用參考列造成額外的初始化與可靠度需求。896 參數版仍有未解的電氣或繞線問題，僅供研究。

```sh
python3 examples/rtl_demo.py --single-ended
python3 layout/generate.py --single-ended --d 6 --out build/input6
python3 skills/rram-cim/scripts/cim_audit.py map build/input6/electrodes.csv
```

## 從版圖驗到權重改寫

建議從四維特徵的 [判斷樹版本](docs/PHYSICAL.md#integrated-profiles-with-explicit-word-drivers) 開始。它把比較順序寫進控制器。更換權重時仍會找出最高分，平手時取編號最小者。公開合成範例對全部 1,024 種輸入共用 17,094 個時脈，原始控制器為 22,424 個。不同模型的速度會改變。

[電路模擬步驟](docs/TRANSIENT.md) 說明如何用本機提供的元件模型，在一次暫態模擬裡改寫一個權重、再次推論，接著還原並確認結果。可以用 `route_audit.py` 檢查版圖、連線紀錄及時序，並保留檔案摘要。請一起看[驗證範圍與限制](docs/VALIDATION.md)。

## 針對新權重調整速度

`python3 examples/threshold_plan.py --d 6` 會用合成權重計算比較次序，列出全部 1,024 組輸入的平均時脈數。也可以用 `--hex` 指定本機相容的權重檔。結果只影響搜尋順序，無法從中推算實際功耗。更動控制器後，仍需重新驗證電路和版圖。

[模擬證據](docs/VALIDATION.md) 列出各版本已經做過的檢查。實體生產價格、額外材料、初次成形與耐寫次數仍要另外確認。請勿把公開程式碼視為可直接投片的設計套件。

## 安裝 Skill

把 `skills/rram-cim` 複製到 Codex 的技能目錄，保留同名的既有安裝。

```sh
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
test ! -e "$dest/rram-cim" && cp -R skills/rram-cim "$dest/"
```

安裝後可以這樣呼叫。

> 請用 $rram-cim 檢查這份可改寫記憶體設計，區分實體儲存位置和可用模型參數，核對寫入前後的鄰近元件，再以相同輸出速率比較耗電。
