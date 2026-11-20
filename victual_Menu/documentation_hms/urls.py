from django.urls import path
from . import views

urlpatterns = [
    path('', views.documentation_landing_view, name='documentation_hms_root_view'),
    path('<slug:slug>/', views.documentation_landing_view, name='documentation_hms_slug_view'),
]
