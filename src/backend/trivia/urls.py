from django.contrib import admin
from django.urls import include, path
from .views import QuizListView

urlpatterns = [
    path("quizzes/", QuizListView.as_view(), name="quiz-list"),
]