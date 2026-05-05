# interviews/models.py

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator

User = get_user_model()

class InterviewSession(models.Model):
    role = models.CharField(max_length=100)
    seniority = models.CharField(max_length=50)
    question_count = models.PositiveIntegerField(
        default=10,
        validators=[MinValueValidator(1), MaxValueValidator(25)]
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resume_file = models.FileField(upload_to="resumes/", null=True, blank=True)

    def __str__(self):
        return f"Session {self.id} - {self.role} ({self.seniority})"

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

class VideoAnswer(models.Model):
    response = models.OneToOneField("Response", on_delete=models.CASCADE, related_name="video")
    video = models.FileField(upload_to="videos/")
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # If updating existing record, delete old file before saving new one
        if self.pk:
            old = VideoAnswer.objects.get(pk=self.pk)
            if old.video and old.video != self.video:
                old.video.delete(save=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Video for response {self.response.id}"

class VideoFeedback(models.Model):
    video = models.OneToOneField("VideoAnswer", on_delete=models.CASCADE, related_name="analysis")
    transcript = models.TextField(blank=True)
    speech_duration = models.FloatField(null=True)  # seconds
    words_per_minute = models.FloatField(null=True)
    pauses = models.IntegerField(default=0)

    def __str__(self):
        return f"Analysis for video {self.video.id}"
