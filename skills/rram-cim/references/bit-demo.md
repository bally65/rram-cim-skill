# One-bit rewrite / 一個位元的改寫

Open [the interactive example](../assets/bit-demo.html) locally. Click a square to inspect a pair, or use the arrow keys. Each row is the first input X and each column is the second input Z. The outline marks the current pair. The 32 score rows are available as a table. The browser holds only the public synthetic image.

從 Skill 目錄執行下列命令，也能用 Python 3.10 以上重現。第一行顯示繁體中文，第二行輸出每個候選的得分及受影響的輸入。第三行示範自備模型，將檔名換成自己的 128 B 實體格式權重檔。資料只讀取到記憶體，原檔不會改寫。

```sh
python3 scripts/bit_demo.py --lang zh-TW
python3 scripts/bit_demo.py --pair 0 1 --address 65 --bit 3 --json
python3 scripts/bit_demo.py --image weights.bin
```

## Why the default output changes

The public fixture uses eight features and seed 123. The query joins two 8-bit vectors. Each of 32 possible output symbols scores one point per matching bit out of 16. Ties go to the lowest symbol ID. The default input IDs are 0 and 1.

| State | Byte 65 | Score of 11 | Score of 15 | Winner |
| --- | --- | ---: | ---: | ---: |
| Original | 0x33 | 12 | 12 | 11 |
| Toggle bit 3 | 0x3B | 11 | 12 | 15 |
| Restore bit 3 | 0x33 | 12 | 12 | 11 |

This projection bit belongs to P[11], feature 0. Only 37 of the 1,024 input pairs change winner in this particular experiment. A changed score can leave the winner unchanged. IDs are arbitrary symbols in this example. There is no trained text corpus.

輸入編號固定為 0、1 時，11 號和 15 號原本都得 12 分，同分取較小的 11 號。翻轉位址 65 的第 3 位後，11 號少一分，15 號勝出。再翻回去會恢復原狀。這個例子有 37 組預測改變，其他模型或位元的結果可能不同。

## Use your own 128 bytes

The optional `--image` argument accepts exactly 128 raw bytes or a file ending in `.hex` containing exactly 128 whitespace-separated one- or two-digit hex values. It reads the D=8 hardware order. Check the format before interpreting results. A file with the right length can still have the wrong mapping.

- Bytes 0–31 are the first input table U. Bytes 32–63 are the second input table Z.
- Bytes 64–95 encode P, and bytes 96–127 encode Q. For candidate y and feature f, use the table start plus 4 × f + floor(y / 8), then bit y modulo 8. Bit 0 is least significant.
- A logical U/Z/P/Q dump needs the two projection tables transposed into this bit-sliced order. The input tables already use one byte per symbol.
- The script toggles one bit in a private bytearray, computes all outputs, toggles it back, and checks all bytes and predictions. It never overwrites the input file. Run it on a copy when comparing hardware variants.

Only the integer scoring rule is evaluated here. The 1,024 logical bits correspond to 512 input devices, 1,024 devices for differential projections and 64 references in the proposed physical design. Refer to the [electrical checks](verification.md) for write pulses, margins, disturbance, energy and device variability. The script makes no claims about physical endurance, cost or inference speed.
