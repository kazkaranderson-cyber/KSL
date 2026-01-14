from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('tournaments/', views.tournament_list, name='tournament-list'),
    path('tournaments/new/', views.tournament_create, name='tournament-create'),
    path('tournament/<int:tournament_id>/', views.tournament_detail, name='tournament-detail'),
    path('tournament/<int:tournament_id>/stage/new/', views.stage_create, name='stage-create'),
    path('stage/<int:stage_id>/', views.stage_detail, name='stage-detail'),
    path('stage/<int:stage_id>/series/new/', views.series_create, name='series-create'),
    path('series/<int:series_id>/', views.series_detail, name='series-detail'),
    path('series/<int:series_id>/player/<int:player_id>/', views.series_player_detail, name='series-player-detail'),
    path('series/<int:series_id>/game/new/', views.game_create, name='game-create'),
    path('tournament/<int:tournament_id>/player/<int:player_id>/', views.tournament_player_detail, name='tournament-player-detail'),
    path('game/<int:game_id>/', views.game_edit, name='game-edit'),
    path('public/tournament/<uuid:token>/', views.public_tournament_detail, name='public-tournament-detail'),
    path('public/series/<uuid:token>/', views.public_series_detail, name='public-series-detail'),
    path(
        'public/series/<uuid:token>/game/<int:game_id>/',
        views.public_game_detail,
        name='public-game-detail',
    ),
    path(
        'public/series/<uuid:token>/player/<int:player_id>/',
        views.public_series_player_detail,
        name='public-series-player-detail',
    ),
    path(
        'public/tournament/<uuid:token>/player/<int:player_id>/',
        views.public_tournament_player_detail,
        name='public-tournament-player-detail',
    ),
]
