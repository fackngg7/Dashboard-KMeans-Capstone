import json
from datetime import datetime, timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from apps.clustering.utils_new.constans import ATTRIBUTE_MAP
from apps.clustering.utils import (
    get_flexible_key,
    sort_cluster_key,
    format_feature_list,
    get_session_state,
    set_session_state,
    clean_for_session,
)

STATE_TTL_MINUTES = 120


@login_required
def interpretasi_view(request):

    # =====================================================
    # VALIDASI SESSION TAHAPAN SEBELUM INTERPRETASI
    # =====================================================

    preprocessing_state = get_session_state(
        request,
        'last_preprocessing_state',
        STATE_TTL_MINUTES
    )

    evaluation_state = get_session_state(
        request,
        'last_evaluation_state',
        STATE_TTL_MINUTES
    )

    clustering_result = get_session_state(
        request,
        'last_clustering_result',
        STATE_TTL_MINUTES
    )

    missing_steps = []

    if not preprocessing_state:
        missing_steps.append(
            'Dataset Preprocessing'
        )

    if not evaluation_state:
        missing_steps.append(
            'Penentuan Nilai K Optimal'
        )

    if not clustering_result:
        missing_steps.append(
            'Clustering K-Means'
        )

    # =====================================================
    # JIKA ADA TAHAPAN YANG BELUM DILAKUKAN / EXPIRED
    # =====================================================

    if missing_steps:

        context = {
            'blocked': True,
            'reason': 'missing_steps',
            'missing_steps': missing_steps,
            'show_results': False,
        }

        return render(
            request,
            'interpretasi/interpretasi.html',
            context
        )

    # =====================================================
    # VALIDASI DATASET HARUS SAMA
    # =====================================================

    preprocessing_dataset_id = preprocessing_state.get(
        'dataset_id'
    )

    evaluation_dataset_id = evaluation_state.get(
        'dataset_id'
    )

    clustering_dataset_id = clustering_result.get(
        'dataset_id'
    )

    dataset_ids = [
        preprocessing_dataset_id,
        evaluation_dataset_id,
        clustering_dataset_id
    ]

    if any(dataset_id is None for dataset_id in dataset_ids) or len(set(dataset_ids)) > 1:

        context = {
            'blocked': True,
            'reason': 'dataset_mismatch',
            'missing_steps': [],
            'show_results': False,
        }

        return render(
            request,
            'interpretasi/interpretasi.html',
            context
        )

    # =====================================================
    # AMBIL DATA DARI HASIL CLUSTERING TERAKHIR
    # =====================================================

    cluster_summary = clustering_result.get(
        'cluster_summary',
        {}
    ) or {}

    q15_summary = clustering_result.get(
        'q15_summary',
        {}
    ) or {}

    centroid_table = clustering_result.get(
        'centroid_table',
        []
    ) or []

    pca_plot = clustering_result.get(
        'pca_plot',
        request.session.get('pca_plot', None)
    )

    top_features = clustering_result.get(
        'top_features',
        request.session.get('top_features', {})
    ) or {}

    cluster_color_map = clustering_result.get(
        'cluster_color_map',
        {}
    ) or {}

    pc1_var = clustering_result.get(
        'pc1_var',
        request.session.get('pc1_var', 0)
    )

    pc2_var = clustering_result.get(
        'pc2_var',
        request.session.get('pc2_var', 0)
    )

    total_var = clustering_result.get(
        'total_var',
        request.session.get('total_var', 0)
    )

    clustering_k = clustering_result.get(
        'k',
        None
    )

    optimal_info = clustering_result.get(
        'optimal_info',
        {}
    ) or {}

    # =====================================================
    # LENGKAPI NAMA ATRIBUT PADA TOP FEATURES
    # =====================================================

    for cluster, obj in top_features.items():

        data_items = obj.get(
            'data',
            []
        )

        for item in data_items:

            kode = item.get(
                'pertanyaan',
                ''
            )

            item['nama_atribut'] = ATTRIBUTE_MAP.get(
                kode,
                kode
            )

    # =====================================================
    # COLOR MAP DINAMIS
    # =====================================================

    color_map = {
        'Sangat Tinggi': '#166534',
        'Tinggi': '#22c55e',
        'Cukup Tinggi': '#84cc16',
        'Sedang': '#facc15',
        'Cukup Rendah': '#fb923c',
        'Rendah': '#f97316',
        'Sangat Rendah': '#dc2626',
    }

    bg_map = {
        'Sangat Tinggi': '#dcfce7',
        'Tinggi': '#f0fdf4',
        'Cukup Tinggi': '#ecfccb',
        'Sedang': '#fef9c3',
        'Cukup Rendah': '#ffedd5',
        'Rendah': '#ffedd5',
        'Sangat Rendah': '#fee2e2',
    }

    text_map = {
        'Sangat Tinggi': '#14532d',
        'Tinggi': '#166534',
        'Cukup Tinggi': '#3f6212',
        'Sedang': '#713f12',
        'Cukup Rendah': '#9a3412',
        'Rendah': '#9a3412',
        'Sangat Rendah': '#991b1b',
    }

    # =====================================================
    # Q15 CARDS
    # =====================================================

    q15_cards = []

    for cluster, nilai in q15_summary.items():

        summary = get_flexible_key(
            cluster_summary,
            cluster,
            {}
        )

        kategori = summary.get(
            'Kategori',
            '-'
        )

        q15_cards.append({
            'cluster': cluster,
            'nilai': nilai,
            'kategori': kategori,
            'color': color_map.get(kategori, '#6b7280'),
            'bg': bg_map.get(kategori, '#f3f4f6'),
            'text': text_map.get(kategori, '#374151'),
        })

    # =====================================================
    # NARASI CLUSTER DAN CARD INTERPRETASI
    # =====================================================

    narasi_cluster = []
    cards_interpretasi = []

    sorted_cluster_ids = sorted(
        cluster_summary.keys(),
        key=sort_cluster_key
    )

    for cluster_id in sorted_cluster_ids:

        summary = cluster_summary[cluster_id]

        kategori = summary.get(
            'Kategori',
            '-'
        )

        jumlah = summary.get(
            'Jumlah Responden',
            0
        )

        persen = summary.get(
            'Persentase',
            0
        )

        skor = summary.get(
            'Rata-rata Skor',
            0
        )

        q15 = get_flexible_key(
            q15_summary,
            cluster_id,
            '-'
        )

        fitur_obj = get_flexible_key(
            top_features,
            cluster_id,
            {}
        )

        fitur_list = fitur_obj.get(
            'data',
            []
        ) if isinstance(fitur_obj, dict) else []

        fitur_nama = []

        for item in fitur_list[:3]:

            nama = item.get(
                'nama_atribut'
            )

            if not nama:

                kode = item.get(
                    'pertanyaan',
                    ''
                )

                nama = ATTRIBUTE_MAP.get(
                    kode,
                    kode
                )

            fitur_nama.append(
                nama
            )

        fitur_text = format_feature_list(
            fitur_nama
        )

        narasi = (
            f"Cluster {kategori} terdiri dari {jumlah} responden ({persen}%). "
            f"Cluster ini memiliki rata-rata skor {skor} dengan nilai kepuasan keseluruhan "
            f"(Q15) sebesar {q15}. Aspek yang paling dominan adalah {fitur_text}."
        )

        narasi_cluster.append(
            narasi
        )

        # =================================================
        # ICON DAN NARASI OTOMATIS
        # =================================================

        if kategori in [
            'Sangat Tinggi',
            'Tinggi',
            'Cukup Tinggi'
        ]:

            icon = 'check-circle-fill'

            narasi_otomatis = (
                f"Tingginya penilaian pada cluster ini menunjukkan bahwa aspek {fitur_text} "
                f"telah berlangsung dengan baik sehingga mampu meningkatkan kepuasan mahasiswa."
            )

        elif kategori in [
            'Rendah',
            'Cukup Rendah',
            'Sangat Rendah'
        ]:

            icon = 'exclamation-circle-fill'

            narasi_otomatis = (
                f"Rendahnya penilaian pada cluster ini menunjukkan bahwa aspek {fitur_text} "
                f"masih perlu ditingkatkan untuk meningkatkan kepuasan mahasiswa."
            )

        else:

            icon = 'dash-circle-fill'

            narasi_otomatis = (
                f"Cluster ini menunjukkan penilaian yang berada pada tingkat sedang. "
                f"Aspek yang paling menonjol adalah {fitur_text}."
            )

        border_color = color_map.get(
            kategori,
            '#6b7280'
        )

        alert_bg_color = bg_map.get(
            kategori,
            '#f3f4f6'
        )

        cards_interpretasi.append({
            'cluster': cluster_id,
            'kategori': kategori,
            'jumlah': jumlah,
            'persentase': persen,
            'skor': skor,
            'q15': q15,
            'fitur': fitur_text,
            'narasi': narasi_otomatis,
            'border_color': border_color,
            'icon': icon,
            'alert_bg_color': alert_bg_color,
        })

    # =====================================================
    # DATA LINE CHART CENTROID
    # =====================================================

    centroid_labels = [
        row.get(
            'feature',
            ''
        )
        for row in centroid_table
    ]

    centroid_chart = []

    if centroid_table:

        first_values = centroid_table[0].get(
            'values',
            []
        )

        cluster_count = len(
            first_values
        )

        cluster_names = []

        for cluster_id in sorted_cluster_ids:

            info = cluster_summary.get(
                cluster_id,
                {}
            )

            cluster_names.append(
                info.get(
                    'Kategori',
                    f'Cluster {cluster_id}'
                )
            )

        for idx in range(cluster_count):

            values = []

            for row in centroid_table:

                row_values = row.get(
                    'values',
                    []
                )

                values.append(
                    row_values[idx]
                    if idx < len(row_values)
                    else None
                )

            label = (
                cluster_names[idx]
                if idx < len(cluster_names)
                else f'Cluster {idx + 1}'
            )

            centroid_chart.append({
                'label': label,
                'data': values
            })

    # =====================================================
    # CONTEXT
    # =====================================================

    context = {
        'blocked': False,
        'show_results': True,

        'cluster_summary': cluster_summary,
        'q15_summary': q15_summary,
        'centroid_table': centroid_table,
        'pca_plot': pca_plot,
        'top_features': top_features,
        'narasi_cluster': narasi_cluster,
        'cards_interpretasi': cards_interpretasi,
        'cluster_color_map': cluster_color_map,
        'q15_cards': q15_cards,

        'pc1_var': pc1_var,
        'pc2_var': pc2_var,
        'total_var': total_var,

        'clustering_k': clustering_k,
        'optimal_info': optimal_info,

        'centroid_labels': json.dumps(centroid_labels),
        'centroid_chart': json.dumps(centroid_chart),
    }

    # =====================================================
    # SIMPAN STATE INTERPRETASI KE SESSION
    # =====================================================

    interpretasi_state = {
        'dataset_id': clustering_result.get('dataset_id'),
        'dataset_name': clustering_result.get('dataset_name'),
        'clustering_k': clustering_k,

        'cluster_summary': clean_for_session(cluster_summary),
        'q15_summary': clean_for_session(q15_summary),
        'centroid_table': clean_for_session(centroid_table),
        'pca_plot': pca_plot,
        'top_features': clean_for_session(top_features),
        'cluster_color_map': clean_for_session(cluster_color_map),

        'narasi_cluster': clean_for_session(narasi_cluster),
        'cards_interpretasi': clean_for_session(cards_interpretasi),
        'q15_cards': clean_for_session(q15_cards),

        'pc1_var': pc1_var,
        'pc2_var': pc2_var,
        'total_var': total_var,
    }

    set_session_state(
        request,
        'last_interpretasi_state',
        interpretasi_state
    )

    return render(
        request,
        'interpretasi/interpretasi.html',
        context
    )