from django.urls import path
from . import views

urlpatterns = [
    path('<slug:slug>/', views.farm_index_view, name='farm_index_view'),
    path('<slug:slug>/services/', views.farm_services_view, name='farm_services_view'),
    path('<slug:slug>/us-export/', views.farm_export_view, name='farm_export_view'),
    path('<slug:slug>/about/', views.farm_about_view, name='farm_about_view'),
    path('<slug:slug>/contact/', views.farm_contact_view, name='farm_contact_view'),
    path('<slug:slug>/manage/login/', views.farm_admin_login_view, name='farm_admin_login_view'),
    path('<slug:slug>/manage/logout/', views.farm_admin_logout_view, name='farm_admin_logout_view'),
    path('<slug:slug>/manage/', views.farm_admin_dashboard_view, name='farm_admin_dashboard_view'),

]
