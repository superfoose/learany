# urls.py (project level - add to your main urls.py)
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('courses.urls')),  # assuming your app is named 'courses'
    path('accounts/', include('allauth.urls')),  # Include allauth URLs,

]