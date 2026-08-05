from django.urls import path
from . import views

app_name = 'interpretasi'

urlpatterns = [
    path('', views.interpretasi_view, name='list'),
]