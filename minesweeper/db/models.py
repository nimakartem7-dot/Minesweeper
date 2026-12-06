from django.db import models

# Create your models here.
class Game(models.Model):
    board = models.JSONField(default = list)
    revealed = models.JSONField(default = list)
    flags = models.JSONField(default = list)

    flag_mode = models.BooleanField(default = False)
    game_won = models.BooleanField(default = False)
    game_over = models.BooleanField(default = False)

    started_at = models.DateTimeField(auto_now_add = True)
    updated_at = models.DateTimeField(auto_now = True)
