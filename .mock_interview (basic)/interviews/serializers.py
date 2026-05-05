# interviews/serializers.py

from rest_framework import serializers
from .models import InterviewSession, Question, Response, FeedbackMetric

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ["id", "role", "category", "text", "difficulty"]

class InterviewSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewSession
        fields = ["id", "role", "seniority", "created_at", "updated_at", "user"]

class ResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Response
        fields = ["id", "session", "question", "answer", "created_at"]

class FeedbackMetricSerializer(serializers.ModelSerializer):
    overall = serializers.SerializerMethodField()

    class Meta:
        model = FeedbackMetric
        fields = ["clarity_score", "confidence_score", "structure_score", "tips", "overall"]

    def get_overall(self, obj):
        return obj.overall()
