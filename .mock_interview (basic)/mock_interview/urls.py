# mock_interview/urls.py

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("interviews.urls")),
    path("api/", include("interviews.urls_api")),
]
