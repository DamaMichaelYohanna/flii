from django.urls import path
from . import views

app_name = 'guides'

urlpatterns = [
    path('', views.guides_list_view, name='list'),
    path('<slug:slug>/', views.guides_detail_view, name='detail'),
]
