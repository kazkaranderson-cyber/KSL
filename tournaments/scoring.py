from decimal import Decimal
from typing import Optional, Set

from .models import GameEntry

BEST_MULTIPLIER = Decimal('0.3')
SI_BONUS_VALUE = Decimal('0.5')
LH_BONUS_2 = Decimal('1.5')
LH_BONUS_3 = Decimal('2.5')


def calculate_role_points(win_side: str, role: str, seat_no: int, first_killed_seat: Optional[int]) -> Decimal:
    if win_side == 'CITY':
        if role == GameEntry.Role.CITIZEN:
            return Decimal('3')
        if role == GameEntry.Role.SHERIFF:
            return Decimal('4')
        if role == GameEntry.Role.MAFIA:
            return Decimal('0')
        if role == GameEntry.Role.DON:
            return Decimal('-1')
    if win_side == 'MAFIA':
        if role == GameEntry.Role.CITIZEN:
            return Decimal('0')
        if role == GameEntry.Role.SHERIFF:
            if first_killed_seat is not None and seat_no == first_killed_seat:
                return Decimal('0')
            return Decimal('-1')
        if role == GameEntry.Role.MAFIA:
            return Decimal('3')
        if role == GameEntry.Role.DON:
            return Decimal('4')
    return Decimal('0')


def calculate_si_bonus(
    win_side: str,
    role: str,
    seat_no: int,
    first_killed_seat: Optional[int],
) -> Decimal:
    if first_killed_seat is None:
        return Decimal('0')
    if seat_no != first_killed_seat:
        return Decimal('0')
    if role in {GameEntry.Role.CITIZEN, GameEntry.Role.SHERIFF} and win_side == 'MAFIA':
        return SI_BONUS_VALUE
    return Decimal('0')


def calculate_lh_bonus(
    seat_no: int,
    first_killed_seat: Optional[int],
    lh_seats: Set[int],
    black_seats: Set[int],
) -> Decimal:
    if first_killed_seat is None or seat_no != first_killed_seat:
        return Decimal('0')

    matches = len(lh_seats.intersection(black_seats))
    if matches == 2:
        return LH_BONUS_2
    if matches == 3:
        return LH_BONUS_3
    return Decimal('0')


def calculate_total_points(
    win_side: str,
    entry: GameEntry,
    first_killed_seat: Optional[int],
    lh_seats: Set[int],
    black_seats: Set[int],
) -> Decimal:
    role = entry.role or ''
    seat_no = entry.seat_no

    role_points = calculate_role_points(win_side, role, seat_no, first_killed_seat)
    best_points = Decimal(entry.best_count or 0) * BEST_MULTIPLIER
    host_points = entry.host_points or Decimal('0')
    penalties = entry.penalties or Decimal('0')
    si_bonus = calculate_si_bonus(win_side, role, seat_no, first_killed_seat)
    lh_bonus = calculate_lh_bonus(seat_no, first_killed_seat, lh_seats, black_seats)

    return role_points + host_points + best_points - penalties + si_bonus + lh_bonus
