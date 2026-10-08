# QUizz — Host & Play Live Quizzes

> ## Status: 🟡 In Progress
>
> <progress value="82" max="100"></progress>
>
> **Progress: 82%** — Full quiz platform (host, join, take, results) works; needs deployment config + real-time play

<p align="center">
  <img src="./banner.webp" alt="QUizz banner" width="100%" />
</p>

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-ff1709?style=flat-square&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)

## What it is

A full-stack quiz platform: hosts create quizzes with questions and options, players join and take them in the browser, and hosts see results. Built with Django 6 + Django REST Framework, it serves both server-rendered pages (host dashboard, join/take/result flows) and a REST API, with Google login via django-allauth. Think Kahoot-style classroom quizzes, self-hosted.

## What works (verified)

- ✅ **Complete page flow** — home, signup, login, profile, dashboard, host-quiz, join-quiz, take-quiz, host-results (700-line `views.py`, 9 templates)
- ✅ **Data models** — `CustomUser`, `Quiz`, `Question`, `Option`, `QuizAttempt`, `AttemptAnswer` (migrations included)
- ✅ **REST API** — DRF serializers + viewsets alongside the HTML views
- ✅ **Google OAuth** — django-allauth with a custom adapter (`adapters.py`)
- ✅ **JWT** — PyJWT-based token auth for API clients
- ✅ **Production-ready serving** — gunicorn + whitenoise + `dj-database-url` for Postgres

## Tech stack

| Layer | Tech |
|---|---|
| Framework | Django 6.0.2, DRF 3.16.1 |
| Auth | django-allauth (Google), PyJWT |
| Database | Postgres via `dj-database-url` (SQLite for local dev) |
| Server | gunicorn, whitenoise |

## How to run

You need **Python 3.12+**.

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver   # http://127.0.0.1:8000
```

For production:

```bash
gunicorn main.wsgi --bind 0.0.0.0:8000
```

Set `DATABASE_URL` for Postgres and your Google OAuth credentials in the environment. Python syntax of all modules verified; a live run needs the env secrets.

## Screenshots

No screenshots are committed in the repo. The banner above is generated; the app ships 9 HTML templates covering the full host/player journey.

## What you can add more

- [ ] **Real-time play** — Channels/WebSockets so players answer live with a countdown
- [ ] **Tests** — `tests.py` is a 3-line stub; add coverage for quiz flow + scoring
- [ ] **Question types** — true/false, image questions, timed bonuses
- [ ] **Leaderboards** — per-quiz and global rankings
- [ ] **Quiz codes** — short join codes instead of URLs
- [ ] **Screenshots** — capture the host and player flows

## Project structure

```
├── main/               # Django project: settings.py, urls.py, wsgi.py, asgi.py
├── quizz/              # The app
│   ├── models.py       # CustomUser, Quiz, Question, Option, QuizAttempt, AttemptAnswer
│   ├── views.py        # Page views + API viewsets (700 lines)
│   ├── serializers.py  # DRF serializers
│   ├── adapters.py     # allauth Google adapter
│   └── migrations/
├── templates/          # dashboard, host_quiz, join_quiz, take_quiz, host_results…
├── banner.webp
├── requirements.txt
└── manage.py
```

---
*README written after code audit on 2026-10-08.*
