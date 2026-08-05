from django.contrib import admin
from .models import Dataset, DataRow


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ['nama_file', 'jumlah_data', 'uploaded_by', 'tanggal_upload']
    list_filter = ['tanggal_upload', 'uploaded_by']
    search_fields = ['nama_file']


@admin.register(DataRow)
class DataRowAdmin(admin.ModelAdmin):
    list_display = ['id', 'dataset', 'jenis_kelamin', 'angkatan', 'created_at']
    list_filter = ['jenis_kelamin', 'angkatan', 'dataset']
    search_fields = ['jenis_kelamin']
