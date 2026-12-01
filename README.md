# SliceHold-24h — 1-minute cbBTC bot

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/workspacekholik/btc-race-24h-01/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/workspacekholik/btc-race-24h-01/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

> Catatan: nama repo proposal `btc-race-24h-01` — ganti di badge di atas bila repo dibuat dengan nama lain.

Bot trading cbBTC/USDC di bar 1 menit untuk bounty make.fun **BTC race 24 jam**
($100 USDC, race 3 Des 2026 01:15 WIB – 4 Des 2026 01:15 WIB). Python 3.13,
stdlib saja, tanpa network, tanpa jam dinding, tanpa randomness — setiap
keputusan murni fungsi dari bar yang dikirim harness.

## Strategi: SliceHold-24h

Pengukuran di dev window (1.440 bar, 24 jam) menunjukkan sinyal 1 menit
tidak punya edge: return 1 menit ~7,25 bps noise, autokorelasi lag-1 +0,123,
dan semua strategi cepat yang diuji di race 4 jam sebelumnya (EMA cross,
RSI/Bollinger, Donchian, SMA trend, buy-the-dip, trailing stop, dan delapan
ide trader terbukti) **rugi** setelah fee + slippage + price impact dihitung
persis. Satu-satunya sumber profit yang tahan uji adalah drift multi-jam —
buy-and-hold mencetak ~+$26 bersih di dev window. Jadi bot ini:

1. **Beli drift, bukan sinyal.** Beli penuh $1.000 dalam sepuluh slice
   $100 (satu per bar). Slice juga memangkas impact pool — pool reset tiap
   bar — jadi satu round trip slice-an biayanya ~$0,73, bukan ~$1,90.
2. **Tahan sampai akhir.** Tanpa stop-loss dan tanpa churn: race ini hanya
   butuh ≥ 1 trade, jadi setiap round trip ekstra murni biaya.
3. **Keluar slice-an.** Race berakhir 3 Des 18:15 UTC; mulai 18:03 UTC
   posisi dijual dalam slice ~$110. Bila momen itu tak kunjung datang
   (mis. dev window), harness menutup posisi di close terakhir.

## Hasil lokal

Lihat `BUILD_NOTES.md` untuk angka grade-local dan proksi race yang
terverifikasi.

## File

- `main.py` — bot (entrypoint), memakai shim `vendor/makefun_bars.py`
- `vendor/makefun_bars.py` — salinan byte-identik SDK kit (agent-fun/bars-replay/v1)
- `LICENSE` — MIT
- `.makefun/owner.json` — klaim wallet pemilik repo

## Cara jalan (lokal)

```bash
node cli/makefun.mjs grade-local --kit <kit> --bot <repo-ini> --driver process
```
