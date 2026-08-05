"""
URL configuration for project_ta_dashboard project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.accounts.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('dataset/', include('apps.dataset.urls')),
    path('clustering/', include('apps.clustering.urls')),
    path('reports/', include('apps.reports.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('interpretasi/', include('apps.interpretasi.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
