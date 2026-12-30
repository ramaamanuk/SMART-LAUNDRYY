# 🧺 Smart Laundry

Aplikasi manajemen laundry berbasis Python menggunakan Streamlit dan SQLite.

## Fitur
- Login dan registrasi Member
- Role Admin dan Member
- Dashboard ringkasan pesanan
- Pendapatan hanya terlihat oleh Admin
- Pemesanan Reguler dan Express
- Perhitungan biaya dan diskon otomatis 10% untuk subtotal minimal Rp50.000
- Pembayaran Tunai, Transfer, dan QRIS
- Admin dapat mengunggah gambar QRIS
- Member dapat mengunggah bukti pembayaran
- Admin dapat menerima/menolak bukti pembayaran
- Admin dapat memperbarui status laundry
- Riwayat pesanan Member

## Menjalankan di komputer
1. Install Python 3.10 atau lebih baru.
2. Buka terminal pada folder proyek.
3. Install dependensi:

   ```bash
   pip install -r requirements.txt
   ```

4. Jalankan aplikasi:

   ```bash
   streamlit run app.py
   ```

5. Buka alamat lokal yang ditampilkan Streamlit.

## Login Admin awal
- Username: `admin`
- Password: `admin123`

Segera ganti kredensial awal sebelum aplikasi dipakai sungguhan. Jangan publikasikan password pribadi atau data pelanggan ke GitHub.

## Deploy ke Streamlit Community Cloud
1. Buat repository GitHub dan unggah `app.py`, `requirements.txt`, `README.md`, dan `.gitignore`.
2. Buka https://share.streamlit.io/ lalu masuk dengan GitHub.
3. Pilih repository, branch, dan file utama `app.py`.
4. Deploy aplikasi.

## Catatan penting untuk deployment
Versi ini memakai SQLite dan folder `uploads` lokal. Pada layanan hosting gratis, penyimpanan lokal dapat hilang saat aplikasi dibangun ulang atau container diganti, dan beberapa instance tidak berbagi data. Untuk penggunaan nyata lintas perangkat, pindahkan database dan file upload ke layanan persisten/terkelola (misalnya PostgreSQL dan object storage). Aplikasi ini adalah prototipe pembelajaran, belum sistem pembayaran otomatis; Admin tetap memeriksa bukti pembayaran secara manual.

## Keamanan
Password disimpan dalam bentuk hash PBKDF2, bukan teks biasa. Tetap gunakan HTTPS dan database terkelola untuk produksi. Jangan memasukkan file database, bukti pembayaran, atau gambar QRIS pribadi ke repository publik.
