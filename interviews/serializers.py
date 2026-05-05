# interviews/serializers.py

from rest_framework import serializers
from .models import InterviewSession, Question, Response, FeedbackMetric, VideoAnswer, VideoFeedback

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ["id", "role", "category", "text", "difficulty"]

class InterviewSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewSession
        fields = ["id", "role", "seniority", "question_count", "created_at", "user", "resume_file"]

class ResponseSerializer(serializers.ModelSerializer):
    video_url = serializers.SerializerMethodField()
    video_feedback = serializers.SerializerMethodField()

    class Meta:
        model = Response
        fields = ["id", "session", "question", "answer", "created_at", "video_url", "video_feedback"]

    def get_video_url(self, obj):
        video = getattr(obj, "video", None)
        return video.video.url if video and video.video else None

    def get_video_feedback(self, obj):
        video = getattr(obj, "video", None)
        if video and getattr(video, "analysis", None):
            return VideoFeedbackSerializer(video.analysis).data
        return None

class FeedbackMetricSerializer(serializers.ModelSerializer):
    overall = serializers.SerializerMethodField()

    class Meta:
        model = FeedbackMetric
        fields = ["clarity_score", "confidence_score", "structure_score", "tips", "overall"]

    def get_overall(self, obj):
        return obj.overall()

class VideoAnswerSerializer(serializers.ModelSerializer):
    video_url = serializers.SerializerMethodField()

    class Meta:
        model = VideoAnswer
        fields = ["id", "response", "video", "created_at", "video_url"]

    def get_video_url(self, obj):
        return obj.video.url if obj.video else None

class VideoFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoFeedback
        fields = ["transcript", "speech_duration", "words_per_minute", "pauses"]

