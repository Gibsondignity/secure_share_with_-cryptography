from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('signup/', views.signup_view, name='signup'),
    path('password-reset/', views.custom_password_reset, name='password_reset'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard URL
    path('dashboard/', views.dashboard, name='dashboard'),
    path('upload/', views.upload_file, name='upload_file'),
    path('share/<int:file_id>/', views.share_file, name='share_file'),

    path('files/', views.uploaded_files, name='uploaded_files'),
    path('files/delete/<int:file_id>/', views.delete_file, name='delete_file'),
    path('folder/create/', views.create_folder, name='create_folder'),
    path('folder/<int:folder_id>/', views.view_folder, name='view_folder'),


    path('shared-files/', views.shared_files_view, name='shared_files'),
    path('shared/download/<int:share_id>/', views.download_shared_file, name='download_shared_file'),
    path('shared/remove/<int:share_id>/', views.remove_received_share, name='remove_received_share'),
    path('shared/revoke/<int:share_id>/', views.revoke_share, name='revoke_share'),

    path('ajax/search-users/', views.search_users, name='search_users'),
]
