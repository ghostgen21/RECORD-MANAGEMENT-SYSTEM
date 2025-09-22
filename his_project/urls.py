from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views  # Import auth views
from records import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('api/', include('records.urls')),
    
    # Add these authentication URLs
    path('login/', auth_views.LoginView.as_view(template_name='records/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/login/'), name='logout'),
]
