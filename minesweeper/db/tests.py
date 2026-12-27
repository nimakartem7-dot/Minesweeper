from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Game, Challenge, Profile

# Create your tests here.
class GameModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username = 'test_user', password = 'test_password'
        )

    def test_create_game(self):
        game = Game.objects.create(user = self.user)

        self.assertEqual(game.user, self.user)
        self.assertEqual(game.board, [])
        self.assertEqual(game.revealed, [])
        self.assertEqual(game.flags, [])
        self.assertFalse(game.flag_mode)
        self.assertFalse(game.game_over)

    def test_game_can_have_no_user(self):
        game = Game.objects.create()
        self.assertIsNone(game.user)

    def test_game_timestamps(self):
        game = Game.objects.create(user = self.user)

        self.assertIsNotNone(game.started_at)
        self.assertIsNotNone(game.updated_at)

class ProfileModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username = 'test_user', password = 'test_password'
        )

    def test_create_profile(self):
        profile = Profile.objects.create(user = self.user)

        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.total_games, 0)
        self.assertEqual(profile.games_won, 0)
        self.assertEqual(profile.games_lost, 0)
        self.assertEqual(profile.current_winstreak, 0)
        self.assertEqual(profile.highest_winstreak, 0)
        self.assertEqual(profile.cells_revealed, 0)
        self.assertEqual(profile.cells_flagged, 0)
        self.assertEqual(profile.level, 1)
        self.assertEqual(profile.xp, 0)

    def test_profile_relation(self):
        profile = Profile.objects.create(user = self.user)
        self.assertEqual(self.user.profile, profile)

    def test_only_one_profile_per_user(self):
        profile = Profile.objects.create(user = self.user)
        with self.assertRaises(Exception):
            profile.objects.create(user = self.user)

class ChallengeModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username = 'test_user', password = 'test_password'
        )

    def test_create_challenge(self):
        challenge = Challenge.objects.create(
            user = self.user, difficulty = 'easy', duration_seconds = 300, xp_reward = 100, started_at = timezone.now()
        )

        self.assertEqual(challenge.user, self.user)
        self.assertEqual(challenge.difficulty, 'easy')
        self.assertEqual(challenge.status, 'active')
        self.assertEqual(challenge.duration_seconds, 300)
        self.assertEqual(challenge.xp_reward, 100)

    def test_challenge_default_values(self):
        challenge = Challenge.objects.create(
            user = self.user, difficulty = 'medium', duration_seconds = 600, xp_reward = 200, started_at = timezone.now()
        )

        self.assertEqual(challenge.board, [])
        self.assertEqual(challenge.revealed, [])
        self.assertEqual(challenge.flags, [])
        self.assertFalse(challenge.flag_mode)
        self.assertIsNone(challenge.finished_at)

    def test_challenege_status_choices(self):
        valid_statuses = ['active', 'completed', 'failed', 'quit']

        for status in valid_statuses:
            challenge = Challenge.objects.create(
                user = self.user, difficulty = 'easy', status = status, duration_seconds = 300, xp_reward = 100, started_at = timezone.now()
            )

            self.assertEqual(challenge.status, status)

    def test_challenege_difficulty_choices(self):
        valid_difficulties = ['easy', 'medium', 'hard']

        for difficulty in valid_difficulties:
            challenge = Challenge.objects.create(
                user = self.user, difficulty = difficulty, duration_seconds = 300, xp_reward = 100, started_at = timezone.now()
            )

            self.assertEqual(challenge.difficulty, difficulty)