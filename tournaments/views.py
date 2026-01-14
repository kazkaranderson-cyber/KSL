from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Sum
from django.forms import inlineformset_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import (
    BaseGameEntryFormSet,
    GameCreateForm,
    GameEntryForm,
    GameForm,
    SeriesForm,
    StageForm,
    TournamentForm,
)
from .models import Game, GameEntry, Player, Series, Stage, Tournament
from .scoring import calculate_total_points

GameEntryFormSet = inlineformset_factory(
    Game,
    GameEntry,
    form=GameEntryForm,
    formset=BaseGameEntryFormSet,
    extra=0,
    can_delete=False,
)

def home(request):
    return render(request, 'tournaments/home.html')

def _build_summary(entries):
    players = (
        entries.values('player_id', 'player__nickname')
        .annotate(total_points=Sum('total_points'), games=Count('game', distinct=True))
        .order_by('-total_points', 'player__nickname')
    )
    role_totals = (
        entries.values('role')
        .annotate(total_points=Sum('total_points'), entries=Count('id'))
        .order_by('role')
    )
    role_labels = dict(GameEntry.Role.choices)
    for role in role_totals:
        role['label'] = role_labels.get(role['role'], role['role'])
    return players, role_totals


@login_required
def tournament_list(request):
    tournaments = Tournament.objects.filter(created_by=request.user).order_by('-start_date')
    return render(
        request,
        'tournaments/tournament_list.html',
        {'tournaments': tournaments},
    )


@login_required
def tournament_create(request):
    if request.method == 'POST':
        form = TournamentForm(request.POST)
        if form.is_valid():
            tournament = form.save(commit=False)
            tournament.created_by = request.user
            tournament.save()
            return redirect('tournament-detail', tournament_id=tournament.id)
    else:
        form = TournamentForm()

    return render(request, 'tournaments/tournament_form.html', {'form': form})


@login_required
def tournament_detail(request, tournament_id: int):
    tournament = get_object_or_404(
        Tournament,
        pk=tournament_id,
        created_by=request.user,
    )
    stages = tournament.stages.order_by('name')
    games = Game.objects.filter(series__stage__tournament=tournament)
    validated_games = games.filter(is_validated=True)
    entries = GameEntry.objects.filter(
        game__in=validated_games,
        player__isnull=False,
    )
    player_totals, role_totals = _build_summary(entries)
    public_url = request.build_absolute_uri(
        reverse('public-tournament-detail', args=[tournament.public_token])
    )
    return render(
        request,
        'tournaments/tournament_detail.html',
        {
            'tournament': tournament,
            'stages': stages,
            'player_totals': player_totals,
            'role_totals': role_totals,
            'validated_games_count': validated_games.count(),
            'games_count': games.count(),
            'public_url': public_url,
        },
    )


@login_required
def stage_create(request, tournament_id: int):
    tournament = get_object_or_404(
        Tournament,
        pk=tournament_id,
        created_by=request.user,
    )
    if request.method == 'POST':
        form = StageForm(request.POST)
        if form.is_valid():
            stage = form.save(commit=False)
            stage.tournament = tournament
            stage.save()
            return redirect('stage-detail', stage_id=stage.id)
    else:
        form = StageForm()

    return render(
        request,
        'tournaments/stage_form.html',
        {'form': form, 'tournament': tournament},
    )


@login_required
def stage_detail(request, stage_id: int):
    stage = get_object_or_404(
        Stage,
        pk=stage_id,
        tournament__created_by=request.user,
    )
    series_list = stage.series.order_by('series_number')
    return render(
        request,
        'tournaments/stage_detail.html',
        {'stage': stage, 'series_list': series_list},
    )


@login_required
def series_create(request, stage_id: int):
    stage = get_object_or_404(
        Stage,
        pk=stage_id,
        tournament__created_by=request.user,
    )
    if request.method == 'POST':
        form = SeriesForm(request.POST)
        if form.is_valid():
            series = form.save(commit=False)
            series.stage = stage
            series.save()
            return redirect('series-detail', series_id=series.id)
    else:
        form = SeriesForm()

    return render(
        request,
        'tournaments/series_form.html',
        {'form': form, 'stage': stage},
    )


