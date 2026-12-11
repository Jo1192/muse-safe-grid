# Security Policy

## Melaporkan kerentanan

Kirim laporan ke pemilik repo (atau lewat issue GitHub privat bila repo
sudah di-push) dengan deskripsi, langkah reproduksi, dan dampak. Jangan
publikasikan PoC sebelum perbaikan dirilis. Target respons: 7 hari.

## Aturan secret (mengikat kontributor)

- API key HANYA dari environment variable `MUSE_API_KEY`. Jangan pernah
  menulisnya ke file, chat, issue, log, atau commit.
- Jangan pernah membuat file `.env` otomatis; bila user memakai `.env`
  manual, file itu tidak boleh di-commit (sudah di `.gitignore`).
- Jangan pernah mencetak secret ke stdout/stderr — termasuk di pesan error.
  Error API hanya menampilkan kode HTTP, bukan header/body request.
- Secret lain (bila ada) disimpan dengan mode file `600`.
- Jangan menambahkan dependensi yang mengunduh/menjalankan kode saat install,
  dan jangan menambahkan koneksi jaringan selain endpoint API resmi.

## Yang tidak akan pernah ditambahkan

Cookie sesi, otomasi browser/CDP, pooling multi-akun, quota guard,
keep-alive, ekstensi browser, userscript, biner, telemetri. Lihat
`docs/THREAT_MODEL.md`.
