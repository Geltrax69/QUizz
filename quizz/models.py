from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    profile_photo = models.FileField(upload_to="profile_photos/", blank=True, null=True)

    def __str__(self):
        return self.username


class Quiz(models.Model):
    host = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="hosted_quizzes")
    title = models.CharField(max_length=200)
    code = models.CharField(max_length=6, unique=True, db_index=True)
    shuffle_questions = models.BooleanField(default=False)
    shuffle_options = models.BooleanField(default=False)
    allow_multiple_attempts = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    finished_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.code})"


class Question(models.Model):
    SINGLE = "single"
    MULTIPLE = "multiple"
    QUESTION_TYPES = (
        (SINGLE, "Multiple Choice"),
        (MULTIPLE, "Checkboxes (Multiple Answer)"),
    )

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    image_url = models.URLField(blank=True)
    points = models.PositiveIntegerField(default=1)
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default=SINGLE)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Q{self.id}: {self.text[:40]}"


class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.text


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    participant = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="quiz_attempts")
    attempt_count = models.PositiveIntegerField(default=0)
    caught_violation = models.BooleanField(default=False)
    violation_reason = models.CharField(max_length=255, blank=True, default="")
    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    total_points = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("quiz", "participant")
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.participant.username} - {self.quiz.code}"


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="attempt_answers")
    selected_option_ids = models.JSONField(default=list)
    is_correct = models.BooleanField(default=False)

    class Meta:
        unique_together = ("attempt", "question")

    def __str__(self):
        return f"Attempt {self.attempt_id} / Question {self.question_id}"