@login_required
def series_detail(request, series_id: int):
    series = get_object_or_404(
        Series,
        pk=series_id,
        stage__tournament__created_by=request.user,
    )
    games = series.games.order_by('game_number')
    validated_games = games.filter(is_validated=True)
    entries = GameEntry.objects.filter(
        game__in=validated_games,
        player__isnull=False,
    )
    player_totals, role_totals = _build_summary(entries)
    public_url = request.build_absolute_uri(
        reverse('public-series-detail', args=[series.public_token])
    )
    return render(
        request,
        'tournaments/series_detail.html',
        {
            'series': series,
            'games': games,
            'player_totals': player_totals,
            'role_totals': role_totals,
            'validated_games_count': validated_games.count(),
            'games_count': games.count(),
            'public_url': public_url,
        },
    )


@login_required
def game_create(request, series_id: int):
    series = get_object_or_404(
        Series,
        pk=series_id,
        stage__tournament__created_by=request.user,
    )
    if request.method == 'POST':
        form = GameCreateForm(request.POST, series=series)
        if form.is_valid():
            game = form.save(commit=False)
            game.series = series
            game.save()
            return redirect('game-edit', game_id=game.id)
    else:
        form = GameCreateForm(series=series)

    return render(
        request,
        'tournaments/game_create_form.html',
        {'form': form, 'series': series},
    )


def public_tournament_detail(request, token):
    tournament = get_object_or_404(Tournament, public_token=token)
    stages = tournament.stages.order_by('name')
    games = Game.objects.filter(series__stage__tournament=tournament)
    validated_games = games.filter(is_validated=True)
    entries = GameEntry.objects.filter(
        game__in=validated_games,
        player__isnull=False,
    )
    player_totals, role_totals = _build_summary(entries)
    return render(
        request,
        'tournaments/public_tournament_detail.html',
        {
            'tournament': tournament,
            'stages': stages,
            'player_totals': player_totals,
            'role_totals': role_totals,
            'validated_games_count': validated_games.count(),
            'games_count': games.count(),
        },
    )


def public_series_detail(request, token):
    series = get_object_or_404(Series, public_token=token)
    games = series.games.order_by('game_number')
    validated_games = games.filter(is_validated=True)
    entries = GameEntry.objects.filter(
        game__in=validated_games,
        player__isnull=False,
    )
    player_totals, role_totals = _build_summary(entries)
    return render(
        request,
        'tournaments/public_series_detail.html',
        {
            'series': series,
            'games': games,
            'player_totals': player_totals,
            'role_totals': role_totals,
            'validated_games_count': validated_games.count(),
            'games_count': games.count(),
        },
    )


def public_game_detail(request, token, game_id: int):
    series = get_object_or_404(Series, public_token=token)
    game = get_object_or_404(Game, pk=game_id, series=series)
    entries = game.entries.select_related('player').order_by('seat_no')
    best_sum = sum((entry.best_count or 0) for entry in entries)
    host_sum = sum((entry.host_points or Decimal('0')) for entry in entries)
    return render(
        request,
        'tournaments/public_game_detail.html',
        {
            'series': series,
            'game': game,
            'entries': entries,
            'best_sum': best_sum,
            'host_sum': host_sum,
        },
    )


def public_series_player_detail(request, token, player_id: int):
    series = get_object_or_404(Series, public_token=token)
    player = get_object_or_404(Player, pk=player_id)
    validated_games = series.games.filter(is_validated=True)
    entries = (
        GameEntry.objects.filter(
            game__in=validated_games,
            player=player,
        )
        .select_related('game')
        .order_by('game__game_number')
    )
    if not entries.exists():
        raise Http404
    summary = entries.aggregate(
        total_points=Sum('total_points'),
        games=Count('game', distinct=True),
    )
    return render(
        request,
        'tournaments/player_detail.html',
        {
            'title': f'{player.nickname} · Серія {series.series_number} (публічно)',
            'player': player,
            'entries': entries,
            'summary': summary,
            'back_url': 'public-series-detail',
            'back_id': series.public_token,
        },
    )


