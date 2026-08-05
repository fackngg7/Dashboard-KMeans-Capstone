import numpy as np
from collections import defaultdict
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt
from io import BytesIO
import base64
from apps.clustering import utils


def generate_report_data(clustering_result):
    """
    Core function untuk menghasilkan seluruh data laporan
    yang dipakai oleh PDF, Excel, dan dashboard.
    """
    cluster_rows = (
        clustering_result.cluster_rows
        .all()
        .select_related('data_row')
    )

    k = clustering_result.nilai_k

    # =====================================================
    # 1. GROUPING DATA PER CLUSTER
    # =====================================================
    cluster_map = defaultdict(list)
    cluster_question_map = defaultdict(list)
    q15_map = defaultdict(list)  # Tambahan wadah untuk kalkulasi Q15 murni

    detail = []

    for row in cluster_rows:
        d = row.data_row

        q_values = [
            d.q1, d.q2, d.q3, d.q4, d.q5,
            d.q6, d.q7, d.q8, d.q9, d.q10,
            d.q11, d.q12, d.q13, d.q14, d.q15
        ]

        cluster_map[row.cluster_name].append(q_values)
        cluster_question_map[row.cluster_name].append(q_values)
        
        # Simpan nilai Q15 (indeks ke-14 dari array q_values) berdasarkan kategori klaster
        if d.q15 is not None:
            q15_map[row.cluster_name].append(float(d.q15))

        detail.append({
            "id": d.id,
            "cluster": row.cluster_name,
            "kategori": row.cluster_name,
            "score": round(float(np.mean(q_values[:14])), 2)
        })

    # =====================================================
    # 2. HITUNG RATA-RATA CLUSTER & HITUNG Q15 SUMMARY
    # =====================================================
    cluster_means = {}

    for kategori, data_list in cluster_map.items():

        # hanya gunakan Q1-Q14
        arr = np.array(data_list)[:, :14]

        cluster_means[kategori] = round(
            float(arr.mean()),
            2
        )

    # Hitung rata-rata Q15 murni per kategori klaster
    q15_summary = {}

    for kategori, q15_list in q15_map.items():
        if q15_list:
            q15_summary[kategori] = round(
                float(np.mean(q15_list)),
                2
            )
        else:
            q15_summary[kategori] = 0.0

    # =====================================================
    # 3. RANKING CLUSTER
    # =====================================================
    sorted_cluster_names = sorted(
        cluster_means,
        key=cluster_means.get,
        reverse=True
    )

    cluster_label_map = {}

    for idx, kategori in enumerate(sorted_cluster_names):
        cluster_label_map[kategori] = {
            "cluster_number": idx + 1,
            "mean": cluster_means[kategori],
            "size": len(cluster_map[kategori])
        }

    for item in detail:
        item["cluster"] = cluster_label_map[
            item["kategori"]
        ]["cluster_number"]

    # =====================================================
    # 4. DISTRIBUSI CLUSTER
    # =====================================================
    distribution = []

    total_data = sum(len(v) for v in cluster_map.values())

    for kategori in sorted_cluster_names:

        jumlah = len(cluster_map[kategori])

        distribution.append({
            "cluster_name": kategori,
            "cluster_number": cluster_label_map[kategori]["cluster_number"],
            "size": jumlah,
            "mean": cluster_label_map[kategori]["mean"],
            "percentage": round((jumlah / total_data) * 100, 2)
        })

    # =====================================================
    # 5. DYNAMIC ALL QUESTIONS PER CLUSTER
    # =====================================================
    q_names = [f"Q{i}" for i in range(1, 16)]
    
    indikator_map = {
        'Q1': 'Responsivitas', 'Q2': 'Responsivitas',
        'Q3': 'Ketepatan Waktu', 'Q7': 'Ketepatan Waktu', 'Q13': 'Ketepatan Waktu',
        'Q4': 'Kualitas Konsultasi', 'Q5': 'Kualitas Konsultasi', 'Q6': 'Kualitas Konsultasi', 'Q12': 'Kualitas Konsultasi',
        'Q8': 'Kompetensi', 'Q9': 'Kompetensi',
        'Q10': 'Komunikasi', 'Q11': 'Komunikasi',
        'Q14': 'Koordinasi', 'Q15': 'Kepuasan Umum'
    }

    # Hitung mean untuk setiap Q di semua cluster
    cluster_means_questions = {}
    for kategori in sorted_cluster_names:
        arr = np.array(cluster_question_map[kategori])
        cluster_means_questions[kategori] = arr.mean(axis=0)

    raw_top_questions = {}

    for kategori in sorted_cluster_names:

        raw_top_questions[kategori] = []

        for i, q in enumerate(q_names):

            # Q15 hanya dipakai sebagai validasi
            if q == "Q15":
                continue

            raw_top_questions[kategori].append({

                "pertanyaan": q,

                "nilai": round(
                    float(cluster_means_questions[kategori][i]),
                    2
                ),

                "indikator": indikator_map.get(q, "-")
            })

    # =====================================================
    # TOP QUESTIONS (SAMA DENGAN DASHBOARD)
    # =====================================================

    total_questions = len(q_names) - 1      # Q1-Q14

    base_count = total_questions // k
    remainder = total_questions % k

    cluster_feature_counts = {}

    for idx, kategori in enumerate(sorted_cluster_names):

        if idx < remainder:
            cluster_feature_counts[kategori] = base_count + 1
        else:
            cluster_feature_counts[kategori] = base_count

    used_questions = set()

    top_questions = {}

    for kategori in sorted_cluster_names:

        sorted_data = sorted(
            raw_top_questions[kategori],
            key=lambda x: x["nilai"],
            reverse=True
        )

        selected = []

        for item in sorted_data:

            if item["pertanyaan"] not in used_questions:

                selected.append(item)

                used_questions.add(item["pertanyaan"])

            if len(selected) >= cluster_feature_counts[kategori]:
                break

        top_questions[kategori] = {
            "kategori": kategori,
            "jumlah_fitur": len(selected),
            "data": selected
        }

    # =====================================================
    # 6. SUMMARY & EVALUATION (SINKRON DENGAN DASHBOARD)
    # =====================================================
    total_data = sum(len(v) for v in cluster_map.values())

    dominant_cluster = max(
        distribution,
        key=lambda x: x["size"]
    )

    summary = {
        "total_data": total_data,
        "k": k,
        "silhouette_score": float(clustering_result.silhouette_score),
        "dominant_cluster": dominant_cluster["cluster_name"],
        "dominant_size": dominant_cluster["size"],
        "dominant_percentage": round(
            (dominant_cluster["size"] / total_data) * 100,
            2
        ),
        "cluster_distribution": distribution
    }

    # =====================================================
    # DATA FITUR (MENGGUNAKAN PREPROCESSING DASHBOARD)
    # =====================================================

    df, scaler, encoder, preprocessing_info, _ = utils.preprocess_data(
        clustering_result.dataset
    )

    feature_columns = preprocessing_info["feature_columns"]

    df_pd = df.to_pandas()

    X = df_pd[feature_columns].to_numpy()

    evaluation = []

    if len(X) >= 3:

        max_k = min(6, len(X) - 1)

        for k_test in range(2, max_k + 1):

            model = KMeans(
                n_clusters=k_test,
                random_state=42,
                n_init=10
            )

            labels = model.fit_predict(X)

            try:
                sil = round(float(silhouette_score(X, labels)), 4)
            except Exception:
                sil = 0

            evaluation.append({
                "k": k_test,
                "sse": round(float(model.inertia_), 4),
                "silhouette": sil
            })

    plt.figure(figsize=(6,4))

    if evaluation:

        plt.plot(
            [e["k"] for e in evaluation],
            [e["sse"] for e in evaluation],
            marker="o"
        )

    else:

        plt.text(
            0.5,
            0.5,
            "Data tidak mencukupi",
            ha="center",
            va="center",
            fontsize=12
        )

    plt.xlabel("Jumlah Cluster (K)")
    plt.ylabel("SSE")
    plt.title("Elbow Method")

    buffer = BytesIO()

    plt.savefig(
        buffer,
        format="png",
        dpi=150,
        bbox_inches="tight"
    )

    buffer.seek(0)

    elbow_plot = base64.b64encode(
        buffer.getvalue()
    ).decode()

    plt.close()
    buffer.close()

    # =====================================================
    # CENTROID TABLE
    # =====================================================

    centroid_table = []

    feature_names = [
        "Q1","Q2","Q3","Q4","Q5",
        "Q6","Q7","Q8","Q9","Q10",
        "Q11","Q12","Q13","Q14"
    ]

    (
        cluster_labels,
        centroids,
        silhouette,
        inertia,
        pca_coords,
        kmeans,
        X
    ) = utils.perform_clustering(
        df_pd,
        k,
        feature_columns
    )

    for i, feature in enumerate(feature_names):

        centroid_table.append({
            "feature": feature,
            "values": [
                round(float(c[i]),2)
                for c in centroids
            ]
        })

    # =====================================================
    # PCA PLOT
    # =====================================================

    coords = pca_coords

    pca_model = PCA(n_components=2)
    pca_model.fit(X)

    centroid_pca = pca_model.transform(centroids)

    plt.figure(figsize=(7,5))

    # Plot data
    plt.scatter(
        coords[:,0],
        coords[:,1],
        c=cluster_labels,
        s=40,
        label="Data"
    )

    # Plot centroid
    plt.scatter(
        centroid_pca[:,0],
        centroid_pca[:,1],
        marker="X",
        s=220,
        c="red",
        label="Centroid"
    )

    plt.xlabel("PC1")
    plt.ylabel("PC2")
    plt.title("Visualisasi PCA")

    plt.legend()

    buffer = BytesIO()

    plt.savefig(
        buffer,
        format="png",
        dpi=150,
        bbox_inches="tight"
    )

    buffer.seek(0)

    pca_plot = base64.b64encode(
        buffer.getvalue()
    ).decode()

    buffer.close()
    plt.close()

    # =====================================================
    # 7. RETURN FINAL STRUCTURE
    # =====================================================
    return {
        "k": k,
        "cluster_label_map": cluster_label_map,
        "distribution": distribution,
        "top_questions": top_questions,
        "summary": summary,
        "detail": detail,
        "evaluation": evaluation,
        "q15_summary": q15_summary,
        "centroid_table": centroid_table,
        "pca_plot": pca_plot,
        "elbow_plot": elbow_plot
    }