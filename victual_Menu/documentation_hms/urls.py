from django.urls import path
from . import views

urlpatterns = [
    path('', views.documentation_landing_view, name='documentation_hms_root_view'),
    path('documentation/', views.full_documentation_view, name='documentation_full_root_view'),
    path('<slug:slug>/', views.documentation_landing_view, name='documentation_hms_slug_view'),
    path('<slug:slug>/documentation/', views.full_documentation_view, name='documentation_full_slug_view'),
]
