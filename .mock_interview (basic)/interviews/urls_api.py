# interviews/urls_api.py

from django.urls import path
from .views import StartSession, ListQuestions, SubmitResponse, SessionReport

urlpatterns = [
    path("sessions/start/", StartSession.as_view(), name="start-session"),
    path("questions/", ListQuestions.as_view(), name="list-questions"),
    path("responses/", SubmitResponse.as_view(), name="submit-response"),
    path("sessions/<int:session_id>/report/", SessionReport.as_view(), name="session-report"),
]
