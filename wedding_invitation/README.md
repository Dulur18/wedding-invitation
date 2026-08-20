# Wedding Invitation + Admin Backend

Fitur:
- Website undangan responsif
- Nama tamu via URL `/?to=Nama%20Tamu`
- Admin login
- Edit nama mempelai, tanggal, jam, lokasi, Google Maps, teks, rekening, WhatsApp
- Upload/ganti cover + 4 foto galeri
- RSVP tersimpan di SQLite
- Daftar dan hapus RSVP dari admin

## Jalankan di Windows

1. Install Python 3.
2. Buka Command Prompt di folder project.
3. Buat virtual environment:

   python -m venv .venv

4. Aktifkan:

   .venv\Scripts\activate

5. Install dependency:

   pip install -r requirements.txt

6. Set environment variable bila diperlukan, lalu jalankan:

   python app.py

7. Buka:
   - Website: http://127.0.0.1:5000
   - Admin: http://127.0.0.1:5000/admin/login

Default lokal:
- Username: admin
- Password: nikah123

Ganti password sebelum website dipublikasikan.

## Link undangan per tamu

Contoh:
http://127.0.0.1:5000/?to=Bapak%20Andi%20dan%20Keluarga

Setelah deploy, cukup ganti domainnya:
https://domain-anda.example/?to=Bapak%20Andi%20dan%20Keluarga

## Catatan deployment

Aplikasi menggunakan SQLite dan folder upload lokal. Untuk production yang dapat bertahan pada platform dengan filesystem sementara, gunakan persistent disk atau object storage (mis. S3/Cloudinary) untuk foto dan database managed untuk RSVP.

File `render.yaml` dan `Procfile` disediakan sebagai starting point deployment.
