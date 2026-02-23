from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AttemptAnswer, CustomUser, Option, Question, Quiz, QuizAttempt


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Extra Info", {"fields": ("phone", "profile_photo")}),
    )
    list_display = ("id", "username", "email", "phone", "profile_photo", "is_staff")


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "code",
        "host",
        "is_active",
        "shuffle_questions",
        "shuffle_options",
        "allow_multiple_attempts",
        "created_at",
        "finished_at",
    )
    search_fields = ("title", "code", "host__username")
    list_filter = ("is_active", "shuffle_questions", "shuffle_options", "allow_multiple_attempts", "created_at")
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "quiz", "question_type", "points", "order")
    search_fields = ("quiz__title", "text")
    inlines = [OptionInline]


@admin.register(Option)
class OptionAdmin(admin.ModelAdmin):
    list_display = ("id", "question", "text", "is_correct", "order")
    list_filter = ("is_correct",)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "quiz", "participant", "score", "total_points", "total_questions", "submitted_at")
    search_fields = ("quiz__code", "participant__username")


@admin.register(AttemptAnswer)
class AttemptAnswerAdmin(admin.ModelAdmin):
    list_display = ("id", "attempt", "question", "is_correct")
    list_filter = ("is_correct",)
