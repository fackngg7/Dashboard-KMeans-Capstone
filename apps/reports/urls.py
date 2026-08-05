from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_list, name='list'),
    path('export/excel/<int:pk>/', views.export_excel, name='export_excel'),
    path('export/pdf/<int:pk>/', views.export_pdf, name='export_pdf'),
]
