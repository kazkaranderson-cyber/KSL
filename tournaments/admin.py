from django.contrib import admin

from .models import Game, GameEntry, Player, Series, Stage, Tournament


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    search_fields = ('nickname',)


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'created_by')
    search_fields = ('name',)


@admin.register(Stage)
class StageAdmin(admin.ModelAdmin):
    list_display = ('name', 'tournament')
    list_filter = ('tournament',)


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ('stage', 'series_number', 'created_at')
    list_filter = ('stage',)


class GameEntryInline(admin.TabularInline):
    model = GameEntry
    extra = 0


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('series', 'game_number', 'win_side', 'is_validated')
    list_filter = ('series', 'win_side', 'is_validated')
    inlines = [GameEntryInline]
