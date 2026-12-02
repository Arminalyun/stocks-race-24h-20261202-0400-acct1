# stocks-race-24h-20261202-0400 — STRATEGI akun 1: "BIG-MOVE RIDER"

## Ringkasan
Long-only, regime-aware, NVDAX + TSLAX saja untuk entry. QQQX/SPYX TIDAK PERNAH
di-entry (gerakan 60m mereka < biaya round-trip; semua varian uji merugi di keduanya).
Tiga kaki: (A) continuation gerakan besar (edge utama), (B) bounce dalam NVDAX,
(C) scale-in/out bertahap (tranche + TP1/TP2 + re-add) untuk menaikkan jumlah trade
tanpa menambah sinyal baru. Semua entry EDGE-triggered (sinyal harus BARU crossing,
bukan level yang bertahan) + cooldown 60 bar pasca-exit — ini yang membunuh churn
(v1 level-triggered: 110 trade, −$23,76).

## Hasil validasi (harness replay lokal `replay6.py`, fill = next-bar open + fee 10bp + slip 5bp + impact a/D)

| Varian final | FULL net PnL | Trade | Max DD | Paruh 1 (0–719) | Paruh 2 (720–1439) |
|---|---|---|---|---|---|
| **FINAL (dipilih)** | **+$6,55** | **22** | **0,41%** | +$5,73 / 10 tr / 0,30% | −$0,11 / 4 tr / 0,08% |
| bounce90 trail150 | +$6,32 | 20 | 0,41% | +$5,74 / 10 | −$0,18 / 4 |
| bounce80 trail150 | +$6,52 | 22 | 0,41% | +$5,70 / 10 | −$0,11 / 4 |
| no-bounce (referensi) | +$6,42 | 9 | 0,41% | +$5,48 / 6 | $0,00 / 0 |

vs buy-and-hold +$1,96 (4 trade) dan semua baseline aktif −$32 s/d −$65.
Paruh lemah (paruh 2, rezim turun) hanya −$0,11 — tidak rugi besar, sesuai syarat anti-overfit.
Sensitivitas: bounce 80/85/90 → FULL +$6,32–6,67, 20–22 trade; trail 100/150 → +$6,32–6,67;
cooldown 60 > 30 (+$1,80); TP1 100 > 70 (+$0,85); size NVDAX 35% > 30% (+$0,74).
Tidak ada knife-edge: ±10–20% perubahan parameter tidak membalik hasil.

## Parameter FINAL (jangan diubah tanpa re-validasi split-half)

### Sinyal (per aset, dari close; Rk = return log k-menit dalam bp)
- EMA fast 12, slow 48 (1m closes). Warmup 60 bar sebelum trade pertama.
- Breakout: close >= max close 30 bar terakhir (hi30). (hi60 TERLALU ketat: memblokir
  48 dari 64 bar sinyal NVDAX.)

### A. Continuation entry (tier-1 saja; tier-2 DIMATIKAN — merugi di semua uji)
- NVDAX: R60 > **150** bp DAN R30 > **40** bp DAN close >= hi30 DAN EMA12 > EMA48.
  Size **35%** equity.
- TSLAX: R60 > **100** bp DAN R30 > **40** bp DAN close >= hi30 DAN EMA12 > EMA48.
  Size **25%** equity.
- QQQX/SPYX: TIDAK ADA entry. Drift leg (US session): DIMATIKAN (merugi −$1,85).
- Entry HANYA saat sinyal BARU crossing (edge): simpan prev_sig per simbol.
  Setelah exit pada suatu simbol: cooldown **60 bar** sebelum entry ulang.
- Tranche: beli **60%** size saat sinyal, **40%** sisanya bar berikut JIKA R30 > 0
  dan posisi masih ada. Min notional per order **$25**.

### B. Bounce entry (NVDAX saja)
- Edge: R60 < **−85** bp (crossing dari atas). Size **12%** equity, tranche 60/40 sama.
- Posisi bounce: TP **+50** bp dari entry, stop **−60** bp.
- **PENTING:** posisi bounce DIKECUALIKAN dari exit "trend death" (death = R60<0 +
  EMA down — kondisi itu TRUE by construction tepat setelah beli dip; bug ini
  sempat membunuh semua bounce di v5, rugi −$0,10/trade sia-sia).

