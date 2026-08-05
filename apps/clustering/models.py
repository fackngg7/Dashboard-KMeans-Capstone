from django.db import models
from django.contrib.auth.models import User
from apps.dataset.models import Dataset, DataRow
import json


class ClusteringResult(models.Model):
    """Model untuk menyimpan hasil clustering"""
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='clustering_results')
    nilai_k = models.IntegerField()
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    tanggal_proses = models.DateTimeField(auto_now_add=True)
    silhouette_score = models.FloatField(null=True, blank=True)
    inertia_value = models.FloatField(null=True, blank=True)
    
    class Meta:
        ordering = ['-tanggal_proses']
    
    def __str__(self):
        return f"Clustering K={self.nilai_k} - {self.dataset.nama_file}"


class ClusterRow(models.Model):
    clustering_result = models.ForeignKey(
        ClusteringResult,
        on_delete=models.CASCADE,
        related_name='cluster_rows'
    )
    data_row = models.ForeignKey(DataRow, on_delete=models.CASCADE)
    cluster_label = models.IntegerField()
    cluster_name = models.CharField(max_length=20)

    class Meta:
        ordering = ['cluster_label', 'id']

    def __str__(self):
        return f"{self.data_row.id} - {self.cluster_name}"


class ClusterCentroid(models.Model):
    """Model untuk menyimpan centroid per cluster"""
    clustering_result = models.ForeignKey(ClusteringResult, on_delete=models.CASCADE, related_name='centroids')
    cluster_label = models.IntegerField()
    centroid_json = models.TextField()  # JSON string containing mean features
    
    class Meta:
        ordering = ['cluster_label']
    
    def __str__(self):
        return f"Centroid Cluster {self.cluster_label}"
    
    def get_centroid_data(self):
        """Parse centroid JSON to dictionary"""
        return json.loads(self.centroid_json)
    
    def set_centroid_data(self, data_dict):
        """Set centroid data from dictionary"""
        self.centroid_json = json.dumps(data_dict)
