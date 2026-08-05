from django import forms
from .models import Dataset


class DatasetUploadForm(forms.ModelForm):
    """Form untuk upload data raw CSV atau XLSX"""
    
    class Meta:
        model = Dataset
        fields = ['nama_file', 'file_csv']
        widgets = {
            'nama_file': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama Dataset'
            }),
            'file_csv': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.xlsx,.xls'
            })
        }
        labels = {
            'nama_file': 'Nama Dataset',
            'file_csv': 'File CSV / XLSX'
        }
    
    def clean_file_csv(self):
        file = self.cleaned_data.get('file_csv')
        if file:
            allowed_extensions = ['.csv', '.xlsx', '.xls']
            
            if not any(file.name.lower().endswith(ext) for ext in allowed_extensions):
                raise forms.ValidationError('File harus berformat CSV atau XLSX!')
            
            if file.size > 10 * 1024 * 1024:  # 10MB
                raise forms.ValidationError('Ukuran file maksimal 10MB!')
        
        return file