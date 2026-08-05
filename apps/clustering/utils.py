from datetime import datetime, timedelta
from django.utils import timezone
from matplotlib import transforms
from matplotlib.patches import Ellipse
import polars as pl
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
import json

from apps.clustering.utils_new.constans import (
    CLUSTER_FEATURES,
    VALIDATION_FEATURE
)

STATE_TTL_MINUTES = 120


def set_session_state(request, key, data):
    """
    Menyimpan state halaman ke session dengan waktu simpan.
    """

    data['saved_at'] = timezone.now().isoformat()

    request.session[key] = clean_for_session(data)
    request.session.modified = True


def is_state_expired(data, ttl_minutes=STATE_TTL_MINUTES):
    """
    Mengecek apakah state halaman sudah kedaluwarsa.
    """

    saved_at = data.get('saved_at')

    if not saved_at:
        return True

    try:
        saved_time = datetime.fromisoformat(saved_at)

        if timezone.is_naive(saved_time):
            saved_time = timezone.make_aware(
                saved_time,
                timezone.get_current_timezone()
            )

    except Exception:
        return True

    return timezone.now() - saved_time > timedelta(minutes=ttl_minutes)


def get_session_state(request, key, ttl_minutes=STATE_TTL_MINUTES):
    """
    Mengambil state dari session.
    Jika sudah kedaluwarsa, state akan dihapus.
    """

    data = request.session.get(key)

    if not data:
        return None

    if is_state_expired(data, ttl_minutes):
        request.session.pop(key, None)
        request.session.modified = True
        return None

    return data

def preprocess_data(dataset):
    """
    Preprocess dataset:
    - Handling missing values pada Q1-Q15
    - Feature selection Q1-Q14 untuk clustering
    - Q15 sebagai fitur validasi
    - Standardization hanya pada Q1-Q14

    Returns:
    df, scaler, encoder, preprocessing_info
    """

    from apps.dataset.models import DataRow

    # Get all data raws
    data_rows = DataRow.objects.filter(dataset=dataset)

    cluster_columns = [f"Q{i}" for i in range(1, 15)]
    validation_column = "Q15"

    data_list = []

    for row in data_rows:
        data_list.append({
            'id': row.id,

            # Metadata responden, tidak digunakan untuk clustering
            'jenis kelamin': row.jenis_kelamin,
            'Angkatan': row.angkatan,

            # Atribut kuesioner
            'Q1': row.q1,
            'Q2': row.q2,
            'Q3': row.q3,
            'Q4': row.q4,
            'Q5': row.q5,
            'Q6': row.q6,
            'Q7': row.q7,
            'Q8': row.q8,
            'Q9': row.q9,
            'Q10': row.q10,
            'Q11': row.q11,
            'Q12': row.q12,
            'Q13': row.q13,
            'Q14': row.q14,
            'Q15': row.q15,
        })

    df = pl.DataFrame(data_list)

    # ==============================
    # MISSING VALUE BEFORE
    # ==============================
    missing_before = {}

    for col in df.columns:
        null_count = df[col].null_count()

        if null_count > 0:
            missing_before[col] = null_count

    # ==============================
    # HANDLE MISSING VALUE Q1-Q15
    # ==============================
    q_columns = [f'Q{i}' for i in range(1, 16)]

    for col in q_columns:
        if df[col].null_count() > 0:
            median_val = df[col].median()
            df = df.with_columns(
                pl.col(col).fill_null(median_val)
            )

    # Metadata tetap disimpan, tetapi tidak dipakai analisis
    if df['Angkatan'].null_count() > 0:
        mode_val = df['Angkatan'].mode()[0]
        df = df.with_columns(
            pl.col('Angkatan').fill_null(mode_val)
        )

    if df['jenis kelamin'].null_count() > 0:
        mode_val = df['jenis kelamin'].mode()[0]
        df = df.with_columns(
            pl.col('jenis kelamin').fill_null(mode_val)
        )

    # ==============================
    # MISSING VALUE AFTER
    # ==============================
    missing_after = {}

    for col in df.columns:
        null_count = df[col].null_count()

        if null_count > 0:
            missing_after[col] = null_count

    # ==============================
    # FEATURE SELECTION
    # ==============================
    cluster_columns = [f"Q{i}" for i in range(1, 15)]
    validation_column = "Q15"

    # ==============================
    # STANDARDIZATION
    # ==============================
    from sklearn.preprocessing import StandardScaler

    scaler = StandardScaler()

    X = df.select(cluster_columns).to_numpy()
    X_scaled = scaler.fit_transform(X)

    for i, col in enumerate(cluster_columns):
        df = df.with_columns(
            pl.Series(f"{col}_scaled", X_scaled[:, i])
        )

    # ==============================
    # FINAL OUTPUT (AMAN)
    # ==============================
    preprocessed_data = df.select(
        cluster_columns + [validation_column, "id"]
    ).to_dicts()

    preprocessing_info = {
    'missing_before': missing_before,
    'missing_after': missing_after,
    'total_data': len(df),

    'feature_columns': cluster_columns,
    'validation_column': validation_column,

    'metadata_columns': ['jenis kelamin', 'Angkatan'],

    'preprocessing_steps': [
        'Seleksi Q1-Q14',
        'Q15 sebagai validasi',
        'Missing value median',
        'Standardisasi Q1-Q14'
    ],
}

    return df, scaler, None, preprocessing_info, preprocessed_data


