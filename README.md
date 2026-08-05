# Penerapan Algoritma K-Means untuk Analisis Kinerja Tim Capstone Project Berdasarkan Hasil Kuesioner Mahasiswa

Repository ini merupakan source code Tugas Akhir yang berjudul:

> **Penerapan Algoritma K-Means untuk Analisis Kinerja Tim Capstone Project Berdasarkan Hasil Kuesioner Mahasiswa pada Program Studi D3 Teknik Informatika Politeknik Negeri Samarinda**

Sistem dikembangkan menggunakan **Django Framework** sebagai dashboard analitik berbasis web untuk membantu proses evaluasi kinerja Tim Capstone Project berdasarkan hasil kuesioner mahasiswa. Analisis dilakukan menggunakan algoritma **K-Means Clustering** dengan penentuan jumlah cluster menggunakan **Elbow Method** dan **Silhouette Score**.

---

# Fitur Sistem

Sistem memiliki beberapa fitur utama, yaitu:

- Login pengguna
- Upload dataset kuesioner mahasiswa (.xlsx)
- Preprocessing data
- Penentuan nilai K optimal menggunakan Elbow Method dan Silhouette Score
- Proses clustering menggunakan algoritma K-Means
- Visualisasi hasil clustering
- Visualisasi PCA 2 Dimensi
- Interpretasi hasil clustering
- Riwayat proses clustering
- Export laporan ke PDF
- Export laporan ke Excel

---

# Login User
# Username : admin
# Password : admin123

---

# Teknologi yang Digunakan

- Python 3
- Django Framework
- PostgreSQL
- Bootstrap 5
- Chart.js
- Scikit-Learn
- Polars
- NumPy
- Pandas
- Matplotlib

---

# Struktur Repository

```
KMeansDashboardTA
│
├── apps/
│   ├── accounts/
│   ├── clustering/
│   ├── dashboard/
│   ├── dataset/
│   ├── interpretasi/
│   └── reports/
│
├── project_ta_dashboard/
│
├── static/
│
├── templates/
│
├── Data Kuesioner Mahasiswa D3 TI Angkatan 2023.xlsx
│
├── database_setup.sql
│
├── requirements.txt
│
└── README.md
```

---

# Dataset

Dataset penelitian merupakan data primer berupa hasil kuesioner mahasiswa Program Studi D3 Teknik Informatika Politeknik Negeri Samarinda Tahun Akademik 2025/2026.

Dataset terdiri dari:

- Metadata responden
  - Jenis Kelamin
  - Angkatan

- Variabel penelitian
  - Q1–Q14 sebagai atribut pembentuk cluster
  - Q15 sebagai atribut validasi kepuasan keseluruhan

Jumlah responden sebanyak **85 mahasiswa**.

---

# Instalasi

## 1. Clone Repository

```bash
git clone https://github.com/fackngg7/Dashboard-KMeans-Capstone.git

```

Masuk ke folder project

```bash
cd KMeansDashboardTA
```

---

## 2. Buat Virtual Environment

Windows

```bash
python -m venv env
env\Scripts\activate
```

---

## 3. Install Dependency

```bash
pip install -r requirements.txt
```

---

## 4. Import Database PostgreSQL

Buat database PostgreSQL kemudian jalankan file

```
database_setup.sql
```

atau lakukan migration

```bash
python manage.py migrate
```

---

## 5. Jalankan Server

```bash
python manage.py runserver
```

Akses aplikasi melalui

```
http://127.0.0.1:8000
```

---

# Login

Versi repository ini masih menggunakan fitur autentikasi (Login).

Silakan login menggunakan akun yang telah dibuat melalui perintah:

```bash
python manage.py createsuperuser
```

Kemudian masukkan username dan password sesuai akun yang dibuat.

---

# Alur Sistem

1. Login
2. Upload Dataset
3. Preprocessing Data
4. Penentuan Nilai K Optimal
5. Clustering K-Means
6. Interpretasi Hasil
7. Export Laporan

---

# Implementasi Algoritma

Tahapan analisis pada sistem meliputi:

- Upload dataset
- Seleksi atribut
- Preprocessing data
- Penentuan nilai K menggunakan Elbow Method
- Evaluasi menggunakan Silhouette Score
- Clustering menggunakan algoritma K-Means
- Visualisasi PCA
- Interpretasi hasil clustering
- Export laporan

---

# Hasil Penelitian

Berdasarkan hasil penelitian diperoleh:

- Jumlah responden : **85 mahasiswa**
- Nilai K optimal : **2**
- Silhouette Score : **0.3853**

Hasil clustering menghasilkan:

| Cluster | Kategori | Jumlah |
|----------|----------|--------|
| Cluster 1 | Tinggi | 44 |
| Cluster 2 | Sedang | 41 |

---

# Repository

Repository ini dibuat sebagai bagian dari penyelesaian Tugas Akhir pada Program Studi D3 Teknik Informatika Politeknik Negeri Samarinda.

---

# Penulis

**William Facry**

Program Studi D3 Teknik Informatika

Politeknik Negeri Samarinda

---

# Lisensi

Repository ini digunakan untuk keperluan akademik sebagai implementasi penelitian Tugas Akhir.
