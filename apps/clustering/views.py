from urllib import request
from matplotlib.patches import Ellipse
import matplotlib.transforms as transforms
from PIL.ImageColor import colormap
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from collections import Counter
from seaborn import color_palette
from sklearn.decomposition import PCA
import base64
from io import BytesIO
import matplotlib
from apps import dataset
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import polars as pl
import io, base64
import json
from django.urls import reverse
from django.utils.html import format_html
from apps.dataset.models import Dataset, DataRow
from apps.clustering.utils import confidence_ellipse, get_session_state, is_state_expired, set_session_state
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from datetime import datetime, timedelta
from django.utils import timezone
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import matplotlib.cm as cm
import matplotlib.colors as mcolors
from sklearn.metrics import silhouette_samples
from .models import ClusteringResult, ClusterRow, ClusterCentroid
from .forms import PreprocessingForm, ClusteringForm, EvaluationForm
from . import utils
from apps.clustering import utils
from apps.clustering.utils_new.constans import (
    ATTRIBUTE_MAP,
    INDICATOR_MAP,
)

# ================= PREPROCESSING =================
@login_required
def preprocessing_view(request):

    if request.method == 'POST':

        form = PreprocessingForm(request.POST)

        if form.is_valid():

            dataset = form.cleaned_data['dataset']

            try:
                # ================= PREPROCESSING DATA =================
                df, scaler, encoder, preprocessing_info, _ = utils.preprocess_data(
                    dataset
                )

                cluster_columns = preprocessing_info['feature_columns']
                validation_column = preprocessing_info['validation_column']

                preprocessed_data = df.select(
                    cluster_columns + [validation_column, "id"]
                ).to_dicts()

                context = {
                    'form': form,
                    'dataset': dataset,
                    'selected_dataset': dataset,
                    'preprocessing_info': preprocessing_info,
                    'preprocessed_data': preprocessed_data,
                    'show_results': True,
                }

                # =====================================================
                # SIMPAN STATE PREPROCESSING KE SESSION
                # =====================================================

                preprocessing_state = {
                    'dataset_id': dataset.id,
                    'dataset_name': dataset.nama_file if hasattr(dataset, 'nama_file') else str(dataset),
                    'preprocessing_info': utils.clean_for_session(preprocessing_info),
                    'preprocessed_data': utils.clean_for_session(preprocessed_data),
                    'show_results': True,
                }

                set_session_state(
                    request,
                    'last_preprocessing_state',
                    preprocessing_state
                )

                messages.success(
                    request,
                    'Preprocessing berhasil!'
                )

                return render(
                    request,
                    'clustering/preprocessing.html',
                    context
                )

            except Exception as e:

                messages.error(
                    request,
                    f'Error preprocessing: {str(e)}'
                )

    else:

        # =====================================================
        # TAMPILKAN ULANG HASIL PREPROCESSING TERAKHIR
        # =====================================================

        last_preprocessing_state = get_session_state(
            request,
            'last_preprocessing_state'
        )

        if last_preprocessing_state:

            dataset_id = last_preprocessing_state.get(
                'dataset_id'
            )

            form = PreprocessingForm(
                initial={
                    'dataset': dataset_id
                }
            )

            try:
                dataset = Dataset.objects.get(
                    id=dataset_id
                )

            except Dataset.DoesNotExist:
                dataset = None

            context = {
                'form': form,
                'dataset': dataset,
                'selected_dataset': dataset,
                'preprocessing_info': last_preprocessing_state.get('preprocessing_info'),
                'preprocessed_data': last_preprocessing_state.get('preprocessed_data'),
                'show_results': True,
            }

            return render(
                request,
                'clustering/preprocessing.html',
                context
            )

        form = PreprocessingForm()

    return render(
        request,
        'clustering/preprocessing.html',
        {
            'form': form
        }
    )


