import random
import string
import json
import re
import os
import requests

from django.conf import settings
from django.core.files.storage import default_storage
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import AttemptAnswer, Option, Question, Quiz, QuizAttempt
from .serializers import (
    LoginSerializer,
    QuestionDisplaySerializer,
    QuizAttemptSerializer,
    QuizCreateSerializer,
    RegisterSerializer,
)


def home_page(request):
    return render(request, "index.html")


def signup_page(request):
    return render(request, "signup.html")


def login_page(request):
    return render(request, "login.html")


def profile_page(request):
    return render(request, "profile.html")


@never_cache
def dashboard_page(request):
    return render(request, "dashboard.html")


def host_quiz_page(request):
    return render(request, "host_quiz.html")


def join_quiz_page(request):
    return render(request, "join_quiz.html")


def take_quiz_page(request):
    return render(request, "take_quiz.html")


def host_results_page(request):
    return render(request, "host_results.html")


class AuthViewSet(viewsets.ViewSet):
    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def signup(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "message": "User created",
                "token": token.key,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "phone": user.phone,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def login(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "message": "Login successful",
                "token": token.key,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def me(self, request):
        user = request.user
        profile_photo = request.build_absolute_uri(user.profile_photo.url) if user.profile_photo else ""
        return Response(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "phone": user.phone,
                "profile_photo": profile_photo,
            }
        )

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated], url_path="session-token")
    def session_token(self, request):
        token, _ = Token.objects.get_or_create(user=request.user)
        return Response({"token": token.key}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"], permission_classes=[IsAuthenticated], url_path="upload-profile-photo")
    def upload_profile_photo(self, request):
        image_file = request.FILES.get("image")
        if not image_file:
            return Response({"detail": "Image file is required."}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        user.profile_photo = image_file
        user.save(update_fields=["profile_photo"])
        profile_photo = request.build_absolute_uri(user.profile_photo.url)
        return Response({"profile_photo": profile_photo}, status=status.HTTP_200_OK)


class QuizViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @staticmethod
    def _generate_code(length=6):
        while True:
            code = "".join(random.choices(string.digits, k=length))
            if not Quiz.objects.filter(code=code).exists():
                return code

    def _store_question_image(self, image_file):
        filename = default_storage.save(f"question_images/{image_file.name}", image_file)
        return settings.MEDIA_URL + filename

    def _quiz_payload(self, quiz):
        questions = list(quiz.questions.prefetch_related("options").all())
        if quiz.shuffle_questions:
            random.shuffle(questions)

        serialized_questions = []
        for question in questions:
            options = list(question.options.all())
            if quiz.shuffle_options:
                random.shuffle(options)

            q_data = QuestionDisplaySerializer(question).data
            q_data["options"] = [{"id": option.id, "text": option.text} for option in options]
            serialized_questions.append(q_data)

        return {
            "title": quiz.title,
            "code": quiz.code,
            "is_active": quiz.is_active,
            "allow_multiple_attempts": quiz.allow_multiple_attempts,
            "shuffle_questions": quiz.shuffle_questions,
            "shuffle_options": quiz.shuffle_options,
            "questions": serialized_questions,
        }

    @staticmethod
    def _extract_json_object(text):
        if not text:
            return None
        text = text.strip()
        try:
            return json.loads(text)
        except Exception:
            pass

        code_block = re.search(r"```json\s*(\{[\s\S]*\})\s*```", text, re.IGNORECASE)
        if code_block:
            try:
                return json.loads(code_block.group(1))
            except Exception:
                pass

        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last != -1 and last > first:
            try:
                return json.loads(text[first : last + 1])
            except Exception:
                return None
        return None

    @staticmethod
    def _pick_supported_gemini_model(api_key):
        list_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        try:
            res = requests.get(list_url, timeout=20)
            payload = res.json()
        except Exception:
            return None
        if res.status_code >= 400:
            return None

        models = payload.get("models", [])
        candidates = []
        for model in models:
            name = model.get("name", "")
            methods = model.get("supportedGenerationMethods", []) or []
            if "generateContent" not in methods:
                continue
            lower_name = name.lower()
            if "gemini" not in lower_name:
                continue
            if "flash" in lower_name:
                priority = 0
            elif "pro" in lower_name:
                priority = 1
            else:
                priority = 2
            candidates.append((priority, name))

        if not candidates:
            return None
        candidates.sort(key=lambda x: (x[0], x[1]))
        return candidates[0][1]

    @action(detail=False, methods=["post"], url_path="generate-ai")
    def generate_ai_quiz(self, request):
        gemini_key = settings.__dict__.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", "")
        groq_key = settings.__dict__.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY", "")
        provider = (request.data.get("provider") or "").strip().lower()
        api_key = (request.data.get("api_key") or "").strip()

        topic = (request.data.get("topic") or "").strip()
        difficulty = (request.data.get("difficulty") or "medium").strip().lower()
        question_count = int(request.data.get("question_count") or 5)
        allow_multiple = bool(request.data.get("allow_multiple_attempts", False))
        if not topic:
            return Response({"detail": "Topic is required."}, status=status.HTTP_400_BAD_REQUEST)
        if question_count < 1 or question_count > 30:
            return Response({"detail": "question_count must be between 1 and 30."}, status=status.HTTP_400_BAD_REQUEST)

        prompt = f"""
Generate a quiz JSON only.
Topic: {topic}
Difficulty: {difficulty}
Questions: {question_count}

Return STRICT JSON with this schema:
{{
  "title": "string",
  "shuffle_questions": true,
  "shuffle_options": true,
  "allow_multiple_attempts": {str(allow_multiple).lower()},
  "questions": [
    {{
      "text": "string",
      "image_url": "",
      "points": 1,
      "question_type": "single or multiple",
      "options": [
        {{"text":"string","is_correct":true/false}}
      ]
    }}
  ]
}}

Rules:
- At least 4 options per question.
- For question_type=single, exactly one correct option.
- For question_type=multiple, at least two correct options.
- Keep image_url empty string.
- No markdown. Output valid JSON only.
"""
        model_name = self._pick_supported_gemini_model(api_key) or "models/gemini-2.0-flash"
        def call_gemini(key):
            selected_model = self._pick_supported_gemini_model(key) or "models/gemini-2.0-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/{selected_model}:generateContent?key={key}"
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            resp = requests.post(url, json=payload, timeout=40)
            data = resp.json()
            if resp.status_code >= 400:
                message = data.get("error", {}).get("message", "Gemini provider error")
                return None, {"detail": message, "model_used": selected_model}
            try:
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text, {"model_used": selected_model, "provider": "gemini"}
            except Exception:
                return None, {"detail": "Invalid Gemini response format.", "model_used": selected_model}

        def call_groq(key):
            groq_model = request.data.get("model") or "llama-3.3-70b-versatile"
            url = "https://api.groq.com/openai/v1/chat/completions"
            payload = {
                "model": groq_model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": "Return only valid JSON with no markdown."},
                    {"role": "user", "content": prompt},
                ],
            }
            resp = requests.post(
                url,
                json=payload,
                timeout=40,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            )
            data = resp.json()
            if resp.status_code >= 400:
                message = data.get("error", {}).get("message", "Groq provider error")
                return None, {"detail": message, "model_used": groq_model}
            try:
                text = data["choices"][0]["message"]["content"]
                return text, {"model_used": groq_model, "provider": "groq"}
            except Exception:
                return None, {"detail": "Invalid Groq response format.", "model_used": groq_model}

        ai_text = None
        meta = {}
        errors = []
        try:
            if provider == "groq":
                key = api_key or groq_key
                if not key:
                    return Response({"detail": "Missing GROQ_API_KEY. Add it in .env or send api_key."}, status=status.HTTP_400_BAD_REQUEST)
                ai_text, meta = call_groq(key)
                if not ai_text:
                    return Response(meta, status=status.HTTP_400_BAD_REQUEST)
            elif provider == "gemini":
                key = api_key or gemini_key
                if not key:
                    return Response({"detail": "Missing GEMINI_API_KEY. Add it in .env or send api_key."}, status=status.HTTP_400_BAD_REQUEST)
                ai_text, meta = call_gemini(key)
                if not ai_text:
                    return Response(meta, status=status.HTTP_400_BAD_REQUEST)
            else:
                # Auto mode: prefer Groq first (user quota issue on Gemini), fallback Gemini.
                if groq_key:
                    ai_text, meta = call_groq(groq_key)
                    if not ai_text:
                        errors.append(meta)
                if not ai_text and gemini_key:
                    ai_text, meta = call_gemini(gemini_key)
                    if not ai_text:
                        errors.append(meta)
                if not ai_text and api_key:
                    ai_text, meta = call_groq(api_key)
                    if not ai_text:
                        errors.append(meta)
                if not ai_text:
                    return Response(
                        {
                            "detail": "AI generation failed on all configured providers.",
                            "errors": errors,
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
        except Exception:
            return Response({"detail": "AI request failed."}, status=status.HTTP_502_BAD_GATEWAY)

        quiz_json = self._extract_json_object(ai_text)
        if not isinstance(quiz_json, dict):
            return Response({"detail": "AI did not return valid quiz JSON."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = QuizCreateSerializer(data=quiz_json)
        if not serializer.is_valid():
            return Response(
                {"detail": "Generated quiz failed validation.", "errors": serializer.errors, "raw_text": ai_text},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"generated_quiz": serializer.validated_data, **meta}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"], url_path="create")
    def create_quiz(self, request):
        serializer = QuizCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        quiz = Quiz.objects.create(
            host=request.user,
            title=payload["title"],
            code=self._generate_code(),
            shuffle_questions=payload.get("shuffle_questions", False),
            shuffle_options=payload.get("shuffle_options", False),
            allow_multiple_attempts=payload.get("allow_multiple_attempts", False),
        )

        for q_index, question_data in enumerate(payload["questions"]):
            options_data = question_data.pop("options")
            question = Question.objects.create(quiz=quiz, order=q_index, **question_data)
            for o_index, option_data in enumerate(options_data):
                Option.objects.create(question=question, order=o_index, **option_data)

        return Response(
            {
                "message": "Quiz created successfully",
                "quiz_id": quiz.id,
                "title": quiz.title,
                "code": quiz.code,
                "is_active": quiz.is_active,
                "allow_multiple_attempts": quiz.allow_multiple_attempts,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"], url_path="upload-question-image")
    def upload_question_image(self, request):
        image_file = request.FILES.get("image")
        if not image_file:
            return Response({"detail": "Image file is required."}, status=status.HTTP_400_BAD_REQUEST)

        image_url = self._store_question_image(image_file)
        absolute_url = request.build_absolute_uri(image_url)
        return Response({"image_url": absolute_url}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="dashboard-summary")
    def dashboard_summary(self, request):
        hosted = Quiz.objects.filter(host=request.user).order_by("-created_at")[:5]
        joined = QuizAttempt.objects.select_related("quiz").filter(participant=request.user).order_by("-submitted_at")[:5]

        return Response(
            {
                "recent_hosted": [
                    {
                        "title": quiz.title,
                        "code": quiz.code,
                        "is_active": quiz.is_active,
                        "allow_multiple_attempts": quiz.allow_multiple_attempts,
                        "submitted_count": quiz.attempts.count(),
                        "created_at": quiz.created_at,
                    }
                    for quiz in hosted
                ],
                "recent_joined": [
                    {
                        "title": attempt.quiz.title,
                        "code": attempt.quiz.code,
                        "attempt_count": attempt.attempt_count,
                        "caught_violation": attempt.caught_violation,
                        "violation_reason": attempt.violation_reason,
                        "score": attempt.score,
                        "total_questions": attempt.total_questions,
                        "total_points": attempt.total_points,
                        "percentage": round((attempt.score / attempt.total_points) * 100, 2) if attempt.total_points else 0,
                        "submitted_at": attempt.submitted_at,
                    }
                    for attempt in joined
                ],
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["get"], url_path=r"joined-summary/(?P<code>[^/.]+)")
    def joined_summary(self, request, code=None):
        attempt = (
            QuizAttempt.objects.select_related("quiz")
            .prefetch_related("answers")
            .filter(quiz__code=code, participant=request.user)
            .first()
        )
        if not attempt:
            return Response({"detail": "No attempt found for this quiz."}, status=status.HTTP_404_NOT_FOUND)

        correct_count = attempt.answers.filter(is_correct=True).count()
        wrong_count = max(attempt.total_questions - correct_count, 0)
        percentage = round((attempt.score / attempt.total_points) * 100, 2) if attempt.total_points else 0

        return Response(
            {
                "title": attempt.quiz.title,
                "code": attempt.quiz.code,
                "is_active": attempt.quiz.is_active,
                "attempt_count": attempt.attempt_count,
                "caught_violation": attempt.caught_violation,
                "violation_reason": attempt.violation_reason,
                "score": attempt.score,
                "total_points": attempt.total_points,
                "total_questions": attempt.total_questions,
                "percentage": percentage,
                "correct_answers": correct_count,
                "wrong_answers": wrong_count,
                "submitted_at": attempt.submitted_at,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["get"], url_path=r"take/(?P<code>[^/.]+)")
    def take_quiz(self, request, code=None):
        quiz = Quiz.objects.prefetch_related("questions__options").filter(code=code).first()
        if not quiz:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        if not quiz.is_active:
            return Response(
                {"detail": "Host finished the quiz. This quiz is closed now."},
                status=status.HTTP_403_FORBIDDEN,
            )
        user_attempt = QuizAttempt.objects.filter(quiz=quiz, participant=request.user).first()
        if not quiz.allow_multiple_attempts:
            attempted = QuizAttempt.objects.filter(quiz=quiz, participant=request.user, answers__isnull=False).exists()
            if attempted:
                return Response(
                    {"detail": "You have already submitted this quiz. Retake is disabled by host."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        payload = self._quiz_payload(quiz)
        payload["attempt_count"] = user_attempt.attempt_count if user_attempt else 0
        return Response(payload, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path=r"status/(?P<code>[^/.]+)")
    def quiz_status(self, request, code=None):
        quiz = Quiz.objects.filter(code=code).first()
        if not quiz:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "code": quiz.code,
                "title": quiz.title,
                "is_active": quiz.is_active,
                "finished_at": quiz.finished_at,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"], url_path="submit")
    def submit_quiz(self, request):
        code = request.data.get("code", "").strip()
        answers = request.data.get("answers", [])
        violation_event = bool(request.data.get("violation_event", False))
        violation_reason = (request.data.get("violation_reason") or "").strip()

        quiz = Quiz.objects.prefetch_related("questions__options").filter(code=code).first()
        if not quiz:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)

        existing_attempt = QuizAttempt.objects.filter(quiz=quiz, participant=request.user).first()
        if existing_attempt and existing_attempt.answers.exists() and not quiz.allow_multiple_attempts:
            return Response(
                {"detail": "Retake is disabled for this quiz. You can submit only one attempt."},
                status=status.HTTP_403_FORBIDDEN,
            )

        question_map = {q.id: q for q in quiz.questions.all()}
        answer_map = {item.get("question_id"): item.get("selected_option_ids", []) for item in answers}

        total_questions = len(question_map)
        total_points = sum(question.points for question in question_map.values())
        score = 0
        evaluated_answers = []

        for question_id, question in question_map.items():
            selected_ids = answer_map.get(question_id, [])
            if not isinstance(selected_ids, list):
                selected_ids = []

            valid_selected = sorted(
                [
                    opt_id
                    for opt_id in selected_ids
                    if question.options.filter(id=opt_id).exists()
                ]
            )
            correct_ids = sorted(list(question.options.filter(is_correct=True).values_list("id", flat=True)))

            is_correct = valid_selected == correct_ids
            if is_correct:
                score += question.points

            evaluated_answers.append(
                {
                    "question": question,
                    "selected_option_ids": valid_selected,
                    "is_correct": is_correct,
                }
            )

        attempt, _ = QuizAttempt.objects.get_or_create(quiz=quiz, participant=request.user)
        had_previous_answers = attempt.answers.exists()
        previous_score = attempt.score
        previous_total_questions = attempt.total_questions
        previous_total_points = attempt.total_points
        new_attempt_count = (attempt.attempt_count or 0) + 1

        # For multiple-attempt quizzes, keep user's best attempt only.
        if quiz.allow_multiple_attempts and had_previous_answers and previous_score >= score:
            attempt.attempt_count = new_attempt_count
            attempt.caught_violation = violation_event
            attempt.violation_reason = violation_reason if violation_event else ""
            attempt.save(update_fields=["attempt_count", "caught_violation", "violation_reason", "submitted_at"])
            previous_percentage = round((previous_score / previous_total_points) * 100, 2) if previous_total_points else 0
            return Response(
                {
                    "message": "Quiz submitted. Best score retained.",
                    "quiz_is_active": quiz.is_active,
                    "attempt_count": attempt.attempt_count,
                    "caught_violation": attempt.caught_violation,
                    "violation_reason": attempt.violation_reason,
                    "score": previous_score,
                    "total_questions": previous_total_questions,
                    "total_points": previous_total_points,
                    "percentage": previous_percentage,
                    "latest_score": score,
                    "best_retained": True,
                },
                status=status.HTTP_200_OK,
            )

        attempt.answers.all().delete()
        for item in evaluated_answers:
            AttemptAnswer.objects.create(
                attempt=attempt,
                question=item["question"],
                selected_option_ids=item["selected_option_ids"],
                is_correct=item["is_correct"],
            )

        attempt.attempt_count = new_attempt_count
        attempt.caught_violation = violation_event
        attempt.violation_reason = violation_reason if violation_event else ""
        attempt.score = score
        attempt.total_questions = total_questions
        attempt.total_points = total_points
        attempt.save()

        percentage = round((score / total_points) * 100, 2) if total_points else 0

        return Response(
            {
                "message": "Quiz submitted",
                "quiz_is_active": quiz.is_active,
                "attempt_count": attempt.attempt_count,
                "caught_violation": attempt.caught_violation,
                "violation_reason": attempt.violation_reason,
                "score": score,
                "total_questions": total_questions,
                "total_points": total_points,
                "percentage": percentage,
                "best_retained": False,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"], url_path=r"finish/(?P<code>[^/.]+)")
    def finish_quiz(self, request, code=None):
        quiz = Quiz.objects.filter(code=code, host=request.user).first()
        if not quiz:
            return Response(
                {"detail": "Quiz not found or you are not the host."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not quiz.is_active:
            return Response(
                {"message": "Quiz already finished.", "code": quiz.code, "is_active": False},
                status=status.HTTP_200_OK,
            )

        quiz.is_active = False
        quiz.finished_at = timezone.now()
        quiz.save(update_fields=["is_active", "finished_at"])

        return Response(
            {
                "message": "Quiz finished. New participants cannot join now.",
                "code": quiz.code,
                "is_active": quiz.is_active,
                "finished_at": quiz.finished_at,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["get"], url_path=r"host-results/(?P<code>[^/.]+)")
    def host_results(self, request, code=None):
        quiz = Quiz.objects.filter(code=code, host=request.user).first()
        if not quiz:
            return Response(
                {"detail": "Quiz not found or you are not the host."},
                status=status.HTTP_404_NOT_FOUND,
            )

        attempts = quiz.attempts.select_related("participant").all()
        serializer = QuizAttemptSerializer(attempts, many=True)

        return Response(
            {
                "title": quiz.title,
                "code": quiz.code,
                "is_active": quiz.is_active,
                "finished_at": quiz.finished_at,
                "attended_count": quiz.attempts.values("participant_id").distinct().count(),
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
