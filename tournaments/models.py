import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models


class Player(models.Model):
    nickname = models.CharField(max_length=64, unique=True)

    def __str__(self) -> str:
        return self.nickname


class Tournament(models.Model):
    name = models.CharField(max_length=200)
    start_date = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='tournaments',
    )
    public_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    def __str__(self) -> str:
        return self.name


class Stage(models.Model):
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name='stages',
    )
    name = models.CharField(max_length=64)

    class Meta:
        unique_together = ('tournament', 'name')

    def __str__(self) -> str:
        return f"{self.tournament.name} - {self.name}"


class Series(models.Model):
    stage = models.ForeignKey(
        Stage,
        on_delete=models.CASCADE,
        related_name='series',
    )
    series_number = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    public_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    class Meta:
        unique_together = ('stage', 'series_number')

    def __str__(self) -> str:
        return f"{self.stage} - Серія {self.series_number}"


class Game(models.Model):
    class WinSide(models.TextChoices):
        CITY = 'CITY', 'Місто'
        MAFIA = 'MAFIA', 'Мафія'

    series = models.ForeignKey(
        Series,
        on_delete=models.CASCADE,
        related_name='games',
    )
    game_number = models.PositiveIntegerField()
    host_nickname = models.CharField(max_length=64, blank=True)
    win_side = models.CharField(max_length=8, choices=WinSide.choices)
    result_detail = models.CharField(max_length=32, blank=True)
    first_killed_seat = models.PositiveIntegerField(null=True, blank=True)
    lh1 = models.PositiveIntegerField(null=True, blank=True)
    lh2 = models.PositiveIntegerField(null=True, blank=True)
    lh3 = models.PositiveIntegerField(null=True, blank=True)
    is_validated = models.BooleanField(default=False)

    class Meta:
        unique_together = ('series', 'game_number')

    def __str__(self) -> str:
        return f"{self.series} - Гра {self.game_number}"


class GameEntry(models.Model):
    class Role(models.TextChoices):
        CITIZEN = 'CITIZEN', 'Мирний'
        SHERIFF = 'SHERIFF', 'Шериф'
        MAFIA = 'MAFIA', 'Мафія'
        DON = 'DON', 'Дон'

    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name='entries',
    )
    seat_no = models.PositiveIntegerField()
    player = models.ForeignKey(
        Player,
        on_delete=models.PROTECT,
        related_name='entries',
        null=True,
        blank=True,
    )
    role = models.CharField(max_length=16, choices=Role.choices, null=True, blank=True)
    host_points = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    best_count = models.PositiveIntegerField(default=0)
    penalties = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    total_points = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0'))

    class Meta:
        unique_together = ('game', 'seat_no')

    def __str__(self) -> str:
        return f"{self.game} - Місце {self.seat_no}"
