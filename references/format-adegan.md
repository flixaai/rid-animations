# Format proyek.json & tipe adegan (Gaya Berita TV + Presenter Hijab)

```json
{
  "judul": "Judul Video Berita",
  "channel": "BLACKER JEMBER",
  "ukuran": [1920, 1080],
  "fps": 30,
  "vo": "input/vo.mp3",
  "musik": "auto",
  "vol_musik": 0.16,
  "bpm": 112,
  "sfx": true,
  "badge": "TERKINI",
  "ticker": "BLACKER JEMBER — MENYAJIKAN INFORMASI AKTUAL, CEPAT, DAN TERPERCAYA",
  "adegan": [ { ... }, { ... } ]
}
```

## Field umum (semua tipe)

| field | isi |
|---|---|
| `tipe` | `headline`, `berita`, `angka`, `daftar`, `kutipan`, `banding`, `ikon_grid`, `penutup` |
| `narasi` | **teks VO persis** yang diucapkan pada adegan ini (tanpa tag ElevenLabs). |
| `anchor` | `true` / `false` — tampilkan presenter wanita berhijab ber-lipsync (default `true` di mayoritas tipe; otomatis masuk kotak PiP jika ada `foto`/`video`). |
| `posisi` | `"kiri"` (default) / `"kanan"` — selang-seling sisi presenter antar adegan agar penonton tidak jenuh. |
| `ekspresi` | `serius` (default berita), `tegas`, `senyum`, `senang`, `kaget`, `mikir`, `sedih`. |
| `pose` | `siaran`, `tunjuk_samping`, `tunjuk_atas`, `mikir`, `lambai`, `diam`. |
| `headline` | (opsional) headline kuning/putih besar di bagian bawah layar (maks ±10 kata). |
| `sub_headline` | (opsional) label kecil merah di atas headline bawah, mis. `"SOROT"` / `"EKONOMI"`. |
| `badge` | (opsional) override badge kiri atas adegan ini (`"TERKINI"`, `"BREAKING"`, `"FAKTA"`, atau `null`). |
| `sumber` | (opsional) sumber berita di pojok kanan atas, mis. `"Reuters / BBC"`. |
| `foto` | (opsional) path gambar `.jpg/.png` (efek zoom/pan halus otomatis). |
| `sorot` | (opsional, jika pakai `foto`) lingkaran sorot merah: `{"x": 0.35, "y": 0.45, "r": 0.16}`. |
| `video` | (opsional) path klip `.mp4/.mov` (di-scale/crop & dibisukan otomatis di bawah VO). |
| `latar` | `berita` (default), `studio`, `merah`, `biru_gelap`, `abu_gelap`. |
| `mulai` | (opsional) paksa detik mulai adegan — untuk koreksi sinkron manual. |
| `durasi` | (opsional, hanya tanpa VO) lama adegan dalam detik. |

Teks mendukung `**kata**` = warna sorot kuning/putih dan `\n` = baris baru.

## Tipe adegan

### `headline` — pembuka / berita utama
```json
{"tipe":"headline","posisi":"kiri","ekspresi":"serius","pose":"siaran","kategori":"INTERNASIONAL","judul":"Harga Minyak Dunia Melonjak","subjudul":"Ringkasan perkembangan terbaru","ikon":"dunia","narasi":"..."}
```

### `berita` — adegan narasi utama (presenter + kartu infografis, atau foto/video + PiP presenter)
```json
{"tipe":"berita","posisi":"kanan","ekspresi":"tegas","pose":"tunjuk_samping","judul":"Fakta di Lapangan","ikon":"koran","teks":"Otoritas setempat mengerahkan tim investigasi ke **tiga wilayah terdampak**.","headline":"TIM INVESTIGASI DIKERAHKAN KE LOKASI","narasi":"..."}
```

### `angka` — sorotan data statistik / nominal / persentase
```json
{"tipe":"angka","posisi":"kiri","ekspresi":"kaget","judul":"KENAIKAN HARGA","angka":"5,2%","label":"kenaikan dalam tiga bulan terakhir","ikon":"grafik","narasi":"..."}
```

### `daftar` — kronologi, 5W+1H, atau 2–4 poin fakta
```json
{"tipe":"daftar","posisi":"kanan","pose":"tunjuk_atas","judul":"KRONOLOGI KEJADIAN","item":[{"ikon":"kalender","teks":"Laporan awal diterima pukul 08.00"},{"ikon":"lokasi","teks":"Petugas menutup area terdampak"},{"ikon":"palu_hukum","teks":"Penyelidikan resmi dimulai"}],"narasi":"..."}
```

### `kutipan` — pernyataan pejabat / narasumber
```json
{"tipe":"kutipan","posisi":"kiri","ekspresi":"tegas","teks":"Kami akan menindaklanjuti laporan ini secara transparan dan menyeluruh.","narasumber":"Juru Bicara Resmi","narasi":"..."}
```

### `banding` — sebelum vs sesudah / klaim vs fakta (default panel penuh `anchor: false`)
```json
{"tipe":"banding","judul":"PERBANDINGAN DATA","kiri":{"judul":"Kondisi Awal","ikon":"uang_naik","teks":"Tarif lama Rp10.000"},"kanan":{"judul":"Aturan Baru","ikon":"koin","teks":"Penyesuaian Rp12.500"},"narasi":"..."}
```

### `ikon_grid` — 2–4 pihak terlibat / faktor / dampak (default panel penuh `anchor: false`)
```json
{"tipe":"ikon_grid","judul":"SEKTOR TERDAMPAK","item":[{"ikon":"bbm","label":"Energi & BBM"},{"ikon":"troli","label":"Harga Pangan"},{"ikon":"toko","label":"Pelaku Usaha"}],"narasi":"..."}
```

### `penutup` — penutup siaran BLACKER JEMBER
```json
{"tipe":"penutup","posisi":"kiri","ekspresi":"senyum","pose":"lambai","teks":"Ikuti terus perkembangan berita terbaru.\nJangan lupa subscribe BLACKER JEMBER!","ikon":["megafon","dunia","koran"],"narasi":"..."}
```

## Daftar ikon (36 ikon)
`koin, celengan, tanaman, troli, kardus_turun, uang_naik, roti, bbm, susu, grafik, centang, dompet, rumah, lampu, jam, buku, tameng, bintang, hp, keranjang, seru, tanya, silang, orang, hati, kalender, toko, target, mikrofon, koran, dunia, gedung, palu_hukum, lokasi, kamera, megafon`