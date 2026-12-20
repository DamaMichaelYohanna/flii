from django.urls import path
from . import views

app_name = 'opportunities_hub'

urlpatterns = [
    path('', views.opportunities_list_view, name='list'),
    path('<slug:slug>/', views.opportunities_detail_view, name='detail'),
]
