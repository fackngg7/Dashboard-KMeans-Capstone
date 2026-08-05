from django.contrib import admin
from .models import ClusteringResult, ClusterRow, ClusterCentroid


@admin.register(ClusteringResult)
class ClusteringResultAdmin(admin.ModelAdmin):
    list_display = ['id', 'dataset', 'nilai_k', 'silhouette_score', 'created_by', 'tanggal_proses']
    list_filter = ['nilai_k', 'tanggal_proses', 'created_by']
    search_fields = ['dataset__nama_file']


@admin.register(ClusterRow)
class ClusterRowAdmin(admin.ModelAdmin):
    list_display = ['id', 'clustering_result', 'data_row', 'cluster_label']
    list_filter = ['cluster_label', 'clustering_result']


@admin.register(ClusterCentroid)
class ClusterCentroidAdmin(admin.ModelAdmin):
    list_display = ['id', 'clustering_result', 'cluster_label']
    list_filter = ['cluster_label', 'clustering_result']
