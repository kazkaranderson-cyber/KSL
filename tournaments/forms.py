from decimal import Decimal

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet

from .models import Game, GameEntry, Series, Stage, Tournament


class DecimalCommaField(forms.DecimalField):
    def to_python(self, value):
        if isinstance(value, str):
            value = value.replace(',', '.')
        return super().to_python(value)


class GameForm(forms.ModelForm):
    class Meta:
        model = Game
        fields = (
            'host_nickname',
            'win_side',
            'result_detail',
            'first_killed_seat',
            'lh1',
            'lh2',
            'lh3',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault('class', 'form-select')
            else:
                field.widget.attrs.setdefault('class', 'form-control')

    def clean(self):
        cleaned_data = super().clean()
        first_killed_seat = cleaned_data.get('first_killed_seat')
        lh_values = [
            cleaned_data.get('lh1'),
            cleaned_data.get('lh2'),
            cleaned_data.get('lh3'),
        ]

        if first_killed_seat is not None and not 1 <= first_killed_seat <= 10:
            raise ValidationError('Першовбитий має бути у межах 1..10.')

        provided_lh = [value for value in lh_values if value is not None]
        for lh_value in provided_lh:
            if not 1 <= lh_value <= 10:
                raise ValidationError('ЛХ має бути у межах 1..10.')

        if len(set(provided_lh)) != len(provided_lh):
            raise ValidationError('Номери ЛХ не повинні повторюватися.')

        if first_killed_seat is None and provided_lh:
            raise ValidationError('Якщо першовбитий відсутній, ЛХ мають бути порожні.')

        return cleaned_data


class GameEntryForm(forms.ModelForm):
    host_points = DecimalCommaField(
        min_value=Decimal('0.5'),
        max_value=Decimal('5'),
        decimal_places=2,
        max_digits=4,
        widget=forms.TextInput(
            attrs={
                'inputmode': 'decimal',
                'placeholder': '0,0',
            }
        ),
    )
    best_count = forms.IntegerField(
        min_value=0,
        max_value=9,
        widget=forms.NumberInput(attrs={'step': '1', 'min': '0', 'max': '9'}),
    )
    penalties = DecimalCommaField(
        min_value=Decimal('0'),
        decimal_places=2,
        max_digits=4,
        required=False,
        widget=forms.TextInput(
            attrs={
                'inputmode': 'decimal',
                'placeholder': '0,0',
            }
        ),
    )

    class Meta:
        model = GameEntry
        fields = (
            'player',
            'role',
            'host_points',
            'best_count',
            'penalties',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault('class', 'form-select')
            else:
                field.widget.attrs.setdefault('class', 'form-control')

    def clean_host_points(self):
        value = self.cleaned_data.get('host_points')
        if value is None:
            return value
        scaled = value * Decimal('10')
        if scaled != scaled.quantize(Decimal('1')):
            raise ValidationError('Не більше ніж 1 цифра після коми.')
        step_scaled = value * Decimal('2')
        if step_scaled != step_scaled.quantize(Decimal('1')):
            raise ValidationError('Крок 0.5 для балів від ведучого.')
        return value

    def clean_penalties(self):
        value = self.cleaned_data.get('penalties')
        if value is None:
            return value
        scaled = value * Decimal('10')
        if scaled != scaled.quantize(Decimal('1')):
            raise ValidationError('Не більше ніж 1 цифра після коми.')
        return value


class BaseGameEntryFormSet(BaseInlineFormSet):
    validate_rules = False

    def __init__(self, *args, **kwargs):
        self.validate_rules = kwargs.pop('validate_rules', False)
        super().__init__(*args, **kwargs)

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        seat_numbers = []
        player_ids = []
        best_sum = 0
        host_sum = Decimal('0')
        role_counts = {
            GameEntry.Role.CITIZEN: 0,
            GameEntry.Role.SHERIFF: 0,
            GameEntry.Role.MAFIA: 0,
            GameEntry.Role.DON: 0,
        }

        for index, form in enumerate(self.forms, start=1):
            if not form.cleaned_data:
                continue

            seat_no = form.instance.seat_no or index
            player = form.cleaned_data.get('player')
            role = form.cleaned_data.get('role')
            best_count = form.cleaned_data.get('best_count') or 0
            host_points = form.cleaned_data.get('host_points') or Decimal('0')

            if seat_no is not None:
                seat_numbers.append(seat_no)
                if self.validate_rules and not 1 <= seat_no <= 10:
                    raise ValidationError('Слоти мають бути у межах 1..10.')

            if self.validate_rules and player is None:
                raise ValidationError('Оберіть гравця для кожного слоту.')

            if player is not None:
                player_ids.append(player.id)

            if self.validate_rules and role not in role_counts:
                raise ValidationError('Оберіть роль для кожного слоту.')

            if role in role_counts:
                role_counts[role] += 1

            best_sum += best_count
            host_sum += host_points

        if seat_numbers:
            if len(set(seat_numbers)) != len(seat_numbers):
                raise ValidationError('Номери слотів мають бути унікальними.')

            if self.validate_rules and set(seat_numbers) != set(range(1, 11)):
                raise ValidationError('У грі мають бути слоти 1..10 без пропусків.')

        if self.validate_rules:
            if len(player_ids) != len(set(player_ids)):
                raise ValidationError('Гравці не повинні повторюватися.')

            if best_sum != 10:
                raise ValidationError(f'Сума кращих = {best_sum}, має бути 10.')

            expected_roles = {
                GameEntry.Role.SHERIFF: 1,
                GameEntry.Role.DON: 1,
                GameEntry.Role.MAFIA: 2,
                GameEntry.Role.CITIZEN: 6,
            }

            if role_counts != expected_roles:
                raise ValidationError(
                    '1 Шериф, 1 Дон, 2 Мафії, 6 Мирних — перевірте ролі.'
                )


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault('class', 'form-select')
            else:
                field.widget.attrs.setdefault('class', 'form-control')


class TournamentForm(BootstrapModelForm):
    class Meta:
        model = Tournament
        fields = ('name', 'start_date')
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
        }


class StageForm(BootstrapModelForm):
    class Meta:
        model = Stage
        fields = ('name',)


class SeriesForm(BootstrapModelForm):
    class Meta:
        model = Series
        fields = ('series_number',)


class GameCreateForm(BootstrapModelForm):
    class Meta:
        model = Game
        fields = ('game_number', 'host_nickname')

    def __init__(self, *args, **kwargs):
        self.series = kwargs.pop('series', None)
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.fields['host_nickname'].initial = 'Блукач'

    def clean_game_number(self):
        game_number = self.cleaned_data.get('game_number')
        if self.series and game_number is not None:
            exists = Game.objects.filter(series=self.series, game_number=game_number).exists()
            if exists:
                raise ValidationError('Номер гри вже використано у цій серії.')
        return game_number
