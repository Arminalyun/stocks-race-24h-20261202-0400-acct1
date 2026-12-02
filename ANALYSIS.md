# stocks-race-24h-20261202-0400 — Dev-window analysis (acct1)

Dev window: 1 Des 2026 04:01 UTC → 2 Des 04:00 UTC, 1.440 bar/menit per aset, tanpa gap.
Harga = USDC/token (NVDAX ~$154, QQQX ~$663, SPYX ~$741, TSLAX ~$413-418).
Depth o_depth rata-rata ~$780K–1,07 jt USDC → impact buy $250 ≈ 2,3–3,2 bp, $500 ≈ 4,7–6,4 bp.
Round trip ≈ 10 fee + 5 slip + 10 fee + 5 slip + ~2× impact ≈ **35–42 bp**.

## Per aset (return total window / vol 1m / bar flat / 60m move >42bp)

| Aset | Total | sd 1m | flat o==c | 60m sd | 60m \|r\|>42bp |
|---|---|---|---|---|---|
| NVDAX | +0,15% | 9,40 bp | 20,1% | 81 bp | 49,1% |
| QQQX | +0,51% | 2,10 bp | 72,2% | 24 bp | 6,7% |
| SPYX | +0,22% | 1,36 bp | 57,2% | 12 bp | 1,2% |
| TSLAX | +1,33% | 4,97 bp | 40,4% | 37 bp | 20,6% |

Equal-weight buy-and-hold ≈ +0,55% ≈ +$5,50 gross → **net +$1,96** (grade-local).

## Regime per 6 jam (UTC)

| Blok | NVDAX | QQQX | SPYX | TSLAX | Karakter |
|---|---|---|---|---|---|
| 04–10 | +0,45% | −0,06% | −0,01% | −0,15% | Sepi, NVDAX pelan naik |
| 10–16 | **+2,84%** | +1,09% | +0,51% | **+1,94%** | **Surge besar (pre-market + US open)** |
| 16–22 | −1,29% | +0,30% | +0,03% | +0,63% | NVDAX fade |
| 22–04 | −1,71% | −0,78% | −0,31% | −1,07% | Semua turun (overnight drift down) |

Jam paling aktif (mean |1m ret|): **14:00 UTC 6,85 bp, 15:00 UTC 6,23 bp** (US open),
lalu 10:00–11:00 UTC (3,15/2,58 bp, pre-market). Trend-efficiency rendah (0,01–0,45):
mayoritas chop/noise, gerakan besar terkonsentrasi di blok 10–16 UTC.
Korelasi 1m: QQQX–SPYX +0,60, NVDAX–QQQX +0,44, NVDAX–TSLAX +0,16.

## Edge yang terukur (bukan asumsi)

- **NVDAX big-move continuation (edge terkuat):** setelah R60 > +150 bp,
  next-60m mean **+84 bp**, median +109 bp, P(next > +42 bp) = **71%** (n=83).
  Setelah R60 +60..+100 bp justru REVERT (next mean −27 bp) — moderat = noise.
- **Spike reversion 15m:** NVDAX setelah R15 > +80 bp → next-15m mean **−39 bp**,
  P(next < −42 bp) = 42%. TSLAX setelah R15 +50..+80 bp → next −19 bp.
  → spike = tempat JUAL (take-profit), bukan beli.
- **Dip-buy lemah:** NVDAX setelah R60 −100..−60 bp → next-60m mean +16 bp,
  median +24 bp (< biaya 42 bp). Setelah R60 < −80 bp (15m) → next +6 bp.
  → bounce HANYA menguntungkan dengan threshold dalam + TP cepat + ukuran kecil.
- **Donchian 60m breakout:** up-break next-60m NVDAX +21 bp, QQQX +14 bp, TSLAX +11 bp
  (positif tapi < biaya — perlu filter R60 besar).
- **Autokorelasi:** 1m lag1 +0,18..+0,31 (mikrostruktur, tidak bisa ditrade);
  15m lag1 ≈ 0 sampai −0,11; 60m lag1 NVDAX +0,375 (n=23, noisy).
- **US session vs overnight (60m):** TSLAX US 13–21 UTC mean +19 bp vs overnight −2 bp;
  NVDAX sd 60m overnight 92 bp (pre-market surge) vs US 53 bp.
- **Vol clustering kuat:** NVDAX setelah |1m ret| top-quintile → next |r| 9,2 bp
  vs bottom-quintile 2,1 bp.

## Baseline kit — grade-local dev window (semua valid)

| Baseline | Net PnL | Trade | Max DD | Catatan |
|---|---|---|---|---|
| buy-and-hold | **+$1,96** | 4 | 1,48% | Satu-satunya profit; tapi 4 trade < 20 |
| hold-cash | $0,00 | 0 | 0% | Gagal dev gate |
| momentum | −$36,40 | 75 | 3,83% | Churn |
| ema-cross | −$64,77 | 175 | 6,48% | Paling parah (cross 1m = noise) |
| rsi-bollinger | −$31,87 | 77 | 3,23% | Churn |
| adx-momentum | −$54,51 | 126 | 5,45% | Churn |

**Kesimpulan karakter window:** window ini BRUTAL untuk trading aktif — semua baseline
aktif rugi $32–65. Sinyal 1m/15m adalah noise di bawah biaya 42 bp. Satu-satunya uang
ada di: (a) ride gerakan besar NVDAX/TSLAX (blok 10–16 UTC), (b) hindari blok turun,
(c) jual ke spike 15m, (d) bounce dalam secukupnya. QQQX/SPYX praktis tidak bisa
ditrade (gerakan 60m jarang > biaya) — entry ke keduanya SELALU rugi di semua varian uji.
