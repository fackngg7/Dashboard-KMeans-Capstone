from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from apps.dataset.models import Dataset, DataRow
from apps.clustering.models import ClusteringResult, ClusterRow
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.forms import UserChangeForm
from apps.accounts.models import Profile
from .forms import UserUpdateForm, ProfileUpdateForm
import json

    
@login_required
def dashboard_home(request):
    """Dashboard utama dengan statistik dan visualisasi"""
    
    # Total counts
    total_datasets = Dataset.objects.count()
    total_responden = DataRow.objects.count()
    total_clustering = ClusteringResult.objects.count()
    
    # Get latest clustering result
    latest_clustering = ClusteringResult.objects.first()
    latest_k = latest_clustering.nilai_k if latest_clustering else 0
    
    # Gender distribution
    gender_dist = DataRow.objects.values('jenis_kelamin').annotate(
        count=Count('id')
    ).order_by('jenis_kelamin')
    
    gender_labels = [item['jenis_kelamin'] for item in gender_dist]
    gender_counts = [item['count'] for item in gender_dist]
    
    # Angkatan distribution
    angkatan_dist = DataRow.objects.values('angkatan').annotate(
        count=Count('id')
    ).order_by('angkatan')
    
    angkatan_labels = [
    str(item['angkatan']) if item['angkatan'] is not None else 'Tidak Diketahui'
    for item in angkatan_dist
    ]

    angkatan_counts = [item['count'] for item in angkatan_dist]
    
    # =========================================
    # CLUSTER DISTRIBUTION
    # =========================================

    cluster_labels = []
    cluster_counts = []
    cluster_colors = []

    if latest_clustering:

        cluster_dist = (
            ClusterRow.objects
            .filter(clustering_result=latest_clustering)
            .values('cluster_name')
            .annotate(count=Count('id'))
        )

        color_palette = {

            'Sangat Tinggi': '#166534',
            'Tinggi': '#22c55e',

            'Sedang': '#facc15',

            'Rendah': '#f97316',

            'Sangat Rendah': '#dc2626',
        }

        ordered_labels = [
            'Sangat Tinggi',
            'Tinggi',
            'Sedang',
            'Rendah',
            'Sangat Rendah'
        ]

        cluster_map = {
            item['cluster_name']: item['count']
            for item in cluster_dist
        }

        for label in ordered_labels:

            if label in cluster_map:

                cluster_labels.append(label)

                cluster_counts.append(
                    cluster_map[label]
                )

                cluster_colors.append(
                    color_palette[label]
                )
    
    context = {
        'total_datasets': total_datasets,
        'total_responden': total_responden,
        'total_clustering': total_clustering,
        'latest_k': latest_k,
        'cluster_colors': json.dumps(cluster_colors or []),
        'cluster_labels': json.dumps(cluster_labels or []),
        'cluster_counts': json.dumps(cluster_counts or []),
        'gender_labels': json.dumps(gender_labels or []),
        'gender_counts': json.dumps(gender_counts or []),
        'angkatan_labels': json.dumps(angkatan_labels or []),
        'angkatan_counts': json.dumps(angkatan_counts or []),
    }
    
    return render(request, 'dashboard/home.html', context)

@login_required
def profile_view(request):
    return render(request, 'dashboard/profile.html')


@login_required
def edit_profile(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            return redirect('dashboard:profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=profile)

    context = {
        'u_form': u_form,
        'p_form': p_form
    }
    return render(request, 'dashboard/edit_profile.html', context)