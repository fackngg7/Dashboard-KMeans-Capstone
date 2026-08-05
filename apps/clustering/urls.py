from django.urls import path
from . import views

app_name = 'clustering'

urlpatterns = [
    path('preprocessing/', views.preprocessing_view, name='preprocessing'),
    path('process/', views.clustering_view, name='process'),
    path('history/', views.clustering_history, name='history'),
    path('detail/<int:pk>/', views.clustering_detail, name='detail'),
    path('evaluation/', views.evaluation_view, name='evaluation'),
]
