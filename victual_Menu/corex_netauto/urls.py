from django.urls import path
from . import views

app_name = 'corex_netauto'

urlpatterns = [

    path('<slug:slug>/login/', views.netauto_login_view, name='login'),
    path('<slug:slug>/register/', views.netauto_register_view, name='register'),
    path('<slug:slug>/logout/', views.netauto_logout_view, name='logout'),

    path('<slug:slug>/', views.dashboard_view, name='dashboard'),
    path('<slug:slug>/monitor/', views.network_monitor_view, name='monitor'),
    path('<slug:slug>/devices/', views.device_manager_view, name='devices'),
    path('<slug:slug>/configuration/', views.configuration_view, name='configuration'),
    path('<slug:slug>/tools/', views.automation_tools_view, name='tools'),
    path('<slug:slug>/audit/', views.audit_reports_view, name='audit'),
    path('<slug:slug>/settings/', views.settings_view, name='settings'),
    path('<slug:slug>/api/execute/', views.execute_action_api, name='execute_action'),
    path('<slug:slug>/api/link-toggle/', views.toggle_link_simulation_api, name='toggle_link'),
    path('<slug:slug>/api/poll-links/', views.poll_links_api, name='poll_links'),
    path('<slug:slug>/monitor/add/', views.add_monitored_link_view, name='add_link'),
    path('<slug:slug>/monitor/manage-links/', views.manage_links_view, name='manage_links'),
    path('<slug:slug>/monitor/delete-link/<int:link_id>/', views.delete_link_view, name='delete_link'),

    path('<slug:slug>/api/link-active/', views.toggle_link_active_api, name='toggle_link_active'),
    path('<slug:slug>/api/configure/', views.deploy_configuration_api, name='deploy_configuration'),
    path('<slug:slug>/api/tools/', views.run_automation_tool_api, name='run_automation_tool'),
    path('<slug:slug>/tools/bulk-config/', views.bulk_configuration_view, name='bulk_configuration'),
    path('<slug:slug>/audit/export-csv/', views.export_audit_csv_view, name='export_audit_csv'),

]