### Exits (prioritas per simbol per bar, SATU aksi per bar, urutan ini persis)
1. **TP1:** gain > **+100** bp → jual 50% qty saat itu (hanya jika split_tranche).
2. **TP2:** setelah TP1, gain > **+160** bp → jual 50% dari sisa (25% awal).
3. **Re-add (sekali per episode):** setelah TP1, jika R30 > **+30** bp DAN pullback
   dari peak 0–50 bp → beli kembali 50% qty awal (cap 15% equity, min $25).
4. **Spike-TP:** R15 > **150** bp (NVDAX) / **80** bp (TSLAX), HANYA jika sudah
   hold ≥ **25** bar → jual semua. (Tanpa min-hold, spike-TP memotong entry baru.)
5. **Trailing stop:** harga turun > **150** bp (NVDAX) / **120** bp (TSLAX)
   dari peak close sejak entry → jual semua.
6. **Hard stop:** gain < **−100** bp (NVDAX) / **−90** bp (TSLAX) vs entry → jual semua.
7. **Trend death:** R60 < **0** DAN EMA12 < EMA48 → jual semua (KECUALI posisi bounce).
8. **Stale:** hold > **240** bar → jual semua.

### Portfolio guard
- Total eksposur maks **70%** equity (NVDAX 35 + TSLAX 25 + bounce 12 = 72% → dipotong
  oleh cap; entry baru dibatasi sisa room).
- **DD guard:** equity DD dari peak > **6%** → likuidasi SEMUA posisi + cooldown
  global **120** bar tanpa entry baru. (Max DD terukur 0,41% — guard jauh di atasnya.)
- **No-entry last 120 bar** window (hindari churn di akhir; exits tetap jalan).
  Likuidasi akhir otomatis oleh harness di close terakhir.
- max_slippage_bps per order: **500** (gerakan 1m maks teramati 78 bp; headroom ~6x).

## Ekspektasi angka (dari harness; grade-local bisa sedikit berbeda karena fill integer)
- FULL dev: **+$6,55, 22 trade, max DD 0,41%** (biaya $2,39; NVDAX +$5,62, TSLAX +$0,94,
  QQQX/SPYX $0 — atribusi per-aset sudah diaudit vs arus kas). Dev gate (PnL > 0) LULUS dengan margin.
- Paruh 1: +$5,73 / 10 trade / 0,30%. Paruh 2: −$0,11 / 4 trade / 0,08%.
- Risiko utama (jujur): jumlah trade di race window bergantung pada ada/tidaknya
  1–2 gerakan besar + beberapa dip −85 bp di hari race. Di hari yang sangat sepi/turun
  (mirip paruh 2), trade bisa < 20 — tidak ada trade berekspektasi positif yang bisa
  dipaksakan di rezim itu; memaksakan entry di QQQX/SPYX/tier-2/drift TERBUKTI merugi.
  Strategi ini memilih: PnL positif + trade secukupnya, bukan 20 trade yang merugi.

## Yang TIDAK BOLEH diubah saat implementasi (builder)
1. JANGAN nyalakan lagi tier-2, drift leg, atau entry QQQX/SPYX — semuanya merugi
   di FULL dan di kedua paruh (bukan satu paruh saja).
2. JANGAN ubah entry jadi level-triggered — churn kembali (v1: 110 trade, −$23,76).
3. JANGAN hapus edge-trigger + cooldown 60 bar + min-hold 25 bar untuk spike-TP.
4. JANGAN terapkan trend-death ke posisi bounce.
5. JANGAN ubah urutan prioritas exit; TP1 HARUS sebelum TP2; re-add HANYA sekali
   per episode dan HANYA setelah TP1.
6. Fill HARUS dimodelkan seperti harness saat backtest lokal (next-bar open, fee 10bp,
   slip 5bp, impact 1+a/D vs o_depth); bot final TIDAK menghitung fill sendiri —
   harness yang mengisi; bot hanya kirim order + baca fills dari batch.
7. Determinisme: tanpa wall-clock/random/network; semua state dari bar; EMA seed dari
   close pertama; urutan iterasi simbol tetap NVDAX, QQQX, SPYX, TSLAX.
8. Satu posisi per simbol di ledger internal; qty/notional dalam integer
   (micro-USDC untuk notional, raw unit 1e8 untuk qty); max 16 order/reply (kita ≤ 8).
9. Warmup 60 bar; no-entry last 120 bar; DD guard 6% + cooldown 120 bar.
