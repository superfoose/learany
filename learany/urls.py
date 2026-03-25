# urls.py (project level - add to your main urls.py)
from django.contrib import admin
from django.urls import path, include
from courses.views import robots_txt, ads_txt  # use the correct relative import depending on your app

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('courses.urls')),  # assuming your app is named 'courses'
    path('accounts/', include('allauth.urls')),  # Include allauth URLs,
    path("robots.txt", robots_txt),
    path("ads.txt", ads_txt),

]