# ================= CLUSTERING =================
@login_required
def clustering_view(request):
    if request.method == 'POST':
        form = ClusteringForm(request.POST)

        if form.is_valid():
            dataset = form.cleaned_data['dataset']

            # =====================================================
            # AMBIL K OPTIMAL DARI HASIL PENENTUAN NILAI K
            # =====================================================

            optimal_k_results = request.session.get(
                'optimal_k_results',
                {}
            )

            optimal_info = optimal_k_results.get(
                str(dataset.id)
            )

            if optimal_info and is_state_expired(optimal_info):

                optimal_k_results.pop(
                    str(dataset.id),
                    None
                )

                request.session['optimal_k_results'] = optimal_k_results
                request.session.modified = True

                optimal_info = None

            if not optimal_info:
                messages.warning(
                    request,
                    format_html(
                        'Dataset <strong>{}</strong> belum memiliki hasil Penentuan Nilai K Optimal. '
                        'Silakan jalankan <a href="{}">Penentuan Nilai K Optimal</a> terlebih dahulu.',
                        dataset.nama_file,
                        '/clustering/evaluation/'
                    )
                )

                return render(
                    request,
                    'clustering/clustering.html',
                    {
                        'form': form,
                        'selected_dataset': dataset,
                        'optimal_info': None,
                        'show_results': False,
                    }
                )

            k = int(optimal_info['best_k'])
            optimal_best_score = optimal_info.get('best_score')
            optimal_elbow_k = optimal_info.get('elbow_k')
            optimal_candidate_k_values = optimal_info.get('candidate_k_values', [])

            # =====================================================
            # TOMBOL GUNAKAN K OPTIMAL
            # Belum menjalankan clustering
            # =====================================================
            if 'use_optimal_k' in request.POST:

                messages.success(
                    request,
                    format_html(
                        'Nilai K optimal = <strong>{}</strong> untuk dataset <strong>{}</strong> ini berhasil diambil.',
                        k,
                        dataset.nama_file
                    )
                )

                # =====================================================
                # SIMPAN STATE K OPTIMAL DI HALAMAN CLUSTERING
                # =====================================================

                clustering_state = {
                    'dataset_id': dataset.id,
                    'optimal_info': utils.clean_for_session(optimal_info),
                    'k': int(k),
                    'optimal_best_score': optimal_best_score,
                    'optimal_elbow_k': optimal_elbow_k,
                    'optimal_candidate_k_values': optimal_candidate_k_values,
                }

                set_session_state(
                    request,
                    'last_clustering_state',
                    clustering_state
                )

                return render(
                    request,
                    'clustering/clustering.html',
                    {
                        'form': form,
                        'selected_dataset': dataset,
                        'optimal_info': optimal_info,
                        'k': k,
                        'optimal_best_score': optimal_best_score,
                        'optimal_elbow_k': optimal_elbow_k,
                        'optimal_candidate_k_values': optimal_candidate_k_values,
                        'show_results': False,
                    }
                )

            # =====================================================
            # TOMBOL PROSES CLUSTERING
            # Baru bagian ini menjalankan K-Means
            # =====================================================
            if 'run_clustering' not in request.POST:

                messages.warning(
                    request,
                    'Silakan klik tombol Proses Clustering untuk menjalankan K-Means.'
                )

                return render(
                    request,
                    'clustering/clustering.html',
                    {
                        'form': form,
                        'selected_dataset': dataset,
                        'optimal_info': optimal_info,
                        'k': k,
                        'optimal_best_score': optimal_best_score,
                        'optimal_elbow_k': optimal_elbow_k,
                        'optimal_candidate_k_values': optimal_candidate_k_values,
                        'show_results': False,
                    }
                )

            try:
                # 1. PREPROCESSING
                df, scaler, encoder, preprocessing_info, preprocessed_data = utils.preprocess_data(dataset)
                feature_columns = preprocessing_info['feature_columns']

                # convert ke pandas 
                df_pd = df.to_pandas()

                # =====================================================
                # VALIDASI NILAI K
                # =====================================================
                if k < 2:
                    raise ValueError(
                        'Nilai K tidak valid. Nilai K minimal adalah 2.'
                    )

                if k >= len(df_pd):
                    raise ValueError(
                        'Nilai K tidak boleh lebih besar atau sama dengan jumlah data.'
                    )

                # 2. CLUSTERING
                cluster_labels, centroids, silhouette, inertia, pca_coords, kmeans, X = utils.perform_clustering(
                    df_pd, k, feature_columns
                )

                # 3. AUTO LABEL 
                df_result, labels_map, cluster_color_map, cluster_summary = utils.auto_label_clusters(
                    df_pd,
                    cluster_labels,
                    feature_columns
                )

                total_responden = len(df_result)

                for cluster_id, data in cluster_summary.items():

                    jumlah = data['Jumlah Responden']

                    data['Persentase'] = round(
                        (jumlah / total_responden) * 100,
                        2
                    )

                # Q15 Variabel Validasi
                q15_summary = (
                    df_result
                    .groupby('Cluster')['Q15']
                    .mean()
                    .round(2)
                    .to_dict()
                )

                # =====================================================
                # URUTAN CLUSTER BERDASARKAN HASIL LABELING
                # =====================================================

                ordered_cluster_ids = []

                for summary_cluster, values in cluster_summary.items():

                    kategori = values['Kategori']

                    for original_id, label in labels_map.items():

                        if label == kategori:
                            ordered_cluster_ids.append(original_id)
                            break               

                df_result['Cluster'] = df_result['Cluster'].astype(int)
                question_columns = [col for col in feature_columns if col.startswith('Q')]
                
                # =====================================================
                # TOP FITUR DINAMIS BERDASARKAN K
                # =====================================================

                total_questions = len(question_columns)

                base_count = total_questions // k
                remainder = total_questions % k

                cluster_list = sorted([
                    int(c)
                    for c in df_result['Cluster'].unique()
                ])

                cluster_feature_counts = {}

                for idx, cluster in enumerate(cluster_list):

                    if idx < remainder:
                        cluster_feature_counts[cluster] = base_count + 1
                    else:
                        cluster_feature_counts[cluster] = base_count

                # =====================================================
                # AMBIL FITUR UNIK TIAP CLUSTER
                # =====================================================
                top_features = {}

                used_questions = set()

                for cluster in sorted(df_result['Cluster'].unique()):

                    cluster = int(cluster)

                    cluster_data = df_result[
                        df_result['Cluster'] == cluster
                    ]

                    mean_values = {}

                    for q in question_columns:
                        mean_values[q] = float(cluster_data[q].mean())

                    sorted_questions = sorted(
                        mean_values.items(),
                        key=lambda x: x[1],
                        reverse=True
                    )

                    jumlah_ambil = int(cluster_feature_counts[cluster])

                    selected = []

                    for q, val in sorted_questions:

                        if q not in used_questions:

                            selected.append((
                                q,
                                round(float(val), 2)
                            ))

                            used_questions.add(q)

                        if len(selected) >= jumlah_ambil:
                            break

                    top_features[int(cluster)] = selected

                # =====================================================
                # INDIKATOR MAP
                # =====================================================
                
                indikator_map = INDICATOR_MAP

                # =====================================================
                # TOP FEATURES + LABEL
                # =====================================================
                top_features_with_label = {}

                for cluster, items in top_features.items():

                    new_items = []

                    for q, val in items:

                        indikator = indikator_map.get(
                            q,
                            'TIDAK ADA'
                        )

                        new_items.append({
                            'pertanyaan': q,
                            'nilai': val,
                            'indikator': indikator
                        })

                    kategori_cluster = df_result[
                        df_result['Cluster'] == cluster
                    ]['Kategori_Kinerja'].iloc[0]

                    top_features_with_label[cluster] = {
                        'kategori': kategori_cluster,
                        'jumlah_fitur': len(new_items),
                        'data': new_items
                    }
                    
                # 4. STATISTIK
                cluster_stats = utils.calculate_cluster_statistics(
                    df_pd,
                    cluster_labels,
                    feature_columns
                )

                # 5. SIMPAN DATABASE
                clustering_result = ClusteringResult.objects.create(
                    dataset=dataset,
                    nilai_k=k,
                    created_by=request.user,
                    silhouette_score=round(float(silhouette), 4),
                    inertia_value=inertia
                )

                data_ids = df_pd['id'].tolist()
                data_rows = DataRow.objects.in_bulk(data_ids)

                for i, (data_id, label) in enumerate(zip(data_ids, cluster_labels)):
                    ClusterRow.objects.create(
                        clustering_result=clustering_result,
                        data_row=data_rows[data_id],
                        cluster_label=int(label),
                        cluster_name=df_result.iloc[i]['Kategori_Kinerja']
                    )

                # =====================================================
                # 6. SIMPAN CENTROID KE DATABASE
                # =====================================================

                centroids_original = centroids.copy()

                for original_cluster_id in ordered_cluster_ids:

                    centroid_dict = {
                        col: round(float(centroids_original[original_cluster_id][i]), 2)
                        for i, col in enumerate(feature_columns)
                    }

                    centroid = ClusterCentroid.objects.create(
                        clustering_result=clustering_result,
                        cluster_label=original_cluster_id
                    )

                    centroid.set_centroid_data(centroid_dict)
                    centroid.save()

                # =====================================================
                # DATA UNTUK TABEL CENTROID
                # =====================================================

                centroid_table = []

                for i, feature in enumerate(feature_columns):

                    cluster_values = []

                    for original_cluster_id in ordered_cluster_ids:
                        cluster_values.append(
                            round(float(centroids_original[original_cluster_id][i]), 2)
                        )

                    centroid_table.append({
                        'feature': f"{feature} - {ATTRIBUTE_MAP.get(feature, feature)}",
                        'values': cluster_values
                    })

                # =====================================================
                # PCA VISUAL MODERN & ACADEMIC
                # =====================================================

                plt.figure(figsize=(11, 7))

                # PCA
                pca = PCA(
                    n_components=2,
                    random_state=42
                )

                X_pca = pca.fit_transform(X)

                # Transform centroid ke ruang PCA
                centroids_pca = pca.transform(centroids)

                # =====================================================
                # COLOR PALETTE
                # =====================================================

                color_palette = {
                    'Sangat Tinggi': '#166534',
                    'Tinggi': '#22c55e',
                    'Cukup Tinggi': '#84cc16',

                    'Sedang': '#facc15',

                    'Cukup Rendah': '#fb923c',
                    'Rendah': '#f97316',
                    'Sangat Rendah': '#dc2626',
                }

                legend_elements = []

                # =====================================================
                # SCATTER DATA CLUSTER
                # =====================================================

                for display_idx, original_cluster_id in enumerate(
                    ordered_cluster_ids,
                    start=1
                ):

                    kategori = labels_map.get(
                        original_cluster_id,
                        f'Cluster {display_idx}'
                    )

                    color = color_palette.get(
                        kategori,
                        '#6b7280'
                    )

                    mask = cluster_labels == original_cluster_id

                    jumlah_data = int(mask.sum())

                    plt.scatter(
                        X_pca[mask, 0],
                        X_pca[mask, 1],
                        s=70,
                        alpha=0.65,
                        c=color,
                        edgecolors='white',
                        linewidths=0.8,
                        zorder=3
                    )

                    confidence_ellipse(
                        X_pca[mask, 0],
                        X_pca[mask, 1],
                        plt.gca(),
                        n_std=1.5,
                        edgecolor=color,
                        facecolor=color,
                        alpha=0.10,
                        linewidth=2
                    )

                    legend_elements.append(
                        Line2D(
                            [0],
                            [0],
                            marker='o',
                            color='w',
                            label=(
                                f'Cluster {display_idx} - '
                                f'{kategori} ({jumlah_data} data)'
                            ),
                            markerfacecolor=color,
                            markeredgecolor='white',
                            markersize=10
                        )
                    )

                # =====================================================
                # CENTROID
                # =====================================================

                for display_idx, original_cluster_id in enumerate(
                    ordered_cluster_ids,
                    start=1
                ):

                    kategori = labels_map.get(
                        original_cluster_id,
                        f'Cluster {display_idx}'
                    )

                    color = color_palette.get(
                        kategori,
                        '#6b7280'
                    )

                    x = centroids_pca[
                        original_cluster_id,
                        0
                    ]

                    y = centroids_pca[
                        original_cluster_id,
                        1
                    ]

                    # Lingkaran centroid
                    plt.scatter(
                        x,
                        y,
                        marker='o',
                        s=500,
                        c=color,
                        edgecolors='white',
                        linewidths=3,
                        zorder=10
                    )

                    # Label C1, C2, dst
                    plt.text(
                        x,
                        y,
                        f'C{display_idx}',
                        fontsize=11,
                        fontweight='bold',
                        color='white',
                        ha='center',
                        va='center',
                        zorder=11
                    )

                    # Nama kategori
                    plt.annotate(
                        kategori,
                        xy=(x, y),
                        xytext=(0, -28),
                        textcoords='offset points',
                        fontsize=9,
                        fontweight='bold',
                        color='#111827',
                        ha='center',
                        va='center',
                        zorder=11,
                        bbox=dict(
                            boxstyle='round,pad=0.25',
                            facecolor='white',
                            edgecolor='#d1d5db',
                            linewidth=1,
                            alpha=0.95
                        )
                    )

                # =====================================================
                # LEGEND CENTROID
                # =====================================================

                legend_elements.append(
                    Line2D(
                        [0],
                        [0],
                        marker='o',
                        color='w',
                        label='Centroid Cluster',
                        markerfacecolor='#111827',
                        markeredgecolor='white',
                        markeredgewidth=2,
                        markersize=12
                    )
                )

                # =====================================================
                # GARIS SUMBU PCA
                # =====================================================

                plt.axhline(
                    y=0,
                    color='gray',
                    linestyle='--',
                    linewidth=0.8,
                    alpha=0.5
                )

                plt.axvline(
                    x=0,
                    color='gray',
                    linestyle='--',
                    linewidth=0.8,
                    alpha=0.5
                )

                # =====================================================
                # STYLE
                # =====================================================

                plt.title(
                    f'Visualisasi Hasil Clustering K-Means Menggunakan PCA 2D (K={k})',
                    fontsize=16,
                    fontweight='bold',
                    pad=15
                )

                plt.xlabel(
                    'Principal Component 1 (PC1)',
                    fontsize=12
                )

                plt.ylabel(
                    'Principal Component 2 (PC2)',
                    fontsize=12
                )

                plt.grid(
                    linestyle='--',
                    alpha=0.25
                )

                plt.legend(
                    handles=legend_elements,
                    title='Keterangan Cluster',
                    loc='best',
                    fontsize=9,
                    title_fontsize=10,
                    frameon=True
                )

                plt.tight_layout()

                # =====================================================
                # SAVE IMAGE
                # =====================================================

                buffer = BytesIO()

                plt.savefig(
                    buffer,
                    format='png',
                    bbox_inches='tight',
                    dpi=120
                )

                buffer.seek(0)

                pca_plot = base64.b64encode(
                    buffer.getvalue()
                ).decode()

                plt.close()


                # =========================================
                # CHART DATA
                # =========================================

                cluster_summary_chart = (
                    df_result
                    .groupby('Kategori_Kinerja')
                    .size()
                )

                # urutan label
                ordered_labels = [
                    cluster_summary[cluster]['Kategori']
                    for cluster in sorted(cluster_summary.keys())
                ]

                cluster_labels = []
                cluster_values = []
                cluster_colors = []

                for label in ordered_labels:

                    if label in cluster_summary_chart.index:

                        cluster_labels.append(label)

                        cluster_values.append(
                            int(cluster_summary_chart[label])
                        )

                        cluster_colors.append(
                            cluster_color_map[label]
                        )

                # ================= DATA UI =================
                cluster_data = df_result[
                    [
                        'id',
                        'Cluster',
                        'Kategori_Kinerja',
                        'Skor_Rata_Rata',
                        'Warna'
                    ]
                ].to_dict('records')

                for row in cluster_data:
                    row['color'] = row['Warna']

                # =====================================================
                # SIMPAN STATE HASIL CLUSTERING KE SESSION
                # =====================================================

                last_clustering_result = {
                    'dataset_id': dataset.id,

                    'k': int(k),
                    'optimal_info': utils.clean_for_session(optimal_info),
                    'optimal_best_score': optimal_best_score,
                    'optimal_elbow_k': optimal_elbow_k,
                    'optimal_candidate_k_values': optimal_candidate_k_values,

                    'silhouette': round(float(silhouette), 4),
                    'inertia': round(float(inertia), 2),
                    'top_features': utils.clean_for_session(top_features_with_label),
                    'pca_plot': pca_plot,


                    'cluster_summary': utils.clean_for_session(cluster_summary),
                    'cluster_data': utils.clean_for_session(cluster_data[:100]),
                    'q15_summary': utils.clean_for_session(q15_summary),
                    'centroid_table': utils.clean_for_session(centroid_table),

                    'cluster_labels': json.dumps(cluster_labels),
                    'cluster_counts': json.dumps(cluster_values),
                    'cluster_colors': json.dumps(cluster_colors),
                    'cluster_color_map': utils.clean_for_session(cluster_color_map),
                }

                set_session_state(
                    request,
                    'last_clustering_result',
                    last_clustering_result
                )
                
                context = {
                    'form': form,
                    'dataset': dataset,
                    'k': k,
                    'optimal_info': optimal_info,
                    'optimal_best_score': optimal_best_score,
                    'optimal_elbow_k': optimal_elbow_k,
                    'optimal_candidate_k_values': optimal_candidate_k_values,
                    'silhouette': round(float(silhouette), 4),
                    'inertia': round(float(inertia), 2),
                    'cluster_stats': cluster_stats,
                    'cluster_data': cluster_data[:100],
                    'pca_plot': pca_plot,
                    'show_results': True,
                    'cluster_summary': cluster_summary,
                    'top_features': top_features_with_label,
                    'q15_summary': q15_summary,
                    'pca_plot': pca_plot,

                    'cluster_labels': json.dumps(cluster_labels),
                    'cluster_counts': json.dumps(cluster_values),
                    'cluster_colors': json.dumps(cluster_colors),
                    'cluster_color_map': cluster_color_map,
                    'centroid_table': centroid_table,
                    'cluster_color_map': last_clustering_result.get('cluster_color_map'),
                }

                # ==========================
                # SIMPAN KE SESSION
                # ==========================
                request.session['cluster_summary'] = cluster_summary
                request.session['q15_summary'] = q15_summary
                request.session['centroid_table'] = centroid_table
                request.session['pca_plot'] = pca_plot
                request.session['top_features'] = top_features_with_label
                request.session['cluster_color_map'] = cluster_color_map

                messages.success(request,f'Clustering berhasil dijalankan menggunakan K optimal = {k}.')
                return render(request, 'clustering/clustering.html', context)

            except Exception as e:
                import traceback
                print(traceback.format_exc())
                messages.error(request, f'Error clustering: {str(e)}')

    else:

        # =====================================================
        # TAMPILKAN ULANG HASIL CLUSTERING TERAKHIR
        # =====================================================

        last_clustering_result = get_session_state(
            request,
            'last_clustering_result'
        )

        if last_clustering_result:

            dataset_id = last_clustering_result.get(
                'dataset_id'
            )

            form = ClusteringForm(
                initial={
                    'dataset': dataset_id
                }
            )

            try:
                dataset = Dataset.objects.get(
                    id=dataset_id
                )

            except Dataset.DoesNotExist:
                dataset = None

            context = {
                'form': form,
                'dataset': dataset,
                'selected_dataset': dataset,
                'show_results': True,

                'k': last_clustering_result.get('k'),
                'optimal_info': last_clustering_result.get('optimal_info'),
                'optimal_best_score': last_clustering_result.get('optimal_best_score'),
                'optimal_elbow_k': last_clustering_result.get('optimal_elbow_k'),
                'optimal_candidate_k_values': last_clustering_result.get('optimal_candidate_k_values'),

                'silhouette': last_clustering_result.get('silhouette'),
                'inertia': last_clustering_result.get('inertia'),

                'cluster_summary': last_clustering_result.get('cluster_summary'),
                'cluster_data': last_clustering_result.get('cluster_data'),
                'q15_summary': last_clustering_result.get('q15_summary'),
                'centroid_table': last_clustering_result.get('centroid_table'),

                'cluster_labels': last_clustering_result.get('cluster_labels'),
                'cluster_counts': last_clustering_result.get('cluster_counts'),
                'cluster_colors': last_clustering_result.get('cluster_colors'),
                'cluster_color_map': last_clustering_result.get('cluster_color_map'),
            }

            return render(
                request,
                'clustering/clustering.html',
                context
            )

        # =====================================================
        # TAMPILKAN ULANG STATE K OPTIMAL JIKA BELUM CLUSTERING
        # =====================================================

        last_clustering_state = get_session_state(
            request,
            'last_clustering_state'
        )

        if last_clustering_state:

            dataset_id = last_clustering_state.get(
                'dataset_id'
            )

            form = ClusteringForm(
                initial={
                    'dataset': dataset_id
                }
            )

            try:
                dataset = Dataset.objects.get(
                    id=dataset_id
                )

            except Dataset.DoesNotExist:
                dataset = None

            context = {
                'form': form,
                'dataset': dataset,
                'selected_dataset': dataset,
                'show_results': False,

                'k': last_clustering_state.get('k'),
                'optimal_info': last_clustering_state.get('optimal_info'),
                'optimal_best_score': last_clustering_state.get('optimal_best_score'),
                'optimal_elbow_k': last_clustering_state.get('optimal_elbow_k'),
                'optimal_candidate_k_values': last_clustering_state.get('optimal_candidate_k_values'),
            }

            return render(
                request,
                'clustering/clustering.html',
                context
            )

        form = ClusteringForm()

    return render(
        request,
        'clustering/clustering.html',
        {
            'form': form
        }
    )


