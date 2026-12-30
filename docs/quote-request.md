# 氧化鈦憶阻器試作詢價範本 / TiOₓ prototype RFQ template

請依專案修改寄送地、陣列大小、供應電壓和測試需求，再擇一語言寄送。A 案詢問可量測的試片，B 案詢問整合晶片，C 案供接受其他材料時選用。若使用供應商的保密資料，請先確認分享範圍。

Edit the destination, dimensions, supply and test requirements before sending. Choose one language and keep only the relevant options. A covers test structures, B covers an integrated chip and C allows alternative switching materials. Check permissions before sharing design files.

## 中文

**主旨｜詢問 TiOₓ 可改寫憶阻器陣列與 CMOS 存內運算晶片的最小試作批量及報價**

您好，

我們正在評估一個可反覆寫入二值權重、以電流加總實作矩陣向量運算的混合訊號原型，預計在台灣測試。想請貴單位先確認可承接的範圍，再按下列各案分別提供概算、最低訂單總額及交期。若只承接其中一步，也請說明交付形式與下一道製程需要的條件。

**A　先驗證材料與重寫**

能否提供現有的 TiO₂ 或缺氧 TiO₂₋ₓ 測試晶片，或以既有光罩製作獨立兩端元件和一個小型陣列（例如 4 × 4）？請報最便宜的可量測方案，列出電極、切換層、基板、接觸焊墊、樣品數及是否附測試資料。希望能確認初次成形需求、限流、讀寫電壓及脈寬、兩種電阻狀態的分布、反覆寫入、讀取干擾和未選單元的變化。若只有鍍膜服務，請另列其前置與後續工序。

**B　整合 TiOₓ 和 CMOS**

研究版使用 SKY130 幾何與 1.8 V 供電假設，核心範圍約 161 × 111.52 µm，尚未計入獨立晶片的焊墊、靜電保護和密封環。陣列有 25 列 × 32 組，每組兩個電阻，合計 1,600 個實體元件。512 個儲存單端輸入權重，1,024 個組成 512 對差動投影權重，另有 64 個參考元件，合計 1,024 個可改寫的獨立權重位元。運算需要多列同時讀取、類比電流加總及八路感測。

目前 GDS 的 201/0 只標示第二與第三層金屬間的預定位置，尚無代工廠核可的 TiOₓ 製程。可以依貴單位的設計規則重畫。請比較下列可行做法。

- 採用貴單位可提供的 CMOS 及後段整合製程。請列出支援的節點、材料堆疊、最小接點及間距、成形和高壓元件要求，以及可提供的元件模型、版圖和驗證規則。
- 將接點改接至最上層金屬並預留鈍化層開口，再製作 TiOₓ 和上電極。能否接受外部供應的裸晶或必須整片晶圓？請提供送件尺寸、表面平坦度、可接受金屬、對準、溫度及封裝限制。

**C　可選的替代材料**

若現有製程採 HfOₓ 或其他切換層，請獨立列出材料和價格。請確認能否自行設計選擇電路、存取陣列的類比電流、同時啟用多列並逐一改寫。若只能經由數位讀寫介面存取封閉的記憶體巨集，也請註明。

**請將費用及交付條件分開列示**

1. 最低計費面積、每批最少晶粒數、裸晶批次總價，以及取得至少一顆已封裝且完成指定功能測試樣品的總價或計價方式。請說明是否保證良品及重做條件。
2. 製程設計套件與授權、工程設計及移植、光罩、晶圓製造、額外材料製程、切割、封裝、首次成形、測試、運送至台灣、稅費等包含與另計項目。
3. 是否接受台灣個人、公司或學研團隊，是否有共用晶圓、既有樣品、學研補助或開源優惠，能否與特殊記憶體模組併用。請提供幣別、報價有效期、近期收件日期及預估交期。

謝謝您的協助。

## English

**Subject | Minimum order and feasibility of TiOₓ memristor test structures and a CMOS compute-in-memory prototype**

Hello,

We are evaluating a mixed-signal prototype that stores rewritable binary weights and performs matrix-vector multiplication by summing currents. We plan to test it in Taiwan. Could you identify the parts of the work you can support and quote the options below separately? A partial scope is welcome. Please specify the handoff conditions for any steps to be completed elsewhere.

**A. Lowest-cost electrical test vehicle**

Do you have existing TiO₂ or oxygen-deficient TiO₂₋ₓ samples, or could an existing mask set provide two-terminal devices and a small array such as 4 × 4? Please quote the least expensive electrically accessible option. Specify the electrodes, switching film, substrate, probing pads, sample count and included data. We would like to evaluate forming, current compliance, read and write voltages and pulse widths, high and low resistance distributions, repeated programming, read disturbance and unselected-cell disturbance. If you offer film deposition alone, please identify the other steps we would need.

**B. Integrated TiOₓ and CMOS prototype**

Our research layout uses SKY130 geometry and assumes a 1.8 V supply. Its 161 × 111.52 µm core outline excludes a standalone pad frame, ESD structures and seal ring. There are 25 rows of 32 pairs, or 1,600 physical resistive elements. These include 512 single-ended input devices, 1,024 devices in 512 differential projection pairs and 64 references. They represent 1,024 independently rewritable weight bits. We need simultaneous multi-row reads, analog current summation and eight sensing channels.

The current GDS layer 201/0 is a research marker for proposed devices between metal 2 and metal 3. It has no qualified TiOₓ process mapping. We can redesign for your process. Could you assess either integration route?

- CMOS with a supported back-end memory process. Please indicate technology node, stack, minimum contact size and pitch, forming and high-voltage requirements, access to device models, layout rules and verification decks.
- Redesigned top-metal contacts with passivation openings for subsequent TiOₓ and top-electrode fabrication. Can you accept third-party diced chips or do you require whole wafers? Please provide substrate, planarity, metal, alignment, thermal and packaging constraints.

**C. Alternative switching materials, quoted separately**

If you provide HfOₓ or another switching film, please specify the stack and cost separately. Can we design the selectors, access analog array currents, activate multiple rows and rewrite individual devices? Please flag any offering restricted to a digital memory macro interface.

**Commercial and delivery details**

1. Minimum billable area and lot size, total bare-die lot price, and the cost or pricing basis to obtain at least one packaged sample tested against agreed functions. Please state any yield guarantees and rerun terms.
2. Please separate PDK and licensing, engineering and porting, masks, wafer processing, special material steps, dicing, packaging, forming, functional tests, shipping to Taiwan, duties and taxes. Please identify excluded steps.
3. Can you serve individuals, companies or research groups in Taiwan? Are existing samples, shared wafer runs, academic access or open-source discounts available with the memory module? Please state currency, quote validity, submission dates and lead time.

Thank you for your help.

---

Template © 2026 bally65 · [MIT license](https://github.com/bally65/rram-cim-skill/blob/main/LICENSE)