def perform_clustering(df, k, feature_columns):
    """
    Perform K-Means clustering
    Returns: cluster_labels, centroids, silhouette, inertia, pca_coords
    """
    X = df[feature_columns].to_numpy()
    
    X = df[feature_columns].to_numpy()

    kmeans = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=10
    )

    cluster_labels = kmeans.fit_predict(X)
    
    # Calculate metrics
    silhouette = silhouette_score(X, cluster_labels)
    inertia = kmeans.inertia_
    
    # Get centroids
    centroids = kmeans.cluster_centers_
    
    # PCA for visualization
    pca = PCA(n_components=2, random_state=42)
    pca_coords = pca.fit_transform(X)
    
    return cluster_labels, centroids, silhouette, inertia, pca_coords, kmeans, X


def calculate_cluster_statistics(df, cluster_labels, feature_columns):
    df = df.copy()
    df['Cluster'] = cluster_labels

    stats = {}

    for cluster in sorted(df['Cluster'].unique()):
        cluster_data = df[df['Cluster'] == cluster]

        stats[cluster] = {
            'count': len(cluster_data),
            'overall_mean': cluster_data[feature_columns].mean().mean(),
            'interpretation': 'Tinggi' if cluster_data[feature_columns].mean().mean() >= 4 else 'Sedang'
        }

    return stats


def evaluate_clustering(df, feature_columns, k_range):

    sse_values = []
    silhouette_values = []

    k_values = list(range(k_range[0], k_range[1] + 1))

    for k in k_values:

        # gunakan function clustering utama
        cluster_labels, centroids, silhouette, inertia, pca_coords, kmeans, X = perform_clustering(
            df,
            k,
            feature_columns
        )

        # simpan inertia
        sse_values.append(
            round(float(inertia), 2)
        )

        # simpan silhouette
        silhouette_values.append(
            round(float(silhouette), 4)
        )

    return {
        'k_values': k_values,
        'sse_values': sse_values,
        'silhouette_values': silhouette_values,
    }

def get_auto_k_range(total_data):
    """
    Menentukan batas pengujian K secara otomatis.
    User tidak perlu input K minimum dan K maximum.
    """

    if total_data < 3:
        raise ValueError(
            "Jumlah data terlalu sedikit untuk proses penentuan nilai K."
        )

    k_min = 2

    # Batas atas internal dibuat dinamis berdasarkan jumlah data
    # namun tetap dibatasi agar proses tidak terlalu berat.
    k_max = int(np.sqrt(total_data))

    if k_max < 5:
        k_max = 5

    if k_max > 15:
        k_max = 15

    k_max = min(k_max, total_data - 1)

    return k_min, k_max


def detect_elbow_k(k_values, sse_values):
    """
    Deteksi titik siku Elbow secara otomatis
    menggunakan metode jarak maksimum terhadap garis awal-akhir.
    """

    if len(k_values) <= 2:
        return k_values[0]

    x = np.array(k_values, dtype=float)
    y = np.array(sse_values, dtype=float)

    # Normalisasi agar skala K dan SSE seimbang
    x_norm = (x - x.min()) / (x.max() - x.min())

    if y.max() == y.min():
        return k_values[0]

    y_norm = (y - y.min()) / (y.max() - y.min())

    points = np.column_stack((x_norm, y_norm))

    first_point = points[0]
    last_point = points[-1]

    line_vector = last_point - first_point
    line_length = np.linalg.norm(line_vector)

    if line_length == 0:
        return k_values[0]

    distances = []

    for point in points:
        distance = abs(
            line_vector[0] * (first_point[1] - point[1])
            - (first_point[0] - point[0]) * line_vector[1]
        ) / line_length

        distances.append(distance)

    elbow_index = int(np.argmax(distances))

    return k_values[elbow_index]


