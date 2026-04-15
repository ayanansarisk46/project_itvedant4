from django.urls import path
from .views import (
    RegisterView, LoginView, 
    AdminUserListView, AdminUserActionView, AdminAuditLogView, DashboardStatsView,
    ExportUsersCSVView, AdminPasswordChangeView, AdminAvatarUploadView,
    ArtworkListView, ArtworkDetailView, ArtworkStatusUpdateView,
    signup_view, login_view, home_view, artwork_detail_view, admin_dashboard_view, logout_view,
    verify_email_view, forgot_password_view, reset_password_view
)

urlpatterns = [
    # UI Pages
    path('', home_view, name='home'),
    path('artwork/<int:pk>/', artwork_detail_view, name='artwork-detail'),
    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('dashboard/', admin_dashboard_view, name='admin-dashboard'),
    path('verify/<uid>/<token>/', verify_email_view, name='verify-email'),
    path('forgot-password/', forgot_password_view, name='forgot-password'),
    path('reset-password/<uid>/<token>/', reset_password_view, name='reset-password'),

    # API Endpoints
    path('api/register/', RegisterView.as_view(), name='api-register'),
    path('api/login/', LoginView.as_view(), name='api-login'),
    
    # Admin API Endpoints
    path('api/admin/users/', AdminUserListView.as_view(), name='api-admin-users'),
    path('api/admin/users/<int:pk>/', AdminUserActionView.as_view(), name='api-admin-user-action'),
    path('api/admin/logs/', AdminAuditLogView.as_view(), name='api-admin-logs'),
    path('api/admin/stats/', DashboardStatsView.as_view(), name='api-admin-stats'),
    path('api/admin/export/', ExportUsersCSVView.as_view(), name='api-admin-export'),
    path('api/admin/change-password/', AdminPasswordChangeView.as_view(), name='api-admin-change-password'),
    path('api/admin/upload-avatar/', AdminAvatarUploadView.as_view(), name='api-admin-upload-avatar'),
    path('api/admin/artworks/', ArtworkListView.as_view(), name='api-admin-artworks'),
    path('api/admin/artworks/<int:pk>/', ArtworkDetailView.as_view(), name='api-admin-artwork-detail'),
    path('api/admin/artworks/<int:pk>/status/', ArtworkStatusUpdateView.as_view(), name='api-admin-artwork-status'),
]