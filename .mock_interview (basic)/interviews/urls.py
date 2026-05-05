# interviews/urls.py

from django.urls import path
from .views import interview_page

urlpatterns = [
    path("", interview_page, name="interview-page"),
]
