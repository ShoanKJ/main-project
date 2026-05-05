# interviews/views.py

from rest_framework.views import APIView
from rest_framework.response import Response as DRFResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.response import Response

import os

from .models import (
    InterviewSession,
    Question,
    Response as Answer,
    FeedbackMetric,
    VideoAnswer,
    VideoFeedback,
)
from .serializers import (
    InterviewSessionSerializer,
    QuestionSerializer,
    ResponseSerializer,
    FeedbackMetricSerializer,
    VideoAnswerSerializer,
    VideoFeedbackSerializer,
)
from .services.question_bank import sample_questions
from analytics.feedback import compute_feedback
from analytics.ai_feedback import evaluate_with_ai
from .utils import analyze_video


def login_page(request):
    return render(request, "login.html")
    # or "interviews/login.html" if you nested it

def signup_page(request):
    return render(request, "signup.html")
    # if you nested it under interviews/, use "interviews/signup.html"

class SignupAPI(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        name = request.data.get("name")
        email = request.data.get("email")
        password = request.data.get("password")

        if User.objects.filter(username=email).exists():
            return DRFResponse({"success": False, "message": "User already exists"}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(username=email, email=email, password=password, first_name=name)
        return DRFResponse({"success": True}, status=status.HTTP_201_CREATED)

class LoginAPI(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return DRFResponse({"success": True}, status=status.HTTP_200_OK)
        else:
            return DRFResponse({"success": False, "message": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

@method_decorator(csrf_exempt, name='dispatch')
class LogoutAPI(APIView):
    def post(self, request):
        logout(request)
        return Response({"success": True}, status=status.HTTP_200_OK)

# ---------------------------
# Question APIs
# ---------------------------



SENIORITY_DIFFICULTY = {"junior": 1, "mid": 2, "senior": 3}


def _sanitize_question_count(raw_value, default=10):
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        value = default
    return max(1, min(25, value))


def _session_running_score(session):
    feedback_rows = FeedbackMetric.objects.filter(response__session=session)
    if not feedback_rows.exists():
        return 0
    avg = sum(row.overall() for row in feedback_rows) / feedback_rows.count()
    return round(avg * 100)

class ListQuestions(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        role = request.query_params.get("role", "General Software Engineer")
        seniority = request.query_params.get("seniority", "mid")
        count = _sanitize_question_count(request.query_params.get("count"), default=10)
        difficulty = SENIORITY_DIFFICULTY.get(seniority.lower(), 2)
        qs = Question.objects.filter(role__iexact=role, difficulty=difficulty)[:count]
        return DRFResponse(QuestionSerializer(qs, many=True).data)


# ---------------------------
# Session APIs
# ---------------------------

class StartSession(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        role = request.data.get("role", "General Software Engineer")
        seniority = request.data.get("seniority", "mid")
        question_count = _sanitize_question_count(request.data.get("question_count"), default=10)

        session = InterviewSession.objects.create(
            role=role,
            seniority=seniority,
            question_count=question_count,
            user=request.user if request.user.is_authenticated else None
        )

        # Ensure enough questions exist for this role/seniority bucket.
        difficulty = SENIORITY_DIFFICULTY.get(seniority.lower(), 2)
        existing_count = Question.objects.filter(role__iexact=role, difficulty=difficulty).count()
        needed = max(0, question_count - existing_count)
        if needed:
            for q in sample_questions(role, seniority=seniority, count=needed):
                Question.objects.create(
                    role=role,
                    category=q["category"],
                    text=q["text"],
                    difficulty=q.get("difficulty", difficulty),
                )

        return DRFResponse(
            InterviewSessionSerializer(session).data,
            status=status.HTTP_201_CREATED
        )


class ListSessions(APIView):
    def get(self, request):
        qs = InterviewSession.objects.all().order_by("-id")
        if request.user.is_authenticated:
            qs = qs.filter(user=request.user)
        return DRFResponse(InterviewSessionSerializer(qs, many=True).data)


# ---------------------------
# Response APIs
# ---------------------------

class SubmitResponse(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        session_id = request.data.get("session_id")
        question_id = request.data.get("question_id")
        answer_text = request.data.get("answer", "")

        session = get_object_or_404(InterviewSession, id=session_id)
        question = get_object_or_404(Question, id=question_id)

        # One response per question/session
        resp, created = Answer.objects.update_or_create(
            session=session,
            question=question,
            defaults={"answer": answer_text}
        )

        fb = compute_feedback(answer_text)

        # One feedback metric per response
        metric, _ = FeedbackMetric.objects.update_or_create(
            response=resp,
            defaults={
                "clarity_score": fb["clarity_score"],
                "confidence_score": fb["confidence_score"],
                "structure_score": fb["structure_score"],
                "tips": fb["tips"],
            }
        )

        return DRFResponse({
            "response": ResponseSerializer(resp).data,
            "feedback": FeedbackMetricSerializer(metric).data,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class SessionReport(APIView):
    permission_classes = [AllowAny]

    def get(self, request, session_id: int):
        session = get_object_or_404(InterviewSession, id=session_id)
        responses = session.responses.select_related("question", "feedback").all()

        data = []
        feedback_responses = []

        for r in responses:
            resp_data = ResponseSerializer(r).data
            resp_data["question_text"] = r.question.text

            if hasattr(r, 'feedback'):
                try:
                    resp_data["feedback"] = FeedbackMetricSerializer(r.feedback).data
                    feedback_responses.append(r)
                except Exception:
                    resp_data["feedback"] = None
            else:
                resp_data["feedback"] = None

            data.append(resp_data)

        # Compute averages
        if feedback_responses:
            avg_clarity = sum(r.feedback.clarity_score for r in feedback_responses) / len(feedback_responses)
            avg_conf = sum(r.feedback.confidence_score for r in feedback_responses) / len(feedback_responses)
            avg_struct = sum(r.feedback.structure_score for r in feedback_responses) / len(feedback_responses)
        else:
            avg_clarity = avg_conf = avg_struct = 0.0

        return DRFResponse({
            "session": InterviewSessionSerializer(session).data,
            "responses": data,
            "averages": {
                "clarity": round(avg_clarity, 3),
                "confidence": round(avg_conf, 3),
                "structure": round(avg_struct, 3),
            },
            # ✅ Include resume file
            "resume_file": session.resume_file.url if session.resume_file else None,
        })


# ---------------------------
# Video APIs
# ---------------------------

class UploadVideoView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response_id = request.POST.get("response")
        video_file = request.FILES.get("video")

        if not response_id or not video_file:
            return DRFResponse({"error": "Missing response or video"}, status=status.HTTP_400_BAD_REQUEST)

        response = get_object_or_404(Answer, id=response_id)

        # Overwrite if video already exists
        video_answer, _ = VideoAnswer.objects.update_or_create(
            response=response,
            defaults={"video": video_file}
        )

        analysis_data = analyze_video(video_answer.video.path)
        VideoFeedback.objects.update_or_create(
            video=video_answer,
            defaults=analysis_data
        )

        return DRFResponse(VideoAnswerSerializer(video_answer).data, status=status.HTTP_201_CREATED)


class VideoFeedbackView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, video_id: int):
        video = get_object_or_404(VideoAnswer, id=video_id)
        feedback = get_object_or_404(VideoFeedback, video=video)
        return DRFResponse(VideoFeedbackSerializer(feedback).data)


# ---------------------------
# Page View
# ---------------------------

@login_required(login_url='/login/')
@ensure_csrf_cookie
def interview_page(request):
    return render(request, "interviews/interview.html", {})

@csrf_exempt
def upload_resume(request):
    if request.method == "POST":
        resume_file = request.FILES.get("resume")
        session_id = request.POST.get("session_id")

        if not resume_file or not session_id:
            return JsonResponse({"error": "Missing resume or session_id"}, status=400)

        try:
            session = InterviewSession.objects.get(id=session_id)
        except InterviewSession.DoesNotExist:
            return JsonResponse({"error": "Session not found"}, status=404)

        session.resume_file = resume_file
        session.save()

        return JsonResponse({"file": session.resume_file.url})

    return JsonResponse({"error": "Invalid request method"}, status=405)


# ---------------------------
# Chat Mode APIs
# ---------------------------

class ChatNextQuestion(APIView):
    """Returns the next unanswered question for conversational mode."""
    permission_classes = [AllowAny]

    def get(self, request, session_id):
        session = get_object_or_404(InterviewSession, id=session_id)
        difficulty = SENIORITY_DIFFICULTY.get(session.seniority.lower(), 2)
        answered_ids = Answer.objects.filter(session=session).values_list("question_id", flat=True)
        base_qs = Question.objects.filter(role__iexact=session.role, difficulty=difficulty).order_by("id")
        selected_ids = list(base_qs.values_list("id", flat=True)[:session.question_count])
        selected_qs = Question.objects.filter(id__in=selected_ids).order_by("id")
        next_question = selected_qs.exclude(id__in=answered_ids).first()

        total = len(selected_ids)
        answered = Answer.objects.filter(session=session, question_id__in=selected_ids).count()

        if next_question:
            return DRFResponse({
                "done": False,
                "question": QuestionSerializer(next_question).data,
                "progress": {"answered": answered, "total": total},
                "session_score": _session_running_score(session),
            })
        else:
            return DRFResponse({
                "done": True,
                "message": "All questions answered! Great job!",
                "progress": {"answered": answered, "total": total},
                "session_score": _session_running_score(session),
            })


class ChatSubmitAnswer(APIView):
    """Submit answer in chat mode — returns feedback + next question."""
    permission_classes = [AllowAny]

    def post(self, request):
        session_id = request.data.get("session_id")
        question_id = request.data.get("question_id")
        answer_text = request.data.get("answer", "")

        session = get_object_or_404(InterviewSession, id=session_id)
        question = get_object_or_404(Question, id=question_id)

        # Save the response
        resp, created = Answer.objects.update_or_create(
            session=session,
            question=question,
            defaults={"answer": answer_text},
        )

        # Compute feedback
        fb = compute_feedback(answer_text)
        metric, _ = FeedbackMetric.objects.update_or_create(
            response=resp,
            defaults={
                "clarity_score": fb["clarity_score"],
                "confidence_score": fb["confidence_score"],
                "structure_score": fb["structure_score"],
                "tips": fb["tips"],
            },
        )

        # Get next question (filtered by seniority difficulty)
        difficulty = SENIORITY_DIFFICULTY.get(session.seniority.lower(), 2)
        answered_ids = Answer.objects.filter(session=session).values_list("question_id", flat=True)
        base_qs = Question.objects.filter(role__iexact=session.role, difficulty=difficulty).order_by("id")
        selected_ids = list(base_qs.values_list("id", flat=True)[:session.question_count])
        selected_qs = Question.objects.filter(id__in=selected_ids).order_by("id")
        next_question = selected_qs.exclude(id__in=answered_ids).first()

        total = len(selected_ids)
        answered = Answer.objects.filter(session=session, question_id__in=selected_ids).count()

        is_done = next_question is None

        # Per-answer correctness evaluation (AI first, heuristic fallback)
        per_answer = {
            "verdict": "Partially Correct",
            "score": round(metric.overall() * 100),
            "correct_answer": "",
            "explanation": "",
            "improvement": "",
        }
        try:
            ai_eval_list = evaluate_with_ai(
                [{"question": question.text, "answer": answer_text, "category": question.category}],
                session.role,
                session.seniority,
            )
            if ai_eval_list and isinstance(ai_eval_list, list):
                ai_eval = ai_eval_list[0]
                per_answer["verdict"] = ai_eval.get("verdict") or per_answer["verdict"]
                per_answer["score"] = int(ai_eval.get("score", per_answer["score"]))
                per_answer["correct_answer"] = ai_eval.get("correct_answer", "")
                per_answer["explanation"] = ai_eval.get("explanation", "")
                per_answer["improvement"] = ai_eval.get("improvement", "")
        except Exception:
            pass

        if not per_answer["correct_answer"]:
            # Fallback only if AI did not provide an ideal answer
            per_answer["correct_answer"] = "A stronger answer should include a direct definition, concrete example, and clear trade-offs."

        result = {
            "response_id": resp.id,
            "next_question": QuestionSerializer(next_question).data if next_question else None,
            "done": is_done,
            "progress": {"answered": answered, "total": total},
            "feedback": FeedbackMetricSerializer(metric).data,
            "answer_review": per_answer,
            "session_score": _session_running_score(session),
        }

        # If interview is done, build a comprehensive end-of-session summary
        if is_done:
            try:
                responses = list(session.responses.select_related("question").all())
                print(f"[SUMMARY] Building summary for session {session_id}, {len(responses)} responses")
                summary_items = []
                all_tips = []
                total_score = 0

                # Prepare Q&A pairs for AI evaluation
                qa_pairs = []
                for r in responses:
                    qa_pairs.append({
                        "question": r.question.text,
                        "answer": r.answer,
                        "category": r.question.category,
                    })

                # Call AI to evaluate all answers
                print(f"[SUMMARY] Calling AI with {len(qa_pairs)} pairs...")
                ai_results = evaluate_with_ai(qa_pairs, session.role, session.seniority)
                print(f"[SUMMARY] AI results: {ai_results is not None}")

                for idx, r in enumerate(responses):
                    # Get heuristic feedback scores
                    fb_data = None
                    overall = 0
                    try:
                        fb_obj = r.feedback
                        overall = fb_obj.overall()
                        fb_data = {
                            "clarity_score": fb_obj.clarity_score,
                            "confidence_score": fb_obj.confidence_score,
                            "structure_score": fb_obj.structure_score,
                            "overall": overall,
                            "tips": fb_obj.tips,
                        }
                        all_tips.extend(fb_obj.tips)
                    except Exception as e:
                        print(f"[SUMMARY] Feedback error for Q{idx+1}: {e}")

                    # Get AI evaluation for this question
                    ai_eval = None
                    if ai_results and idx < len(ai_results):
                        ai_eval = ai_results[idx]
                        # Use AI score as the primary score
                        overall = ai_eval["score"] / 100.0

                    pct = round(overall * 100)

                    # Use AI verdict if available, otherwise use heuristic
                    if ai_eval:
                        verdict = ai_eval["verdict"]
                    else:
                        if pct >= 80:
                            verdict = "Excellent"
                        elif pct >= 60:
                            verdict = "Good"
                        elif pct >= 40:
                            verdict = "Needs Improvement"
                        else:
                            verdict = "Poor"

                    total_score += overall

                    item = {
                        "number": idx + 1,
                        "question": r.question.text,
                        "category": r.question.category,
                        "answer": r.answer,
                        "scores": fb_data,
                        "overall_pct": pct,
                        "verdict": verdict,
                    }

                    # Add AI evaluation data
                    if ai_eval:
                        item["ai_feedback"] = {
                            "explanation": ai_eval.get("explanation", ""),
                            "correct_answer": ai_eval.get("correct_answer", ""),
                            "improvement": ai_eval.get("improvement", ""),
                        }

                    summary_items.append(item)
                    print(f"[SUMMARY] Q{idx+1}: verdict={verdict}, pct={pct}")

                count = max(len(summary_items), 1)
                avg_overall = round((total_score / count) * 100)

                # Determine overall grade
                if avg_overall >= 80:
                    grade = "A"
                    grade_label = "Excellent"
                elif avg_overall >= 65:
                    grade = "B"
                    grade_label = "Good"
                elif avg_overall >= 50:
                    grade = "C"
                    grade_label = "Average"
                elif avg_overall >= 35:
                    grade = "D"
                    grade_label = "Needs Improvement"
                else:
                    grade = "F"
                    grade_label = "Poor"

                # Collect AI improvement tips
                ai_tips = []
                if ai_results:
                    for ev in ai_results:
                        imp = ev.get("improvement", "")
                        if imp and imp not in ai_tips:
                            ai_tips.append(imp)

                unique_tips = ai_tips if ai_tips else list(dict.fromkeys(all_tips))

                result["summary"] = {
                    "items": summary_items,
                    "overall_score": avg_overall,
                    "grade": grade,
                    "grade_label": grade_label,
                    "total_questions": len(summary_items),
                    "tips": unique_tips[:6],
                    "ai_powered": bool(ai_results),
                }
                print(f"[SUMMARY] Done! Grade: {grade}, Score: {avg_overall}%")

            except Exception as e:
                import traceback
                print(f"[SUMMARY ERROR] {e}")
                traceback.print_exc()

        return DRFResponse(result, status=status.HTTP_200_OK)
