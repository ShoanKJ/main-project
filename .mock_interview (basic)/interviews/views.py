# interviews/views.py (API)

from rest_framework.views import APIView
from rest_framework.response import Response as DRFResponse
from rest_framework import status
from django.shortcuts import get_object_or_404, render
from .models import InterviewSession, Question, Response as Answer, FeedbackMetric
from .serializers import InterviewSessionSerializer, QuestionSerializer, ResponseSerializer, FeedbackMetricSerializer
from .services.question_bank import sample_questions
from analytics.feedback import compute_feedback

class StartSession(APIView):
    def post(self, request):
        role = request.data.get("role", "General Software Engineer")
        seniority = request.data.get("seniority", "mid")
        session = InterviewSession.objects.create(role=role, seniority=seniority, user=request.user if request.user.is_authenticated else None)
        # seed questions in DB
        for q in sample_questions(role, count=5):
            Question.objects.get_or_create(role=role, category=q["category"], text=q["text"])
        data = InterviewSessionSerializer(session).data
        return DRFResponse(data, status=status.HTTP_201_CREATED)

class ListQuestions(APIView):
    def get(self, request):
        role = request.query_params.get("role", "General Software Engineer")
        qs = Question.objects.filter(role=role)[:5]
        return DRFResponse(QuestionSerializer(qs, many=True).data)

class SubmitResponse(APIView):
    def post(self, request):
        session_id = request.data.get("session_id")
        question_id = request.data.get("question_id")
        answer_text = request.data.get("answer", "")

        session = get_object_or_404(InterviewSession, id=session_id)
        question = get_object_or_404(Question, id=question_id)

        resp = Answer.objects.create(session=session, question=question, answer=answer_text)
        fb = compute_feedback(answer_text)
        metric = FeedbackMetric.objects.create(
            response=resp,
            clarity_score=fb["clarity_score"],
            confidence_score=fb["confidence_score"],
            structure_score=fb["structure_score"],
            tips=fb["tips"],
        )
        return DRFResponse({
            "response": ResponseSerializer(resp).data,
            "feedback": FeedbackMetricSerializer(metric).data,
        }, status=status.HTTP_201_CREATED)

class SessionReport(APIView):
    def get(self, request, session_id: int):
        session = get_object_or_404(InterviewSession, id=session_id)
        responses = session.responses.select_related("question", "feedback").all()
        data = []
        for r in responses:
            data.append({
                "question": r.question.text,
                "answer": r.answer,
                "feedback": FeedbackMetricSerializer(r.feedback).data if hasattr(r, "feedback") else None,
            })
        # aggregate
        if responses:
            avg_clarity = sum(r.feedback.clarity_score for r in responses if hasattr(r, "feedback")) / len(responses)
            avg_conf = sum(r.feedback.confidence_score for r in responses if hasattr(r, "feedback")) / len(responses)
            avg_struct = sum(r.feedback.structure_score for r in responses if hasattr(r, "feedback")) / len(responses)
        else:
            avg_clarity = avg_conf = avg_struct = 0.0

        return DRFResponse({
            "session": InterviewSessionSerializer(session).data,
            "responses": data,
            "averages": {
                "clarity": round(avg_clarity, 3),
                "confidence": round(avg_conf, 3),
                "structure": round(avg_struct, 3),
            }
        })

def interview_page(request):
    # simple UI
    return render(request, "interviews/interview.html", {})
