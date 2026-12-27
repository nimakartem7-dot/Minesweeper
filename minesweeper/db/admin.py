from django.contrib import admin
from .models import Game, Profile, Challenge

# Register your models here.
@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'game_won', 'game_over', 'flag_mode', 'started_at', 'updated_at')
    list_filter = ('game_won', 'game_over', 'flag_mode', 'started_at')
    readonly_fields = ('started_at', 'updated_at')

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'level', 'xp', 'total_games', 'games_won', 'games_lost', 'current_winstreak', 'highest_winstreak')
    list_filter = ('level',)
    readonly_fields = ('user',)

@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'difficulty', 'status', 'duration_seconds', 'xp_reward', 'started_at', 'finished_at')
    list_filter = ('difficulty', 'status', 'started_at')
    readonly_fields = ('created_at',)
