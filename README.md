# muse-safe-grid

Antrean tugas + klien API resmi Muse untuk **satu akun**, tanpa otomasi browser,
tanpa cookie sesi, tanpa pooling multi-akun. Versi aman dari ide "Muse MCP grid".

## Apa ini

`muse-safe-grid` adalah alat kecil (stdlib Python saja) untuk:

- Mengirim satu tugas teks ke **API resmi Muse** lewat HTTPS dengan API key
  dari environment variable.
- Mengantrekan tugas di file JSONL lokal (`data/queue.jsonl`) dengan status
  `pending` / `running` / `done` / `failed`.
- Menulis hasil ke file di dalam direktori kerja yang diizinkan, dengan guard
  path traversal.
- Mengekspos tiga tool MCP minimal lewat stdio JSON-RPC (`submit_task`,
  `task_status`, `list_tasks`) — tanpa dependensi MCP eksternal.
- Membatasi laju request dengan token bucket yang **menghormati** limit resmi
  (default konservatif: max 10 request/menit).

## Apa yang DIHAPUS vs muse2grid — dan kenapa

| Fitur muse2grid | Status di sini | Alasan |
|---|---|---|
| Impor cookie sesi `hatch_sess` | **Dihapus** | Cookie sesi = kredensial login penuh. Mengambil/menyimpannya melanggar ToS dan berisiko akun di-suspend. |
| Otomasi browser / CDP / headless Chrome | **Dihapus** | Otomasi UI tidak resmi; hanya jalur API resmi yang dipakai. |
| Pool multi-akun paralel (6–8 akun) | **Dihapus** | Pooling akun untuk mengakali kuota per akun. Satu akun saja. |
| Safe Quota Guard + keep-alive acak | **Dihapus** | Dirancang untuk menyebar pemakaian antar akun dan menjaga sesi tetap hidup — pengelakan limit. |
| Ekstensi browser / userscript | **Dihapus** | Izin `host_permissions: http://*/*` terlalu luas; tidak dibutuhkan. |
| Biner tray (`.exe`) | **Dihapus** | Biner tidak bisa diaudit dari sumber; tidak ada biner di repo ini. |
| API key dicetak ke stdout saat setup | **Dihapus** | Secret tidak pernah di-echo, di-log, atau ditulis ke file. |
| Cookie disimpan plaintext | **Dihapus** | Tidak ada cookie sama sekali; API key hanya dibaca dari env. |

Lihat juga `docs/THREAT_MODEL.md` dan `SECURITY.md`.

## Cara pakai

### 1. Konfigurasi (aman)

Jangan pernah menulis API key ke file di repo ini. Set di environment shell:

```bash
export MUSE_API_KEY="..."          # wajib, dari penyedia resmi Muse
export MUSE_API_BASE_URL="https://api.muse.ai/v1"   # opsional, default di bawah
```

> Catatan: `https://api.muse.ai/v1` adalah **placeholder** — ganti dengan base URL
> API resmi yang berlaku saat ini dari dokumentasi resmi Meta/Muse. Repo ini
> tidak meng-hardcode endpoint resmi apa pun selain placeholder yang jelas
> ditandai ini. Bila endpoint berubah, ubah env var, bukan kode.

Setup **tidak pernah** membuat file `.env` otomatis dan tidak pernah mencetak
API key.

### 2. Jalankan (tanpa install)

Python 3.10+, tanpa dependensi eksternal untuk inti:

```bash
python3 -m unittest discover -s tests -v   # jalankan test dulu
python3 cli.py submit "Tulis fungsi fib di Python" --out output/fib.py
python3 cli.py status <task-id>
python3 cli.py list
```

### 3. Server MCP (stdio, JSON-RPC)

```bash
python3 -m safe_grid.mcp_server
```

Protokol didokumentasikan di bawah. Tool yang tersedia:

- `submit_task` — `{prompt, out_path?}` → `{task_id, status}`
- `task_status` — `{task_id}` → `{task_id, status, result_path?, error?}`
- `list_tasks` — `{}` → `{tasks: [...]}`

Format JSON-RPC 2.0 standar: `{"jsonrpc":"2.0","id":1,"method":"tools/call",
"params":{"name":"submit_task","arguments":{"prompt":"..."}}}`.
Server membalas `{"jsonrpc":"2.0","id":1,"result":{...}}` atau
`{"jsonrpc":"2.0","id":1,"error":{"code":-32602,"message":"..."}}`.

## Rate limit

Token bucket default: **10 request/menit** (burst 10). Bisa diturunkan lewat
`MUSE_SAFE_GRID_RPM` (mis. `export MUSE_SAFE_GRID_RPM=5`). Nilai di atas 10
**ditolak** oleh kode (batas keras konservatif) — alat ini tidak boleh dipakai
untuk membanjiri API.

## Batasan

- Satu akun, satu antrean, satu worker. Tidak ada paralelisme antar akun.
- Tidak ada login browser, tidak ada cookie, tidak ada sesi web.
- Hasil tugas disimpan lokal; tidak ada pengiriman data ke pihak ketiga selain
  endpoint API resmi yang dikonfigurasi user.
- API key di environment masih berisiko bila shell history / proses lain
  membacanya — lihat `docs/THREAT_MODEL.md`.

## Lisensi

MIT — lihat `LICENSE`.
