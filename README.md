# Dashboard Analitik K-Means Clustering untuk Data Kuesioner Mahasiswa

Sistem dashboard lengkap untuk melakukan analisis clustering K-Means pada data kuesioner mahasiswa menggunakan Django, PostgreSQL, Bootstrap 5, Chart.js, Polars, dan Scikit-Learn.

## 📋 Fitur Utama

### 1. **Manajemen Dataset**
- Upload dataset CSV kuesioner mahasiswa
- Validasi kolom wajib (Jenis Kelamin, Angkatan, Q1-Q15)
- Preview dan detail dataset
- Pagination dan search

### 2. **Preprocessing Data**
- Handling missing values:
  - Q1-Q15: fill dengan median
  - Angkatan: fill dengan modus
  - Jenis Kelamin: fill dengan modus
- Label Encoding untuk kategorikal (Jenis Kelamin)
- StandardScaler untuk normalisasi fitur
- Visualisasi hasil preprocessing

### 3. **K-Means Clustering**
- Input nilai K (2-10)
- Clustering dengan Scikit-Learn
- Perhitungan Silhouette Score dan Inertia
- Visualisasi PCA 2D
- Statistik cluster (mean Q1-Q15, interpretasi)
- Simpan hasil ke database

### 4. **Evaluasi Clustering**
- Elbow Method (K=2 sampai 10)
- Grafik SSE/Inertia
- Silhouette Score per K
- Rekomendasi nilai K optimal

### 5. **Laporan**
- Export ke Excel (.xlsx)
- Export ke PDF
- Statistik cluster lengkap
- Kesimpulan otomatis

### 6. **Dashboard Visualisasi**
- Chart distribusi cluster (Pie Chart)
- Bar chart anggota per cluster
- Distribusi jenis kelamin (Doughnut Chart)
- Distribusi angkatan (Bar Chart)
- Statistik real-time

## 🛠️ Tech Stack

- **Backend**: Django 4.2.7
- **Database**: PostgreSQL
- **Frontend**: Bootstrap 5
- **Charts**: Chart.js
- **Data Processing**: Polars + Scikit-Learn
- **Export**: OpenPyXL (Excel), ReportLab (PDF)

## 📦 Instalasi dan Setup

### 1. Prerequisites

Pastikan sistem Anda telah terinstall:
- Python 3.10 atau lebih baru
- PostgreSQL 14 atau lebih baru
- pip (Python package manager)

### 2. Clone atau Download Project

```bash
cd /path/to/your/projects
# Extract file project_ta_dashboard
```

### 3. Buat Virtual Environment

```bash
cd project_ta_dashboard
python -m venv venv

# Aktivasi virtual environment
# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Setup PostgreSQL Database

Buka PostgreSQL dan buat database baru:

```sql
-- Login sebagai postgres user
psql -U postgres

-- Buat database
CREATE DATABASE db_ta_clustering;

-- Buat user (opsional, bisa gunakan user postgres)
CREATE USER ta_user WITH PASSWORD 'your_password';

-- Berikan privileges
GRANT ALL PRIVILEGES ON DATABASE db_ta_clustering TO ta_user;

-- Keluar
\q
```

### 6. Konfigurasi Database

Edit file `project_ta_dashboard/settings.py`, bagian DATABASES:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'db_ta_clustering',
        'USER': 'postgres',  # atau 'ta_user'
        'PASSWORD': 'your_password',  # ganti dengan password Anda
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 7. Jalankan Migrasi Database

```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. Buat Superuser

```bash
python manage.py createsuperuser

# Ikuti instruksi:
# Username: admin
# Email: admin@example.com (opsional)
# Password: (masukkan password Anda)
# Password confirmation: (ulangi password)
```

### 9. Collect Static Files (Opsional untuk Production)

```bash
python manage.py collectstatic --noinput
```

### 10. Jalankan Development Server

```bash
python manage.py runserver
```

Server akan berjalan di: **http://127.0.0.1:8000**

## 📝 Cara Menggunakan Sistem

### 1. Login

- Buka browser dan akses: `http://127.0.0.1:8000`
- Login dengan username dan password yang telah dibuat
- Anda akan diarahkan ke Dashboard Utama

### 2. Upload Dataset

1. Klik menu **Dataset** → **Upload Dataset**
2. Masukkan nama dataset (contoh: "Kuesioner Mahasiswa 2024")
3. Pilih file CSV (gunakan `sample_dataset.csv` yang disediakan)
4. Klik **Upload Dataset**

**Format CSV yang benar:**
```csv
Jenis Kelamin,Angkatan,Q1,Q2,Q3,Q4,Q5,Q6,Q7,Q8,Q9,Q10,Q11,Q12,Q13,Q14,Q15
Laki - Laki,2023,5,5,5,5,5,5,5,5,5,5,5,5,5,5,5
Perempuan,2023,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
```

### 3. Preprocessing Data

1. Klik menu **Preprocessing**
2. Pilih dataset yang telah diupload
3. Klik **Proses**
4. Sistem akan menampilkan:
   - Missing values sebelum & sesudah
   - Hasil encoding kategorikal
   - Preview data yang telah dipreprocess

### 4. Jalankan K-Means Clustering

