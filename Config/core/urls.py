from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

app_name = 'core'

urlpatterns = [
    path('profile/edit/', views.client_profile_edit, name='client_profile_edit'),
    # client self-registration
    path('register_client/', views.register_client, name='register_client'),

    # Admin-only staff creation
    path('staff/create/', views.create_staff, name='create_staff'),

    # Dashboards
    path('', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('staff-dashboard/', views.staff_dashboard, name='staff_dashboard'),
 
    # Admin management
    path('manage-users/', views.manage_users, name='manage_users'),
    path('manage-tickets/', views.manage_tickets, name='manage_tickets'),

    # Tickets
    path('tickets/<int:ticket_id>/close/', views.close_ticket, name='close_ticket'),
    path('tickets/<int:ticket_id>/resolve/', views.resolve_ticket, name='ticket_resolve'),
    path('tickets/create/', views.ticket_create, name='ticket_create'),
    path('tickets/<int:pk>/', views.ticket_detail, name='ticket_detail'),
    path('tickets/<int:pk>/update/', views.ticket_update, name='ticket_update'),
    path('tickets/<int:ticket_id>/attach/', views.ticket_add_attachment, name='ticket_add_attachment'),
    path('tickets/<int:pk>/delete/', views.ticket_delete, name='ticket_delete'),
    #auth routes
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout')
    
]

