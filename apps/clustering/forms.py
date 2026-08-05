from django import forms
from apps.dataset.models import Dataset

class PreprocessingForm(forms.Form):
    """Form untuk memilih dataset yang akan dipreprocessing"""
    dataset = forms.ModelChoiceField(
        queryset=Dataset.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Pilih Dataset',
        empty_label='-- Pilih Dataset --'
    )

class ClusteringForm(forms.Form):
    """Form untuk input parameter clustering"""
    dataset = forms.ModelChoiceField(
        queryset=Dataset.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Pilih Dataset',
        empty_label='-- Pilih Dataset --'
    )

class EvaluationForm(forms.Form):
    """Form untuk penentuan nilai K optimal"""

    dataset = forms.ModelChoiceField(
        queryset=Dataset.objects.all(),
        widget=forms.Select(
            attrs={
                'class': 'form-select'
            }
        ),
        label='Pilih Dataset',
        empty_label='-- Pilih Dataset --'
    )