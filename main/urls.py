"""URL configuration for main project."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.views.static import serve
from django.urls import include, path

from quizz.views import (
    dashboard_page,
    home_page,
    host_quiz_page,
    host_results_page,
    join_quiz_page,
    login_page,
    profile_page,
    signup_page,
    take_quiz_page,
)

urlpatterns = [
    path('', home_page, name='home'),
    path('signup/', signup_page, name='signup-page'),
    path('login/', login_page, name='login-page'),
    path('dashboard/', dashboard_page, name='dashboard-page'),
    path('host-quiz/', host_quiz_page, name='host-quiz-page'),
    path('join-quiz/', join_quiz_page, name='join-quiz-page'),
    path('take-quiz/', take_quiz_page, name='take-quiz-page'),
    path('host-results/', host_results_page, name='host-results-page'),
    path('profile/', profile_page, name='profile-page'),
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path('api/', include('quizz.urls')),
    path('media/<path:path>', serve, {'document_root': settings.MEDIA_ROOT}),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
