# LKS Cloud Computing 2027 — Marathon Module 15 (5 Hours / 500 Pts)
## NusantaraEdu Cloud: High-Availability IaaS (EC2 ASG + EFS + RDS MySQL) & GitHub Actions SSM Auto-Deploy

Modul simulasi resmi **Infrastructure as a Service (IaaS)** & **GitHub CI/CD** berstandar LKS Nasional dengan skenario **Portal Ujian & Learning Management System (LMS)**.

---

### 🎨 UI/UX Website Baru yang Berbeda (`src/lms_app/templates/index.html`)
Dirancang dengan gaya **Nordic-Sage & Forest-Teal Bento Dashboard** (Sidebar navigasi vertikal hijau hutan `#0D3B36`, kartu Bento putih bersih, aksen amber `#D97706`):
- Menampilkan **EC2 Instance Hostname** pengeksekusi request (buktikan *Load Balancing* antar instance ASG cukup dengan refresh halaman!).
- **Upload File ke Shared Amazon EFS**: File yang diupload lewat satu instance EC2 otomatis langsung muncul dan bisa didownload di semua instance EC2 lain dalam Auto Scaling Group.
- **Live Gradebook Ledger (Amazon RDS MySQL)**: Menyimpan nilai ujian mahasiswa ke RDS MySQL (dilengkapi fallback SQLite lokal untuk pengujian offline).

---

### 📂 Struktur Direktori di Drive `D:\`
- `MODUL_SOAL_LKS_2027_IAAS_NUSANTARAEDU.pdf` — Dokumen Soal Resmi (Full English, 500 Poin).
- `architecture_diagram.png` — Diagram Arsitektur 5-Layer (1800x1150 PNG).
- `.github/workflows/deploy.yml` — GitHub Actions CI/CD (PyTest -> Zip -> S3 Upload -> AWS SSM Rolling Restart).
- `scripts/userdata.sh` — Bootstrap EC2 Launch Template (mount EFS, tarik release S3, jalankan Gunicorn systemd).
- `sql/nusantaraedu_schema.sql` — Skema DDL MySQL untuk Amazon RDS.
- `src/lms_app/` — Aplikasi web Full-Stack **NusantaraEdu Cloud**.
