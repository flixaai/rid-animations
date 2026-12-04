# Format proyek.json & tipe adegan (Berita TV BLACKER + Presenter Hijab)

```json
{
  "judul": "Judul Video Berita",
  "channel": "BLACKER",
  "ukuran": [1920, 1080],
  "fps": 30,
  "vo": "input/vo.mp3",
  "musik": "auto",
  "vol_musik": 0.16,
  "bpm": 112,
  "sfx": true,
  "hijab": "auto",
  "latar": "auto",
  "badge": "TERKINI",
  "ticker": "BLACKER — MENYAJIKAN INFORMASI AKTUAL, CEPAT, DAN TERPERCAYA",
  "adegan": [ { ... }, { ... } ]
}
```

## Field umum (semua tipe)

| field | isi |
|---|---|
| `tipe` | `headline`, `berita`, `angka`, `daftar`, `kutipan`, `banding`, `ikon_grid`, `penutup` |
| `narasi` | **teks VO persis** yang diucapkan pada adegan ini (kosongkan jika `jeda_vo: true`). |
| `anchor` | `true` / `false` — presenter wanita berhijab ber-lipsync di meja berita (atau PiP di pojok saat ada foto/video). |
| `posisi` | `"kiri"` / `"kanan"` — selang-seling sisi presenter antar adegan agar dinamis. |
| `hijab` | (opsional) `"auto"` (acak per video), atau `hijau_emerald`, `hijau_sage`, `hijau_olive`, `maroon`, `milo`, `biru_slate`, `dusty_rose`, `ungu_plum`. |
| `ekspresi` | `serius` (default), `tegas`, `senyum`, `senang`, `kaget`, `mikir`, `sedih`. |
| `pose` | `siaran`, `tunjuk_samping`, `tunjuk_atas`, `mikir`, `lambai`, `diam`. |
| `headline` | (opsional) headline kuning/putih besar di bagian bawah layar (maks ±10 kata). Badge `TERKINI` muncul tepat di atasnya. |
| `sub_headline` | (opsional) ganti teks `"TERKINI"` di atas headline bawah (mis. `"SOROT"`, `"FAKTA"`). |
| `foto` | (opsional) path gambar `.jpg/.png`. Saat `foto` dipakai, kartu teks tengah otomatis disembunyikan agar foto tidak tertutup tulisan. |
| `gaya_foto` | `"auto"`, `"bingkai"` (latar blur 16:9), atau **`"utuh"`** (tanpa zoom sama sekali — wajib untuk screenshot teks medsos seperti Facebook agar nama akun & teks masuk penuh 100%). |
| `sorot` | (opsional, jika pakai `foto`) lingkaran sorot merah: `{"x": 0.35, "y": 0.45, "r": 0.16}`. |
| `video` | (opsional) path klip `.mp4/.mov`. Klip vertikal otomatis dibingkai di atas latar blur 16:9. |
| `jeda_vo` | `true` / `false` — jika `true` pada adegan `video`, **VO otomatis dijeda** tepat sebelum adegan ini, suara asli klip video diputar jelas (musik tetap lanjut pelan), lalu VO dilanjutkan tepat setelah video selesai. |
| `vol_video` | (opsional, default `1.0`) pengatur volume audio asli klip video saat `jeda_vo: true`. |
| `durasi` | (opsional) lama adegan dalam detik (atau membatasi panjang klip video bila ingin mengambil sekian detik pertama). |
| `ikon` | nama ikon bawaan (36 ikon) atau path gambar ikon kustom buatan per topik, mis. `"input/ikon_topik.png"`. |
| `latar` | `"auto"`, `berita`, `studio`, `hukum`, `ekonomi`, `internasional`, `viral`, `merah`, `abu_gelap`. |
| `mulai` | (opsional) paksa detik mulai adegan — untuk koreksi sinkron manual. |

**Catatan HUD:** Pojok kanan atas hanya menampilkan logo transparan **`BLACKER`** berkilau putih. Pojok kiri atas bersih; badge `TERKINI` tampil di bar bawah di atas headline. Tidak memakai teks `SUMBER`.

## Contoh adegan foto utuh (screenshot Facebook) & video dengan jeda VO

```json
{"tipe":"berita","foto":"input/fb_jokowi.jpg","gaya_foto":"utuh","posisi":"kiri","headline":"KLARIFIKASI RESMI DI MEDIA SOSIAL","narasi":"Dalam unggahannya di media sosial, ia membantah terlibat."}
```

```json
{"tipe":"berita","video":"input/jokowi_bicara.mp4","jeda_vo":true,"durasi":12,"headline":"PERNYATAAN LANGSUNG JOKO WIDODO","narasi":""}
```

## Daftar ikon bawaan (36 ikon)
`koin, celengan, tanaman, troli, kardus_turun, uang_naik, roti, bbm, susu, grafik, centang, dompet, rumah, lampu, jam, buku, tameng, bintang, hp, keranjang, seru, tanya, silang, orang, hati, kalender, toko, target, mikrofon, koran, dunia, gedung, palu_hukum, lokasi, kamera, megafon`