def get_candidate_k_values(k_values, elbow_k):
    """
    Mengambil kandidat K di sekitar titik siku.
    Contoh:
    elbow_k = 3
    kandidat = 2, 3, 4
    """

    k_values = list(k_values)

    min_k = min(k_values)
    max_k = max(k_values)

    start_k = max(min_k, elbow_k - 1)
    end_k = min(max_k, elbow_k + 1)

    candidates = [
        k for k in k_values
        if start_k <= k <= end_k
    ]

    # Pastikan kandidat minimal 3 nilai jika memungkinkan
    while len(candidates) < 3:

        if candidates[-1] < max_k:
            candidates.append(candidates[-1] + 1)

        elif candidates[0] > min_k:
            candidates.insert(0, candidates[0] - 1)

        else:
            break

    return candidates

def generate_cluster_label_mapping(centroids):
    """
    Menentukan label Rendah/Sedang/Tinggi
    berdasarkan urutan nilai centroid
    """
    centroid_scores = centroids.mean(axis=1)
    sorted_indices = np.argsort(centroid_scores)

    cluster_names = ['Rendah', 'Sedang', 'Tinggi']

    return {
        int(sorted_indices[i]): cluster_names[i]
        for i in range(len(sorted_indices))
    }


def confidence_ellipse(
    x,
    y,
    ax,
    n_std=2.0,
    facecolor='none',
    **kwargs
):

    if len(x) < 2:
        return

    cov = np.cov(x, y)

    vals, vecs = np.linalg.eigh(cov)

    order = vals.argsort()[::-1]

    vals = vals[order]
    vecs = vecs[:, order]

    theta = np.degrees(
        np.arctan2(
            *vecs[:,0][::-1]
        )
    )

    width = 2 * n_std * np.sqrt(vals[0])
    height = 2 * n_std * np.sqrt(vals[1])

    ellipse = Ellipse(
        (np.mean(x), np.mean(y)),
        width,
        height,
        angle=theta,
        facecolor=facecolor,
        **kwargs
    )

    ax.add_patch(ellipse)

def auto_label_clusters(df, cluster_labels, feature_columns):

    df_result = df.copy()

    # =========================================
    # SIMPAN CLUSTER ASLI DARI K-MEANS
    # =========================================
    df_result['Cluster_Asli'] = cluster_labels

    # =========================================
    # HITUNG SKOR RATA-RATA PER RESPONDEN
    # Menggunakan nilai asli Q1-Q14, bukan scaled
    # =========================================
    df_result['Skor_Rata_Rata'] = (
        df_result[feature_columns]
        .mean(axis=1)
    )

    # =========================================
    # HITUNG RATA-RATA SKOR TIAP CLUSTER
    # Cluster dengan skor tertinggi akan diberi label tertinggi
    # =========================================
    cluster_means = (
        df_result
        .groupby('Cluster_Asli')['Skor_Rata_Rata']
        .mean()
        .sort_values(ascending=False)
    )

    k = len(cluster_means)

    # =========================================
    # LABEL DINAMIS BERDASARKAN JUMLAH K
    # =========================================
    label_templates = {

        2: [
            'Tinggi',
            'Sedang'
        ],

        3: [
            'Tinggi',
            'Sedang',
            'Rendah'
        ],

        4: [
            'Sangat Tinggi',
            'Tinggi',
            'Sedang',
            'Rendah'
        ],

        5: [
            'Sangat Tinggi',
            'Tinggi',
            'Sedang',
            'Rendah',
            'Sangat Rendah'
        ],

        6: [
            'Sangat Tinggi',
            'Tinggi',
            'Cukup Tinggi',
            'Sedang',
            'Rendah',
            'Sangat Rendah'
        ],

        7: [
            'Sangat Tinggi',
            'Tinggi',
            'Cukup Tinggi',
            'Sedang',
            'Cukup Rendah',
            'Rendah',
            'Sangat Rendah'
        ],
    }

    # Jika K lebih dari 7, gunakan label netral berbasis peringkat
    labels = label_templates.get(
        k,
        [
            f'Cluster {i + 1} - Peringkat {i + 1}'
            for i in range(k)
        ]
    )

    # =========================================
    # WARNA DINAMIS BERDASARKAN LABEL
    # =========================================
    color_palette = {

        'Sangat Tinggi': '#166534',
        'Tinggi': '#22c55e',
        'Cukup Tinggi': '#84cc16',

        'Sedang': '#facc15',

        'Cukup Rendah': '#fb923c',
        'Rendah': '#f97316',
        'Sangat Rendah': '#dc2626',
    }

    fallback_colors = [
        '#166534',
        '#15803d',
        '#22c55e',
        '#84cc16',
        '#facc15',
        '#fb923c',
        '#f97316',
        '#ef4444',
        '#dc2626',
        '#991b1b',
        '#6b7280',
    ]

    cluster_label_map = {}
    cluster_number_map = {}
    cluster_color_map = {}

    summary_data = {}

    # =========================================
    # ASSIGN LABEL BERDASARKAN URUTAN SKOR
    # =========================================
    for i, (cluster_id, mean_score) in enumerate(cluster_means.items()):

        label = labels[i]

        cluster_label_map[cluster_id] = label

        cluster_number = i + 1

        cluster_number_map[cluster_id] = cluster_number

        color = color_palette.get(
            label,
            fallback_colors[i % len(fallback_colors)]
        )

        cluster_color_map[label] = color

        jumlah_responden = int(
            df_result[
                df_result['Cluster_Asli'] == cluster_id
            ].shape[0]
        )

        summary_data[cluster_number] = {
            'Kategori': label,
            'Rata-rata Skor': round(mean_score, 2),
            'Jumlah Responden': jumlah_responden,
            'Persentase': round(
                (jumlah_responden / len(df_result)) * 100,
                2
            )
        }

    # =========================================
    # MAP HASIL LABEL KE DATAFRAME
    # =========================================
    df_result['Kategori_Kinerja'] = (
        df_result['Cluster_Asli']
        .map(cluster_label_map)
    )

    df_result['Cluster'] = (
        df_result['Cluster_Asli']
        .map(cluster_number_map)
    )

    df_result['Warna'] = (
        df_result['Kategori_Kinerja']
        .map(cluster_color_map)
    )

    return (
        df_result,
        cluster_label_map,
        cluster_color_map,
        summary_data
    )

