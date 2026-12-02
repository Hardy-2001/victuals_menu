from django.urls import path
from . import views

urlpatterns = [
    path('', views.qr_studio_home_view, name='qr_studio_home_view'),
    path('render-png/', views.generate_qr_png_view, name='generate_qr_png_view'),
    # Optional multi-tenant slug support if mapped via DomainEngine (e.g., qr.corex.ng)
    path('<slug:slug>/', views.qr_studio_home_view, name='qr_studio_slug_view'),
    path('<slug:slug>/render-png/', views.generate_qr_png_view, name='generate_qr_slug_png_view'),
]
