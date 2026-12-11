# Threat Model — muse-safe-grid

## Tujuan

Alat ini hanya boleh melakukan SATU hal: mengirim tugas teks ke API resmi
Muse atas nama satu akun, dengan laju yang menghormati limit resmi, dan
menyimpan hasilnya secara lokal. Semua yang di luar itu sengaja tidak ada.

## Aset yang dilindungi

| Aset | Perlindungan |
|---|---|
| API key Muse (`MUSE_API_KEY`) | Hanya dari env var; tidak pernah ditulis ke file, tidak pernah di-log/dicetak, tidak pernah muncul di pesan error. |
| Akun Muse user | Satu akun saja; tidak ada pooling, tidak ada otomasi UI yang melanggar ToS. |
| File di disk | Tulis hanya di dalam direktori kerja; guard traversal + symlink; tolak `.env` / `*.key` / `*.pem`. |
| Kuota / reputasi API | Token bucket max 10 req/menit, batas keras di kode (tidak bisa dinaikkan via config). |

## Ancaman yang sengaja DITOLAK oleh desain

- **Pencurian/penggunaan cookie sesi (`hatch_sess`)** — tidak ada kode yang
  membaca, mengimpor, atau menyuntikkan cookie. Tidak ada browser/CDP.
- **Pooling multi-akun untuk mengakali kuota** — satu akun, satu antrean,
  satu worker sekuensial. Tidak ada quota guard / keep-alive.
- **Ekstensi browser / userscript / biner** — tidak ada; tidak ada izin
  `host_permissions` luas.
- **Exfiltrasi** — satu-satunya koneksi keluar adalah ke base URL API resmi
  yang dikonfigurasi user. Tanpa telemetri, tanpa update-check ke GitHub,
  tanpa analytics.
- **Secret di stdout / file** — setup tidak membuat `.env`, tidak men-generate
  lalu mencetak key. `.gitignore` menutupi `.env`, `data/`, `*.key`.

## Risiko sisa (diterima secara sadar)

1. **API key di environment.** Proses lain di mesin yang sama, shell history,
   atau dump proses bisa membaca env. Mitigasi: set env hanya di shell sesi
   berjalan (`export` interaktif, bukan di file), cabut key bila bocor, rotasi
   berkala. Jangan jalankan di mesin bersama yang tidak dipercaya.
2. **Base URL placeholder.** Default `https://api.muse.ai/v1` adalah placeholder
   — user wajib memverifikasi endpoint resmi yang berlaku dari dokumentasi
   Meta/Muse. Bila user salah isi, request gagal (aman) atau — bila diisi
   endpoint pihak ketiga — data terkirim ke pihak itu. Mitigasi: isi hanya
   dari dokumentasi resmi.
3. **Hasil API tidak tepercaya.** Output model bisa berisi instruksi berbahaya
   atau kode jahat. Repo ini hanya memverifikasi syntax Python/JSON, bukan
   keamanan semantik. Mitigasi: baca hasil sebelum menjalankan kode apa pun.
4. **File `data/queue.jsonl` berisi prompt user.** Bila prompt berisi data
   sensitif, file itu sensitif. Mitigasi: `data/` di-`.gitignore`; jangan
   commit, jangan bagikan.