1. Klik menu **Clustering**
2. Pilih dataset
3. Masukkan nilai K (contoh: 3)
4. Klik **Run Clustering**
5. Sistem akan menampilkan:
   - Silhouette Score dan Inertia
   - Statistik tiap cluster
   - Interpretasi cluster (Tinggi/Sedang/Rendah)
   - Visualisasi PCA 2D
   - Tabel hasil clustering

### 5. Evaluasi Clustering (Elbow Method)

1. Klik menu **Evaluasi**
2. Pilih dataset
3. Tentukan range K (contoh: K Min = 2, K Max = 10)
4. Klik **Evaluasi**
5. Sistem akan menampilkan:
   - Grafik Elbow Method (SSE vs K)
   - Grafik Silhouette Score vs K
   - Tabel nilai SSE dan Silhouette per K

### 6. Export Laporan

1. Klik menu **Laporan**
2. Pilih hasil clustering yang ingin diexport
3. Klik **Excel** untuk export ke .xlsx
4. Klik **PDF** untuk export ke .pdf

File akan otomatis terdownload.

## 📊 Struktur Database

### Model Dataset
- `nama_file`: Nama dataset
- `file_csv`: File CSV yang diupload
- `tanggal_upload`: Timestamp upload
- `jumlah_data`: Total baris data

### Model DataRow
- `dataset`: Foreign key ke Dataset
- `jenis_kelamin`: String (Laki - Laki / Perempuan)
- `angkatan`: Integer (2021, 2022, dll)
- `q1` sampai `q15`: Integer (nilai 1-5)

### Model ClusteringResult
- `dataset`: Foreign key ke Dataset
- `nilai_k`: Jumlah cluster
- `created_by`: User yang menjalankan
- `tanggal_proses`: Timestamp
- `silhouette_score`: Float
- `inertia_value`: Float

### Model ClusterRow
- `clustering_result`: Foreign key ke ClusteringResult
- `data_row`: Foreign key ke DataRow
- `cluster_label`: Integer (0, 1, 2, ...)

### Model ClusterCentroid
- `clustering_result`: Foreign key ke ClusteringResult
- `cluster_label`: Integer
- `centroid_json`: JSON string (mean features)

## 🎯 Interpretasi Hasil Clustering

Sistem secara otomatis memberikan interpretasi berdasarkan rata-rata jawaban Q1-Q15:

- **Tinggi**: Mean ≥ 4.0 (Responden sangat setuju/puas)
- **Sedang**: 3.0 ≤ Mean < 4.0 (Responden netral/cukup setuju)
- **Rendah**: Mean < 3.0 (Responden kurang setuju/tidak puas)

Interpretasi ini dapat disesuaikan dengan konteks penelitian Anda.

## 🔧 Troubleshooting

### Error: "No module named 'psycopg2'"
```bash
pip install psycopg2-binary
```

### Error: "Could not connect to database"
- Pastikan PostgreSQL service sudah berjalan
- Cek konfigurasi database di settings.py
- Pastikan database `db_ta_clustering` sudah dibuat

### Error: "Missing required columns"
- Pastikan file CSV memiliki kolom: Jenis Kelamin, Angkatan, Q1-Q15
- Cek format CSV (gunakan comma separator)
- Pastikan nama kolom persis sama (case-sensitive)

### Clustering Error
- Pastikan dataset sudah diupload dengan benar
- Cek apakah ada data yang cukup (minimal 3 baris untuk K=3)
- Pastikan nilai K tidak lebih besar dari jumlah data

## 📂 Struktur Project

```
project_ta_dashboard/
├── manage.py
├── requirements.txt
├── sample_dataset.csv
├── project_ta_dashboard/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── accounts/      # Login/Logout
│   ├── dashboard/     # Dashboard utama
│   ├── dataset/       # Manajemen dataset
│   ├── clustering/    # K-Means clustering
│   └── reports/       # Export laporan
├── templates/
│   ├── base.html
│   ├── accounts/
│   ├── dashboard/
│   ├── dataset/
│   ├── clustering/
│   └── reports/
├── static/
│   └── assets/
│       ├── css/
│       └── js/
└── media/
    └── datasets/      # Uploaded CSV files
```

## 📚 Referensi untuk Tugas Akhir

### Bab 4: Implementasi dan Pengujian

**4.1 Implementasi Dataset**
- Screenshot upload dataset
- Tabel statistik dataset
- Preview data

**4.2 Preprocessing Data**
- Flowchart preprocessing
- Tabel missing values
- Hasil encoding dan scaling

**4.3 Proses Clustering**
- Algoritma K-Means yang digunakan
- Parameter clustering (K, random_state, n_init)
- Hasil clustering per nilai K

**4.4 Evaluasi Model**
- Grafik Elbow Method
- Tabel Silhouette Score
- Analisis nilai K optimal

**4.5 Visualisasi Hasil**
- Screenshot dashboard
- Grafik PCA 2D
- Chart distribusi cluster

**4.6 Interpretasi Cluster**
- Tabel statistik cluster
- Karakteristik setiap cluster
- Kesimpulan clustering

## 👨‍💻 Developer

Project ini dibuat untuk keperluan Tugas Akhir dengan fitur-fitur production-ready.

## 📄 Lisensi

MIT License - Bebas digunakan untuk keperluan akademik dan komersial.

---

**Happy Clustering! 🎓📊**
