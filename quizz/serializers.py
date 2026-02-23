from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

from .models import Option, Question, Quiz, QuizAttempt

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["username", "email", "phone", "password"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Invalid username or password")
        attrs["user"] = user
        return attrs


class OptionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["text", "is_correct", "order"]


class QuestionCreateSerializer(serializers.ModelSerializer):
    options = OptionCreateSerializer(many=True)

    class Meta:
        model = Question
        fields = ["text", "image_url", "points", "question_type", "order", "options"]

    def validate(self, attrs):
        options = attrs.get("options", [])
        if len(options) < 2:
            raise serializers.ValidationError("Each question must have at least 2 options.")

        correct_count = sum(1 for opt in options if opt.get("is_correct"))
        question_type = attrs.get("question_type")

        if question_type == Question.SINGLE and correct_count != 1:
            raise serializers.ValidationError("Single choice question must have exactly 1 correct option.")
        if question_type == Question.MULTIPLE and correct_count < 1:
            raise serializers.ValidationError("Multiple answer question must have at least 1 correct option.")

        return attrs


class QuizCreateSerializer(serializers.ModelSerializer):
    questions = QuestionCreateSerializer(many=True)

    class Meta:
        model = Quiz
        fields = ["title", "shuffle_questions", "shuffle_options", "allow_multiple_attempts", "questions"]

    def validate_questions(self, questions):
        if not questions:
            raise serializers.ValidationError("Add at least 1 question.")
        return questions


class OptionDisplaySerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "text"]


class QuestionDisplaySerializer(serializers.ModelSerializer):
    options = OptionDisplaySerializer(many=True)

    class Meta:
        model = Question
        fields = ["id", "text", "image_url", "points", "question_type", "options"]


class QuizAttemptSerializer(serializers.ModelSerializer):
    participant = serializers.CharField(source="participant.username")
    percentage = serializers.SerializerMethodField()

    class Meta:
        model = QuizAttempt
        fields = [
            "participant",
            "score",
            "total_questions",
            "total_points",
            "percentage",
            "attempt_count",
            "caught_violation",
            "violation_reason",
            "submitted_at",
        ]

    def get_percentage(self, obj):
        if obj.total_points == 0:
            return 0
        return round((obj.score / obj.total_points) * 100, 2)
