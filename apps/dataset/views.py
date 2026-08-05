from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
import polars as pl
import re
import io
from .models import Dataset, DataRow
from .forms import DatasetUploadForm


@login_required
def dataset_list(request):
    """Menampilkan daftar dataset"""
    datasets = Dataset.objects.all()
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        datasets = datasets.filter(
            Q(nama_file__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(datasets, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'dataset/dataset_list.html', context)


@login_required
def dataset_upload(request):
    """Upload dataset CSV atau XLSX"""
    if request.method == 'POST':
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.uploaded_by = request.user
            
            try:
                # Read file using Polars
                uploaded_file = request.FILES['file_csv']
                file_extension = uploaded_file.name.split('.')[-1].lower()
                
                # Read file properly for Polars
                file_bytes = uploaded_file.read()
                buffer = io.BytesIO(file_bytes)

                if file_extension in ['xlsx', 'xls']:
                    df = pl.read_excel(buffer, sheet_id=1)
                else:
                    df = pl.read_csv(buffer)
                
                # Clean column names (remove extra spaces, standardize)
                # Rename columns to handle variations
                column_mapping = {}
                for col in df.columns:
                    clean_col = col.strip()

                    # Mapping Jenis Kelamin
                    if 'jenis' in clean_col.lower() and 'kelamin' in clean_col.lower():
                        column_mapping[col] = 'Jenis Kelamin'

                    # Mapping Angkatan
                    elif clean_col.lower() == 'angkatan':
                        column_mapping[col] = 'Angkatan'

                    # Mapping pertanyaan 1–15 dari Google Form
                    match = re.match(r'^(\d+)\.', clean_col)
                    if match:
                        number = int(match.group(1))
                        if 1 <= number <= 15:
                            column_mapping[col] = f'Q{number}'
                
                if column_mapping:
                    df = df.rename(column_mapping)

                print("Kolom setelah rename:", df.columns)
                
                # Validasi kolom wajib (TIDAK termasuk Timestamp dan Saran)
                required_columns = ['Jenis Kelamin', 'Angkatan'] + [f'Q{i}' for i in range(1, 16)]
                missing_columns = [col for col in required_columns if col not in df.columns]
                
                if missing_columns:
                    messages.error(request, f'Kolom wajib tidak ditemukan: {", ".join(missing_columns)}')
                    return redirect('dataset:upload')
                
                # Select only required columns (ignore Timestamp and Saran)
                df = df.select(required_columns)
                
                # Save dataset
                dataset.jumlah_data = len(df)
                dataset.save()
                
                # Save data raws
                for row in df.iter_rows(named=True):
                    # Clean Jenis Kelamin data
                    jenis_kelamin = str(row['Jenis Kelamin']).strip()
                    # Standardize variations
                    if 'laki' in jenis_kelamin.lower():
                        jenis_kelamin = 'Laki-Laki'
                    elif 'perempuan' in jenis_kelamin.lower() or 'wanita' in jenis_kelamin.lower():
                        jenis_kelamin = 'Perempuan'
                    
                    DataRow.objects.create(
                        dataset=dataset,
                        jenis_kelamin=jenis_kelamin,
                        angkatan=int(row['Angkatan']) if row['Angkatan'] else 0,
                        q1=int(row['Q1']) if row['Q1'] else 0,
                        q2=int(row['Q2']) if row['Q2'] else 0,
                        q3=int(row['Q3']) if row['Q3'] else 0,
                        q4=int(row['Q4']) if row['Q4'] else 0,
                        q5=int(row['Q5']) if row['Q5'] else 0,
                        q6=int(row['Q6']) if row['Q6'] else 0,
                        q7=int(row['Q7']) if row['Q7'] else 0,
                        q8=int(row['Q8']) if row['Q8'] else 0,
                        q9=int(row['Q9']) if row['Q9'] else 0,
                        q10=int(row['Q10']) if row['Q10'] else 0,
                        q11=int(row['Q11']) if row['Q11'] else 0,
                        q12=int(row['Q12']) if row['Q12'] else 0,
                        q13=int(row['Q13']) if row['Q13'] else 0,
                        q14=int(row['Q14']) if row['Q14'] else 0,
                        q15=int(row['Q15']) if row['Q15'] else 0,
                    )
                
                messages.success(request, f'Dataset berhasil diupload! Total data: {dataset.jumlah_data}')
                return redirect('dataset:list')
                
            except Exception as e:
                messages.error(request, f'Error saat membaca file: {str(e)}')
                import traceback
                print(traceback.format_exc())
                return redirect('dataset:upload')
    else:
        form = DatasetUploadForm()
    
    return render(request, 'dataset/dataset_upload.html', {'form': form})


@login_required
def dataset_detail(request, pk):
    """Menampilkan detail dataset"""

    dataset = get_object_or_404(Dataset, pk=pk)

    # Ambil seluruh data raw berdasarkan dataset
    data_rows = dataset.data_rows.all().order_by('id')

    context = {
        'dataset': dataset,
        'data_rows': data_rows,
    }

    return render(
        request,
        'dataset/dataset_detail.html',
        context
    )


@login_required
def dataset_delete(request, pk):
    """Hapus dataset"""
    dataset = get_object_or_404(Dataset, pk=pk)
    
    if request.method == 'POST':
        dataset_name = dataset.nama_file
        dataset.delete()
        messages.success(request, f'Dataset "{dataset_name}" berhasil dihapus!')
        return redirect('dataset:list')
    
    return render(request, 'dataset/dataset_confirm_delete.html', {'dataset': dataset})
