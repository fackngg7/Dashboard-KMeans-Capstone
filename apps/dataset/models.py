from django.db import models
from django.contrib.auth.models import User


class Dataset(models.Model):
    """Model untuk menyimpan informasi dataset"""
    nama_file = models.CharField(max_length=255)
    file_csv = models.FileField(upload_to='datasets/')
    tanggal_upload = models.DateTimeField(auto_now_add=True)
    jumlah_data = models.IntegerField(default=0)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    class Meta:
        ordering = ['-tanggal_upload']
    
    def __str__(self):
        return f"{self.nama_file} - {self.jumlah_data} data"


class DataRow(models.Model):
    """Model untuk menyimpan setiap baris data dari dataset"""
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='data_rows')
    jenis_kelamin = models.CharField(max_length=50)
    angkatan = models.IntegerField()
    q1 = models.IntegerField()
    q2 = models.IntegerField()
    q3 = models.IntegerField()
    q4 = models.IntegerField()
    q5 = models.IntegerField()
    q6 = models.IntegerField()
    q7 = models.IntegerField()
    q8 = models.IntegerField()
    q9 = models.IntegerField()
    q10 = models.IntegerField()
    q11 = models.IntegerField()
    q12 = models.IntegerField()
    q13 = models.IntegerField()
    q14 = models.IntegerField()
    q15 = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['id']
    
    def __str__(self):
        return f"Data {self.id} - {self.jenis_kelamin} - {self.angkatan}"
    
    def get_questionnaire_data(self):
        """Return Q1-Q15 as list"""
        return [
            self.q1, self.q2, self.q3, self.q4, self.q5,
            self.q6, self.q7, self.q8, self.q9, self.q10,
            self.q11, self.q12, self.q13, self.q14, self.q15
        ]