def clean_for_session(obj):
    """
    Membersihkan data agar aman disimpan ke session Django.
    Mengubah numpy int/float menjadi tipe Python biasa.
    """

    if isinstance(obj, dict):
        return {
            str(k): clean_for_session(v)
            for k, v in obj.items()
        }

    if isinstance(obj, list):
        return [
            clean_for_session(v)
            for v in obj
        ]

    if isinstance(obj, tuple):
        return [
            clean_for_session(v)
            for v in obj
        ]

    if isinstance(obj, np.integer):
        return int(obj)

    if isinstance(obj, np.floating):
        return float(obj)

    return obj

def get_top_questions_unique(df, cluster_labels, feature_columns, top_n=5):
    """
    Mengambil top N pertanyaan per cluster TANPA overlap antar cluster
    Return:
        {
            cluster_id: [(Q, nilai), ...]
        }
    """

    # Convert ke pandas biar gampang (karena groupby lebih fleksibel)
    if not isinstance(df, pd.DataFrame):
        df_pd = df.to_pandas()
    else:
        df_pd = df.copy()

    df_pd['Cluster'] = cluster_labels

    # Hitung rata-rata tiap cluster
    cluster_summary = df_pd.groupby('Cluster')[feature_columns].mean()

    used_questions = set()
    result = {}

    # Iterasi cluster berurutan
    for cluster in sorted(cluster_summary.index):
        sorted_q = cluster_summary.loc[cluster].sort_values(ascending=False)

        selected = []

        for q, val in sorted_q.items():
            if q not in used_questions:
                selected.append((q, round(val, 2)))
                used_questions.add(q)

            if len(selected) == top_n:
                break

        # Handle jika kurang dari top_n (edge case)
        if len(selected) < top_n:
            for q, val in sorted_q.items():
                if (q, round(val, 2)) not in selected:
                    selected.append((q, round(val, 2)))

                if len(selected) == top_n:
                    break

        result[int(cluster)] = selected

    return result

def get_flexible_key(data, key, default=None):
    """
    Helper untuk mengambil data dari dictionary yang key-nya
    bisa berbentuk string atau integer.
    """
    if key in data:
        return data[key]

    str_key = str(key)
    if str_key in data:
        return data[str_key]

    try:
        int_key = int(key)
        if int_key in data:
            return data[int_key]
    except (ValueError, TypeError):
        pass

    return default


def format_feature_list(items):
    """
    Mengubah list fitur menjadi teks yang rapi.
    Contoh: ['A', 'B', 'C'] -> A, B dan C
    """
    items = [item for item in items if item]

    if not items:
        return 'atribut dominan'

    if len(items) == 1:
        return items[0]

    return ', '.join(items[:-1]) + ' dan ' + items[-1]


def sort_cluster_key(key):
    """
    Mengurutkan key cluster agar Cluster 1, 2, 3 tampil berurutan.
    """
    try:
        return (0, int(key))
    except (ValueError, TypeError):
        return (1, str(key))
