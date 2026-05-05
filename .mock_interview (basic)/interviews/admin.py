# interviews/admin.py

from django.contrib import admin
from .models import InterviewSession, Question, Response, FeedbackMetric

@admin.register(InterviewSession)
class InterviewSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "role", "seniority", "created_at", "user")

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "role", "category", "difficulty")
    search_fields = ("text", "role", "category")

@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ("id", "session", "question", "created_at")

@admin.register(FeedbackMetric)
class FeedbackMetricAdmin(admin.ModelAdmin):
    list_display = ("id", "response", "clarity_score", "confidence_score", "structure_score")