def public_tournament_player_detail(request, token, player_id: int):
    tournament = get_object_or_404(Tournament, public_token=token)
    player = get_object_or_404(Player, pk=player_id)
    validated_games = Game.objects.filter(
        series__stage__tournament=tournament,
        is_validated=True,
    )
    entries = (
        GameEntry.objects.filter(
            game__in=validated_games,
            player=player,
        )
        .select_related('game', 'game__series', 'game__series__stage')
        .order_by('game__series__stage__name', 'game__series__series_number', 'game__game_number')
    )
    if not entries.exists():
        raise Http404
    summary = entries.aggregate(
        total_points=Sum('total_points'),
        games=Count('game', distinct=True),
    )
    return render(
        request,
        'tournaments/player_detail.html',
        {
            'title': f'{player.nickname} · {tournament.name} (публічно)',
            'player': player,
            'entries': entries,
            'summary': summary,
            'back_url': 'public-tournament-detail',
            'back_id': tournament.public_token,
        },
    )


@login_required
def series_player_detail(request, series_id: int, player_id: int):
    series = get_object_or_404(
        Series,
        pk=series_id,
        stage__tournament__created_by=request.user,
    )
    player = get_object_or_404(Player, pk=player_id)
    validated_games = series.games.filter(is_validated=True)
    entries = (
        GameEntry.objects.filter(
            game__in=validated_games,
            player=player,
        )
        .select_related('game')
        .order_by('game__game_number')
    )
    summary = entries.aggregate(
        total_points=Sum('total_points'),
        games=Count('game', distinct=True),
    )
    return render(
        request,
        'tournaments/player_detail.html',
        {
            'title': f'{player.nickname} · Серія {series.series_number}',
            'player': player,
            'entries': entries,
            'summary': summary,
            'back_url': 'series-detail',
            'back_id': series.id,
        },
    )


@login_required
def tournament_player_detail(request, tournament_id: int, player_id: int):
    tournament = get_object_or_404(
        Tournament,
        pk=tournament_id,
        created_by=request.user,
    )
    player = get_object_or_404(Player, pk=player_id)
    validated_games = Game.objects.filter(
        series__stage__tournament=tournament,
        is_validated=True,
    )
    entries = (
        GameEntry.objects.filter(
            game__in=validated_games,
            player=player,
        )
        .select_related('game', 'game__series', 'game__series__stage')
        .order_by('game__series__stage__name', 'game__series__series_number', 'game__game_number')
    )
    summary = entries.aggregate(
        total_points=Sum('total_points'),
        games=Count('game', distinct=True),
    )
    return render(
        request,
        'tournaments/player_detail.html',
        {
            'title': f'{player.nickname} · {tournament.name}',
            'player': player,
            'entries': entries,
            'summary': summary,
            'back_url': 'tournament-detail',
            'back_id': tournament.id,
        },
    )


def _ensure_game_entries(game: Game) -> None:
    entries = list(game.entries.order_by('seat_no', 'pk'))
    existing_seats = {entry.seat_no for entry in entries if entry.seat_no}
    missing_seats = [seat for seat in range(1, 11) if seat not in existing_seats]

    for entry in entries:
        if entry.seat_no is None and missing_seats:
            entry.seat_no = missing_seats.pop(0)
            entry.save(update_fields=['seat_no'])
            existing_seats.add(entry.seat_no)

    for seat_no in range(1, 11):
        if seat_no not in existing_seats:
            GameEntry.objects.create(game=game, seat_no=seat_no)


def _collect_entry_objects(formset):
    entries = []
    for index, form in enumerate(formset.forms, start=1):
        if not getattr(form, 'cleaned_data', None):
            entry = form.instance
        else:
            entry = form.save(commit=False)
        entry.seat_no = index
        entries.append(entry)
    return entries


