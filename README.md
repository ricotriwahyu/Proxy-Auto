# Proxy-Auto

[![Update proxies](https://github.com/ricotriwahyu/Proxy-Auto/actions/workflows/update.yml/badge.svg)](https://github.com/ricotriwahyu/Proxy-Auto/actions/workflows/update.yml)

GitHub Actions menggabungkan daftar dari 12 repositori publik **setiap jam pada menit ke-17**. Hasil terbaru disimpan di cabang `main`. Jadwal bisa terlambat saat antrean GitHub padat. Komputer lokal tidak perlu menyala.

## Unduh hasil

| File | Isi |
| --- | --- |
| [live.txt](proxies/live.txt) | `protokol://IP:port` dengan waktu cek dari penyedia maksimal 60 menit sebelum proses dijalankan. |
| [HTTP](proxies/http.txt) · [HTTPS](proxies/https.txt) · [SOCKS4](proxies/socks4.txt) · [SOCKS5](proxies/socks5.txt) | Isi `live.txt` per protokol dalam format `IP:port`. File kosong berarti tidak ada entri yang memenuhi syarat. |
| [checks.csv](proxies/checks.csv) | Waktu cek individual dalam UTC dan sumber setiap entri live. |
| [recent.txt](proxies/recent.txt) | Tambahan dari penyedia yang menyatakan melakukan validasi dan menerbitkan commit dalam 60 menit terakhir. Waktu commit bukan waktu cek individual. |
| [stats.json](proxies/stats.json) | Waktu pembuatan, jumlah unik, waktu publikasi bila tersedia, dan kegagalan per sumber. |
| [Actions](https://github.com/ricotriwahyu/Proxy-Auto/actions/workflows/update.yml) | Buka proses sukses terbaru, lalu unduh **Artifacts / proxies**. ZIP berisi semua hasil, termasuk `downloads/all.txt` untuk seluruh kandidat. Disimpan 3 hari. |

**Arti live:** ProxyScrape melaporkan `last_checked` untuk setiap alamat. Proyek ini membaca data tersebut tanpa menghubungi alamat proxy secara langsung. Kondisi bisa berubah setelah pengecekan. Bandingkan `checked_at` dengan waktu sekarang jika perlu batas umur ketat. HTTP yang mendukung CONNECT tetap berlabel HTTP, bukan HTTPS ke server proxy.

Jika tidak ada hasil cek individual yang cukup baru, proses gagal dan mempertahankan hasil sebelumnya. Lihat `generated_at` di `stats.json` untuk mengetahui umur hasil terakhir. Jika satu file sumber gagal, file lain tetap diproses. Entri dengan kredensial, alamat IPv4 nonpublik, protokol tidak dikenal, atau port tidak valid diabaikan. Duplikat dihitung berdasarkan protokol, IP, dan port.

## Sumber

- Waktu cek individual: [ProxyScrape](https://github.com/ProxyScrape/free-proxy-list).
- Daftar tervalidasi menurut penyedia, dengan waktu publikasi: [monosans](https://github.com/monosans/proxy-list), [IPLocate](https://github.com/iplocate/free-proxy-list), [Proxifly](https://github.com/proxifly/free-proxy-list), [OpenProxyList](https://github.com/roosterkid/openproxylist), [vakhov](https://github.com/vakhov/fresh-proxy-list).
- Kandidat tambahan: [TheSpeedX](https://github.com/TheSpeedX/PROXY-List), [ALIILAPRO](https://github.com/ALIILAPRO/Proxy), [mmpx12](https://github.com/mmpx12/proxy-list), [hookzof](https://github.com/hookzof/socks5_list), [hideip.me](https://github.com/zloi-user/hideip.me), [sunny9577](https://github.com/sunny9577/proxy-scraper).

## Jalankan manual

Di GitHub, pilih **Actions / Update proxies / Run workflow** pada `main`. Untuk menjalankan secara lokal, gunakan Python 3.11+ tanpa paket tambahan:

```sh
python -m unittest -v
python collect.py
```

Daftar sumber dan batas umur ada di `SOURCES` dan `MAX_AGE` dalam [collect.py](collect.py). Jadwal ada di [update.yml](.github/workflows/update.yml).
