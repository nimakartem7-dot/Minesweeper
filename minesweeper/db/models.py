from django.contrib.auth.models import User
from django.db import models

# Create your models here.
class Game(models.Model):
    user = models.ForeignKey(User, on_delete = models.CASCADE, null = True, blank = True)

    board = models.JSONField(default = list)
    revealed = models.JSONField(default = list)
    flags = models.JSONField(default = list)

    flag_mode = models.BooleanField(default = False)
    game_won = models.BooleanField(default = False)
    game_over = models.BooleanField(default = False)

    started_at = models.DateTimeField(auto_now_add = True)
    updated_at = models.DateTimeField(auto_now = True)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete = models.CASCADE, related_name = 'profile')

    total_games = models.IntegerField(default = 0)
    games_won = models.IntegerField(default = 0)
    games_lost = models.IntegerField(default = 0)

    current_winstreak = models.IntegerField(default = 0)
    highest_winstreak = models.IntegerField(default = 0)

    cells_revealed = models.IntegerField(default = 0)
    cells_flagged = models.IntegerField(default = 0)

    level = models.IntegerField(default = 1)
    xp = models.IntegerField(default = 0)

class Challenge(models.Model):
    DIFFICULTIES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    STATUSES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('quit', 'Quit'),
    ]

    user = models.ForeignKey(User, on_delete = models.CASCADE, related_name = 'challenge')

    difficulty = models.CharField(max_length = 10, choices = DIFFICULTIES)
    status = models.CharField(max_length = 10, choices = STATUSES, default = 'active')

    board = models.JSONField(default = list)
    revealed = models.JSONField(default = list)
    flags = models.JSONField(default = list)

    flag_mode = models.BooleanField(default = False)

    duration_seconds = models.IntegerField()
    xp_reward = models.IntegerField()

    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null = True, blank = True)
    created_at = models.DateTimeField(auto_now_add = True)
