from django.urls import path
from . import views

app_name = 'minesweeper'

urlpatterns = [
    path('', views.game_view, name = 'game'),
    path('profile/', views.profile_view, name = 'profile'),
    path('challenges/', views.challenge_view, name = 'challenges'),
]