# ================= HISTORY =================
@login_required
def clustering_history(request):
    clustering_results = ClusteringResult.objects.all().order_by('-created_at')
    return render(request, 'clustering/clustering_history.html', {
        'clustering_results': clustering_results
    })


# ================= DETAIL =================
@login_required
def clustering_detail(request, pk):
    clustering_result = get_object_or_404(ClusteringResult, pk=pk)
    cluster_rows = clustering_result.cluster_rows.all()

    cluster_counts = Counter(
        cluster_rows.values_list('cluster_name', flat=True)
    )

    centroids = clustering_result.centroids.all()

    cluster_summary = {}
    for c in centroids:
        data = c.get_centroid_data()
        cluster_summary[c.cluster_label] = data

    return render(request, 'clustering/clustering_detail.html', {
        'clustering_result': clustering_result,
        'cluster_rows': cluster_rows[:100],
        'cluster_counts': dict(cluster_counts),
        'cluster_summary': cluster_summary,
    })


# ================= EVALUATION =================
@login_required
def evaluation_view(request):

    if request.method == 'POST':

        form = EvaluationForm(request.POST)

        if form.is_valid():

            dataset = form.cleaned_data['dataset']

            try:
                # ================= PREPROCESSING =================
                df, scaler, encoder, preprocessing_info, _ = utils.preprocess_data(
                    dataset
                )

                feature_columns = preprocessing_info['feature_columns']
                total_data = df.shape[0]

                # ================= AUTO K RANGE =================
                # Range K ditentukan otomatis oleh sistem
                auto_k_min, auto_k_max = utils.get_auto_k_range(
                    total_data
                )

                # ================= EVALUATION INTERNAL =================
                # Sistem menguji K secara internal dari auto_k_min sampai auto_k_max
                full_eval_results = utils.evaluate_clustering(
                    df,
                    feature_columns,
                    (auto_k_min, auto_k_max)
                )

                # ================= DETEKSI ELBOW =================
                elbow_k = utils.detect_elbow_k(
                    full_eval_results['k_values'],
                    full_eval_results['sse_values']
                )

                elbow_k = int(elbow_k)

                # ================= BEST SILHOUETTE INTERNAL =================
                # Mencari K terbaik dari seluruh range internal
                # agar K dengan silhouette tertinggi tidak terbuang dari kandidat.
                full_sil_values = np.array(
                    full_eval_results['silhouette_values'],
                    dtype=float
                )

                global_best_index = int(np.argmax(full_sil_values))

                global_best_k = int(
                    full_eval_results['k_values'][global_best_index]
                )

                global_best_score = float(
                    full_sil_values[global_best_index]
                )

                # ================= KANDIDAT K =================
                # Kandidat awal diambil dari sekitar titik elbow.
                candidate_k_values = utils.get_candidate_k_values(
                    full_eval_results['k_values'],
                    elbow_k
                )

                candidate_k_values = [
                    int(k) for k in candidate_k_values
                ]

                # Jika K terbaik berdasarkan silhouette tidak masuk kandidat,
                # maka kandidat diperluas dari global_best_k sampai elbow_k.
                if global_best_k not in candidate_k_values:

                    start_k = min(global_best_k, elbow_k)
                    end_k = max(global_best_k, elbow_k)

                    candidate_k_values = [
                        int(k)
                        for k in full_eval_results['k_values']
                        if start_k <= int(k) <= end_k
                    ]

                # Urutkan dan hilangkan duplikasi
                candidate_k_values = sorted(
                    list(set(candidate_k_values))
                )

                candidate_indices = [
                    full_eval_results['k_values'].index(k)
                    for k in candidate_k_values
                ]

                # Hasil yang ditampilkan hanya kandidat K
                eval_results = {
                    'k_values': [
                        full_eval_results['k_values'][i]
                        for i in candidate_indices
                    ],
                    'sse_values': [
                        full_eval_results['sse_values'][i]
                        for i in candidate_indices
                    ],
                    'silhouette_values': [
                        full_eval_results['silhouette_values'][i]
                        for i in candidate_indices
                    ],
                }

                # ================= BEST K DARI KANDIDAT =================
                sil_values = np.array(
                    eval_results['silhouette_values'],
                    dtype=float
                )

                best_index = int(np.argmax(sil_values))

                best_k = eval_results['k_values'][best_index]
                best_score = float(sil_values[best_index])

                # ================= ELBOW + SILHOUETTE PLOT =================

                fig, (ax1, ax2) = plt.subplots(
                    1,
                    2,
                    figsize=(14, 5)
                )

                # =====================================================
                # AREA KANDIDAT
                # =====================================================

                candidate_min = min(candidate_k_values)
                candidate_max = max(candidate_k_values)

                # Ambil nilai SSE pada elbow
                elbow_index = full_eval_results['k_values'].index(elbow_k)
                elbow_sse = full_eval_results['sse_values'][elbow_index]

                # Ambil nilai silhouette pada best K
                best_index_full = full_eval_results['k_values'].index(best_k)
                best_score_full = full_eval_results['silhouette_values'][best_index_full]


                # =====================================================
                # GRAFIK ELBOW METHOD
                # Menampilkan seluruh K internal, kandidat diberi area
                # =====================================================

                ax1.plot(
                    full_eval_results['k_values'],
                    full_eval_results['sse_values'],
                    marker='o',
                    linewidth=2,
                    color='blue',
                    label='SSE'
                )

                # Highlight area kandidat
                ax1.axvspan(
                    candidate_min - 0.35,
                    candidate_max + 0.35,
                    color='#93c5fd',
                    alpha=0.25,
                    label='Area Kandidat'
                )

                # Garis batas setiap kandidat
                for candidate_k in candidate_k_values:

                    ax1.axvline(
                        x=candidate_k,
                        color='#2563eb',
                        linestyle='--',
                        linewidth=1.2,
                        alpha=0.55
                    )

                # Titik elbow utama
                ax1.scatter(
                    elbow_k,
                    elbow_sse,
                    color='#f97316',
                    marker='D',
                    s=90,
                    zorder=5,
                    label=f'Elbow K = {elbow_k}'
                )

                # Label Elbow K dibuat dengan kotak agar terbaca jelas
                ax1.annotate(
                    f'Elbow K = {elbow_k}',
                    xy=(elbow_k, elbow_sse),
                    xycoords='data',
                    xytext=(100, -5),
                    textcoords='offset points',
                    ha='left',
                    va='bottom',
                    fontsize=9,
                    fontweight='bold',
                    color='#f97316',
                    bbox=dict(
                        boxstyle='round,pad=0.35',
                        facecolor='white',
                        edgecolor='#f97316',
                        linewidth=1,
                        alpha=0.95
                    ),
                    arrowprops=dict(
                        arrowstyle='->',
                        color='#f97316',
                        linewidth=1.2,
                        shrinkA=4,
                        shrinkB=6
                    ),
                    zorder=20
                )

                ax1.set_title('Elbow Method (SSE)')
                ax1.set_xlabel('K')
                ax1.set_ylabel('Score')
                ax1.set_xticks(full_eval_results['k_values'])
                ax1.grid(True, linestyle='--', alpha=0.3)
                ax1.margins(y=0.18)
                ax1.legend(loc='upper right')

                # =====================================================
                # GRAFIK SILHOUETTE SCORE
                # Menampilkan seluruh K internal, kandidat diberi area
                # =====================================================

                ax2.plot(
                    full_eval_results['k_values'],
                    full_eval_results['silhouette_values'],
                    marker='o',
                    linewidth=2,
                    color='red',
                    label='Silhouette Score'
                )

                # Highlight area kandidat
                ax2.axvspan(
                    candidate_min - 0.35,
                    candidate_max + 0.35,
                    color='#bbf7d0',
                    alpha=0.25,
                    label='Area Kandidat'
                )

                # Garis batas kandidat
                for candidate_k in candidate_k_values:

                    ax2.axvline(
                        x=candidate_k,
                        color='#16a34a',
                        linestyle='--',
                        linewidth=1.2,
                        alpha=0.45
                    )

                # Titik best K
                ax2.scatter(
                    best_k,
                    best_score_full,
                    color='blue',
                    marker='D',
                    s=90,
                    zorder=5,
                    label=f'Best K = {best_k}'
                )

                ax2.axvline(
                    x=best_k,
                    color='green',
                    linestyle='--',
                    linewidth=1.5
                )
                
                # Label Best K dibuat dengan kotak agar terbaca jelas
                candidate_center = (candidate_min + candidate_max) / 2

                ax2.annotate(
                    f'Best K = {best_k}',
                    xy=(best_k, best_score_full),
                    xycoords='data',
                    xytext=(100, 0),
                    textcoords='offset points',
                    ha='left',
                    va='center',
                    fontsize=9,
                    fontweight='bold',
                    color='green',
                    bbox=dict(
                        boxstyle='round,pad=0.35',
                        facecolor='white',
                        edgecolor='green',
                        linewidth=1,
                        alpha=0.95
                    ),
                    arrowprops=dict(
                        arrowstyle='->',
                        color='green',
                        linewidth=1.2,
                        shrinkA=4,
                        shrinkB=6
                    ),
                    zorder=20
                )

                ax2.set_title('Silhouette Score')
                ax2.set_xlabel('K')
                ax2.set_ylabel('Score')
                ax2.set_xticks(full_eval_results['k_values'])
                ax2.grid(True, linestyle='--', alpha=0.3)
                ax2.margins(y=0.18)
                ax2.legend(loc='upper right')


                # =====================================================
                # SIMPAN GAMBAR KE BASE64
                # =====================================================

                buffer = io.BytesIO()

                plt.tight_layout()

                plt.savefig(
                    buffer,
                    format='png',
                    dpi=120,
                    bbox_inches='tight'
                )

                buffer.seek(0)

                graphic = base64.b64encode(
                    buffer.getvalue()
                ).decode('utf-8')

                plt.close()

                # ================= SILHOUETTE PER K =================
                silhouette_images = []

                # Silhouette plot hanya dibuat untuk kandidat K
                for k in eval_results['k_values']:

                    if k < 2:
                        continue

                    labels, centroids, silhouette, inertia, pca_coords, kmeans, X = \
                        utils.perform_clustering(
                            df,
                            k,
                            feature_columns
                        )
                    
                    print("Silhouette labels")
                    print(np.bincount(labels))

                    if len(np.unique(labels)) < 2:
                        continue

                    # WAJIB ADA
                    silhouette_vals = silhouette_samples(
                        X,
                        labels
                    )

                    avg_score = float(silhouette)

                    fig2, ax = plt.subplots(
                        figsize=(6, 5)
                    )

                    y_lower = 10

                    for i in range(k):

                        ith_vals = silhouette_vals[
                            labels == i
                        ]

                        ith_vals.sort()

                        size = ith_vals.shape[0]
                        y_upper = y_lower + size

                        ax.fill_betweenx(
                            np.arange(y_lower, y_upper),
                            0,
                            ith_vals
                        )

                        ax.text(
                            -0.05,
                            y_lower + size / 2,
                            str(i + 1)
                        )

                        y_lower = y_upper + 10

                    ax.axvline(
                        x=avg_score,
                        color='red',
                        linestyle='--'
                    )

                    ax.set_title(
                        f'Silhouette Plot K = {k}'
                    )

                    ax.set_xlabel(
                        'Silhouette Coefficient'
                    )

                    ax.set_ylabel(
                        'Cluster'
                    )

                    buffer2 = io.BytesIO()

                    plt.tight_layout()

                    plt.savefig(
                        buffer2,
                        format='png',
                        dpi=120,
                        bbox_inches='tight'
                    )

                    buffer2.seek(0)

                    img = base64.b64encode(
                        buffer2.getvalue()
                    ).decode('utf-8')

                    plt.close()

                    cluster_sizes = [
                        int((labels == i).sum())
                        for i in range(k)
                    ]

                    silhouette_images.append({
                        'k': k,
                        'image': img,
                        'avg_score': f"{avg_score:.4f}",
                        'cluster_sizes': cluster_sizes
                    })

                optimal_k_results = request.session.get('optimal_k_results', {})

                optimal_k_results[str(dataset.id)] = {
                    'dataset_id': dataset.id,
                    'dataset_name': dataset.nama_file if hasattr(dataset, 'nama_file') else str(dataset),
                    'best_k': int(best_k),
                    'best_score': round(float(best_score), 4),
                    'elbow_k': int(elbow_k),
                    'candidate_k_values': candidate_k_values,
                }

                optimal_k_results[str(dataset.id)]['saved_at'] = timezone.now().isoformat()

                request.session['optimal_k_results'] = optimal_k_results
                request.session.modified = True

                # ================= CONTEXT =================
                context = {
                    'form': form,
                    'dataset': dataset,

                    # Hasil yang ditampilkan hanya kandidat K
                    'eval_results': eval_results,

                    # Informasi proses otomatis
                    'auto_k_min': auto_k_min,
                    'auto_k_max': auto_k_max,
                    'elbow_k': elbow_k,
                    'candidate_k_values': candidate_k_values,
                    'global_best_k': global_best_k,
                    'global_best_score': round(global_best_score, 4),

                    'plot_image': graphic,
                    'silhouette_images': silhouette_images,

                    'best_k': best_k,
                    'best_score': round(best_score, 4),

                    'show_results': True,
                }

                # =====================================================
                # SIMPAN STATE HALAMAN EVALUASI KE SESSION
                # =====================================================

                evaluation_state = {
                    'dataset_id': dataset.id,
                    'auto_k_min': int(auto_k_min),
                    'auto_k_max': int(auto_k_max),
                    'elbow_k': int(elbow_k),
                    'candidate_k_values': [
                        int(k) for k in candidate_k_values
                    ],
                    'best_k': int(best_k),
                    'best_score': round(float(best_score), 4),
                    'eval_results': utils.clean_for_session(eval_results),
                    'plot_image': graphic,
                    'silhouette_images': utils.clean_for_session(silhouette_images),
                }

                set_session_state(
                    request,
                    'last_evaluation_state',
                    evaluation_state
                )

                return render(
                    request,
                    'clustering/evaluation.html',
                    context
                )

            except Exception as e:

                import traceback
                print(traceback.format_exc())

                messages.error(
                    request,
                    f'Error evaluasi: {str(e)}'
                )

    else:

        last_evaluation_state = get_session_state(
            request,
            'last_evaluation_state'
        )

        if last_evaluation_state:

            dataset_id = last_evaluation_state.get(
                'dataset_id'
            )

            form = EvaluationForm(
                initial={
                    'dataset': dataset_id
                }
            )

            try:
                dataset = Dataset.objects.get(
                    id=dataset_id
                )

            except Dataset.DoesNotExist:
                dataset = None

            context = {
                'form': form,
                'dataset': dataset,
                'show_results': True,

                'auto_k_min': last_evaluation_state.get('auto_k_min'),
                'auto_k_max': last_evaluation_state.get('auto_k_max'),
                'elbow_k': last_evaluation_state.get('elbow_k'),
                'candidate_k_values': last_evaluation_state.get('candidate_k_values'),

                'best_k': last_evaluation_state.get('best_k'),
                'best_score': last_evaluation_state.get('best_score'),

                'eval_results': last_evaluation_state.get('eval_results'),
                'plot_image': last_evaluation_state.get('plot_image'),
                'silhouette_images': last_evaluation_state.get('silhouette_images'),
            }

            return render(
                request,
                'clustering/evaluation.html',
                context
            )

        form = EvaluationForm()

    return render(
        request,
        'clustering/evaluation.html',
        {
            'form': form
        }
    )