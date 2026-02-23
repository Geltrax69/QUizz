from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AuthViewSet, QuizViewSet

router = DefaultRouter()
router.register("auth", AuthViewSet, basename="auth")
router.register("quizzes", QuizViewSet, basename="quizzes")

urlpatterns = [
    path("", include(router.urls)),
]
