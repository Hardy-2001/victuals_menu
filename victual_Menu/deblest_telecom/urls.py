from django.urls import path
from . import views

urlpatterns = [
    path('<slug:slug>/', views.deblest_index_view, name='deblest_index_view'),
    path('<slug:slug>/services/', views.deblest_services_view, name='deblest_services_view'),
    path('<slug:slug>/about/', views.deblest_about_view, name='deblest_about_view'),
    path('<slug:slug>/projects/', views.deblest_projects_view, name='deblest_projects_view'),
    path('<slug:slug>/contact/', views.deblest_contact_view, name='deblest_contact_view'),
    path('<slug:slug>/manage/login/', views.deblest_admin_login_view, name='deblest_admin_login_view'),
    path('<slug:slug>/manage/logout/', views.deblest_admin_logout_view, name='deblest_admin_logout_view'),
    path('<slug:slug>/manage/', views.deblest_admin_dashboard_view, name='deblest_admin_dashboard_view'),
]
