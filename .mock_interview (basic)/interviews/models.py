# interviews/models.py

from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class InterviewSession(models.Model):
    role = models.CharField(max_length=100)
    seniority = models.CharField(max_length=50, default="mid")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.role} ({self.seniority}) - {self.id}"

class Question(models.Model):
    role = models.CharField(max_length=100)
    category = models.CharField(max_length=50, default="behavioral")  # behavioral|technical|system
    text = models.TextField()
    difficulty = models.IntegerField(default=1)

    def __str__(self):
        return f"[{self.category}] {self.text[:60]}..."

class Response(models.Model):
    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name="responses")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class FeedbackMetric(models.Model):
    response = models.OneToOneField(Response, on_delete=models.CASCADE, related_name="feedback")
    clarity_score = models.FloatField()      # 0-1
    confidence_score = models.FloatField()   # 0-1
    structure_score = models.FloatField()    # 0-1
    tips = models.JSONField(default=list)    # list of strings

    def overall(self):
        return round((self.clarity_score + self.confidence_score + self.structure_score) / 3, 3)
