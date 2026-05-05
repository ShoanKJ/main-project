# mock_interview/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from interviews.views import login_page, signup_page, SignupAPI, LoginAPI, interview_page, LogoutAPI
from interviews.views import VideoFeedbackView

urlpatterns = [
    path("", login_page, name="login"),
    path("login/", login_page, name="login_page"),
    path("signup/", signup_page, name="signup"),
    path("api/signup/", SignupAPI.as_view(), name="signup_api"),
    path("api/login/", LoginAPI.as_view(), name="login_api"),   # <-- add this
    path("api/logout/", LogoutAPI.as_view(), name="logout"),
    path("interview/", interview_page, name="interview"),       # <-- serve interview page
    path("api/video_feedback/<int:video_id>/", VideoFeedbackView.as_view()),
    path("admin/", admin.site.urls),
    path("api/", include("interviews.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

