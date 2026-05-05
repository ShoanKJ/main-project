# interviews/urls.py

from django.urls import path
from .views import (
    interview_page, StartSession, ListQuestions, SubmitResponse,
    SessionReport, UploadVideoView, ListSessions, upload_resume,
    ChatNextQuestion, ChatSubmitAnswer,
)

urlpatterns = [
    path("", interview_page, name="interview-page"),
    path("sessions/start/", StartSession.as_view(), name="start-session"),
    path("sessions/<int:session_id>/report/", SessionReport.as_view(), name="session-report"),
    path("sessions/", ListSessions.as_view(), name="list-sessions"),
    path("questions/", ListQuestions.as_view(), name="list-questions"),
    path("responses/", SubmitResponse.as_view(), name="submit-response"),
    path("upload_video/", UploadVideoView.as_view(), name="upload_video"),
    path("upload_resume/", upload_resume, name="upload_resume"),
    # Chat mode
    path("chat/next/<int:session_id>/", ChatNextQuestion.as_view(), name="chat-next"),
    path("chat/submit/", ChatSubmitAnswer.as_view(), name="chat-submit"),
]

