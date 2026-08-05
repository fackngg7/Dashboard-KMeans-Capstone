from django import forms
from .models import Dataset


class DatasetUploadForm(forms.ModelForm):
    """Form untuk upload dataset CSV atau XLSX"""
    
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
            'file_csv': 'File Dataset (CSV atau XLSX)'
        }
    
    def clean_file_csv(self):
        file = self.cleaned_data.get('file_csv')
        if file:
            # Check file extension
            valid_extensions = ['.csv', '.xlsx', '.xls']
            file_ext = '.' + file.name.split('.')[-1].lower()
            
            if file_ext not in valid_extensions:
                raise forms.ValidationError('File harus berformat CSV atau XLSX!')
            
            # Check file size (10MB limit)
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('Ukuran file maksimal 10MB!')
        
        return file
