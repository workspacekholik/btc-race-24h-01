# BUILD NOTES — SliceHold-24h (btc-race-24h-20261201-1800)

## Ringkasan
Bot Python (stdlib saja) untuk bounty BTC race 24 jam. Strategi: beli drift
multi-jam dalam slice $100, tahan sampai akhir, keluar slice-an menjelang
akhir race. **Bukan** trend-following cepat — semua sinyal cepat diuji di
race 4 jam dan rugi setelah biaya dihitung persis (lihat RESEARCH.md di
`~/workspace/makefun/btc-race-24h-dev/`). Churn DIHAPUS total: race ini
hanya butuh ≥ 1 trade, jadi setiap round trip ekstra murni biaya.

## Fakta pasar (dev window 1.440 bar, 30 Nov 18:00 UTC – 1 Des 18:00 UTC)
- BTC $58.778 → $60.463 (+2,867%); return 1 menit std 7,25 bps,
  autokorelasi lag-1 +0,123; bar datar 145/1.440 (10%); volume null.
- Plafon buy-and-hold ≈ +$26 bersih (estimasi riset); buy-and-hold grade-local
  tidak diukur ulang di sini — angka grade-local bot ini (+$28,39) sudah di
  atas estimasi itu karena entry slice terisi di open bar-bar awal reli.
- Max DD buy-and-hold di dev: 1,94% (jauh di bawah batas 25%).

## Verifikasi waktu exit (JANGAN hardcode tanpa cek — sudah dicek)
- `competition.yaml`, final: `starts_at: 2026-12-02T18:15:00Z`,
  `ends_at: 2026-12-03T18:15:00Z` (= 1796321700000 ms).
- `RACE_EXIT_MS = 1796320980000` = 2026-12-03T18:03:00Z, 12 menit sebelum
  race berakhir. `EXIT_MIN_SEQ = 200` (penjaga tambahan; di race, exit
  terpicu di bar ~1.428).
- Catatan dataset: `dataset_sha256` fase dev di API (93c3a2c8…) BERBEDA
  dengan kit (387db2ef… di `dataset/cut.json`) — grade-local memeriksa
  sha kit sendiri dan LOLOS (lihat bawah).

## Strategi final (main.py, ditulis fresh dalam 2 pesan tulis terpisah)
1. Entry: 10 × $100, satu per bar mulai bar 0, digerakkan oleh state akun
   (cash/posisi) supaya slice yang tertolak diulang bar berikut.
2. Hold: tanpa stop-loss, tanpa churn, tanpa rebalancing — sengaja kosong.
3. Exit: bila waktu bar ≥ RACE_EXIT_MS dan seq ≥ 200, jual sisa posisi
   dalam slice ~$110 (maks 10, satu per bar). Bila momen itu tidak datang
   (dev window), harness menutup posisi di close terakhir (flatten).
4. max_slippage_bps = 200 untuk semua order. Tanpa network/jam/random/file
   di luar repo; semua perbandingan integer → deterministik.

## Angka verifikasi — grade-local (driver process, kit 24 jam)
| Run | Net PnL | Trade | Max DD | Fees | action_log_sha256 |
| --- | --- | --- | --- | --- | --- |
| 1 | **+$28,394939** | 10 | 1,939% | $0,811523 | `09b75f11f420b3f292ae653774c8e88581a5e7066176f82d6699abc87662547f` |
| 2 | **+$28,394939** | 10 | 1,939% | $0,811523 | identik dengan run 1 |

- `L1 regrade: reproduced byte for byte`; guardrails met; 0 rejected.
- Dev gate lolos nyaman: PnL > $0 (butuh > $0). Di dev, exit waktu tidak
  terpicu (posisi ditutup flatten) — 10 trade = 10 entry slice.
- `result_sha256` run 1 = run 2 = `4f320323d98da82d5e549f23cfa1b8675362e5baa21508113b0bf19c21933a18`
  (catatan grade-local: nilai ini memang tidak akan sama dengan server
  karena versi Node grader berbeda — bukan masalah bot).

## Angka verifikasi — proksi race (replay.py, model fill eksak)
Replay.py DIVERIFIKASI ULANG lawan SDK kit 24 jam: replay dev tanpa geser
waktu = **+$28,39 / 10 trade / DD 1,94% / fees $0,81 — identik dengan
grade-local**. Tiga jendela 1.440 bar, timestamp digeser ke jendela race
(2 Des 18:15 UTC – 3 Des 18:15 UTC) sehingga trigger exit terpicu:

| Proksi | Drift | Net PnL | Trade | Max DD | Fees | Guardrail |
| --- | --- | --- | --- | --- | --- | --- |
| NAIK (dev apa adanya) | +2,867% | **+$31,70** | 19 | 1,94% | $0,81 | OK |
| TURUN (dev dibalik) | −2,787% | **−$33,92** | 18 | 5,81% | $0,79 | OK |
| DATAR (dev di-detrend) | +0,000% | **+$3,17** | 19 | 2,34% | $0,80 | OK |

- Semua proksi: ≥ 1 trade dan DD ≤ 25% → guardrail lolos.
- 19 trade di race = 10 entry + 9 exit (TURUN 18 karena satu slice exit
  terakhir digabung saat di bawah minimum notional — perilaku yang
  diinginkan, 0 rejected di semua proksi).
- Kesimpulan sama seperti race 4 jam: hasil race = coin flip arah drift
  24 jam; bot memastikan drift (bila naik) tertangkap dengan biaya
  minimum (~$0,81). Bila drift turun, bot rugi sebesar drift — diterima,
  karena stop-loss/filter tren sudah terbukti merugikan lewat whipsaw.

## Optimasi: TIDAK DILAKUKAN (plateau, sesuai aturan berhenti)
- Tidak ada sweep varian dijalankan. Alasan: (1) riset 4 jam sudah
  menguji ~100 varian dan perbaikan maksimalnya +$0,25 — jauh di bawah
  ambang $2; (2) bot ini sudah di +$28,39 dev, di atas plafon
  buy-and-hold yang diestimasi riset (+$26); (3) satu-satunya kandidat
  yang belum diuji (timing exit) sudah ditolak di sweep 4 jam (exit
  lebih lambat kehilangan slice / gagal guardrail). Mengulang sweep
  hanya membakar compute untuk noise.

## File
- `main.py` — bot (entrypoint), memakai shim `vendor/makefun_bars.py`
- `vendor/makefun_bars.py` — salinan byte-identik SDK kit 24 jam
  (md5 `63e556fe812169a71979343005df8f5f`, sama dengan `sdk/makefun_bars.py`)
- `LICENSE` — MIT
- `README.md` — 3 badge live make.fun untuk slug ini
- `.makefun/owner.json` — klaim wallet pemilik repo
- `BUILD_NOTES.md` — file ini

## Status
- BELUM di-push ke GitHub, BELUM di-submit (sesuai tugas). Siap untuk
  push/bundle/submit oleh parent sebelum tenggat 3 Des 01.00 WIB.