def _build_validation_status(entries, game):
    best_sum = 0
    host_sum = Decimal('0')
    seat_numbers = []
    player_ids = []
    role_counts = {
        GameEntry.Role.CITIZEN: 0,
        GameEntry.Role.SHERIFF: 0,
        GameEntry.Role.MAFIA: 0,
        GameEntry.Role.DON: 0,
    }
    errors = []

    for entry in entries:
        if entry.seat_no is not None:
            seat_numbers.append(entry.seat_no)
        if entry.role in role_counts:
            role_counts[entry.role] += 1
        if entry.player_id:
            player_ids.append(entry.player_id)
        best_sum += entry.best_count or 0
        host_sum += entry.host_points or Decimal('0')

    if best_sum != 10:
        if best_sum < 10:
            errors.append(f'сума кращих = {best_sum}, ще потрібно {10 - best_sum}')
        else:
            errors.append(f'сума кращих = {best_sum}, перевищено на {best_sum - 10}')


    if len(set(seat_numbers)) != len(seat_numbers) or set(seat_numbers) != set(range(1, 11)):
        errors.append('слоти мають бути унікальні 1..10')

    if player_ids and len(set(player_ids)) != len(player_ids):
        errors.append('гравці не повинні повторюватися')

    expected_roles = {
        GameEntry.Role.SHERIFF: 1,
        GameEntry.Role.DON: 1,
        GameEntry.Role.MAFIA: 2,
        GameEntry.Role.CITIZEN: 6,
    }
    if role_counts != expected_roles:
        errors.append('1 Шериф, 1 Дон, 2 Мафії, 6 Мирних — перевірте ролі')

    lh_values = [game.lh1, game.lh2, game.lh3]
    provided_lh = [value for value in lh_values if value is not None]
    if len(set(provided_lh)) != len(provided_lh):
        errors.append('номери ЛХ не повинні повторюватися')

    if game.first_killed_seat is None and provided_lh:
        errors.append('якщо першовбитий відсутній, ЛХ мають бути порожні')

    best_need = max(10 - best_sum, 0)
    best_over = max(best_sum - 10, 0)
    is_valid = not errors
    return {
        'is_valid': is_valid,
        'errors': errors,
        'best_sum': best_sum,
        'best_need': best_need,
        'best_over': best_over,
        'host_sum': host_sum,
    }


@login_required
@transaction.atomic
def game_edit(request, game_id: int):
    game = get_object_or_404(
        Game,
        pk=game_id,
        series__stage__tournament__created_by=request.user,
    )
    _ensure_game_entries(game)
    formset_prefix = 'entries'

    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        game_form = GameForm(request.POST, instance=game)
        entries = list(game.entries.order_by('seat_no'))
        post_data = request.POST.copy()
        for index, entry in enumerate(entries):
            post_data[f'{formset_prefix}-{index}-id'] = str(entry.id)
        formset = GameEntryFormSet(
            post_data,
            instance=game,
            queryset=game.entries.order_by('seat_no'),
            prefix=formset_prefix,
            validate_rules=action == 'validate',
        )

        if game_form.is_valid() and formset.is_valid():
            game = game_form.save(commit=False)
            game.is_validated = action == 'validate'
            game.save()

            entries = _collect_entry_objects(formset)
            black_seats = {
                entry.seat_no
                for entry in entries
                if entry.role in {GameEntry.Role.MAFIA, GameEntry.Role.DON}
            }
            lh_seats = {
                seat
                for seat in [game.lh1, game.lh2, game.lh3]
                if seat is not None
            }

            for entry in entries:
                entry.total_points = calculate_total_points(
                    game.win_side,
                    entry,
                    game.first_killed_seat,
                    lh_seats,
                    black_seats,
                )
                entry.save()

            return redirect('game-edit', game_id=game.id)
    else:
        game_form = GameForm(instance=game)
        formset = GameEntryFormSet(
            instance=game,
            queryset=game.entries.order_by('seat_no'),
            prefix=formset_prefix,
            validate_rules=False,
        )

    status = _build_validation_status(game.entries.all(), game)

    return render(
        request,
        'tournaments/game_form.html',
        {
            'game': game,
            'game_form': game_form,
            'formset': formset,
            'status': status,
        },
    )
