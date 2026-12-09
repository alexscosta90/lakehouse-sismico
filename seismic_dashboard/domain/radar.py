"""Intervalos temporais e geográficos usados no Radar sísmico."""

from datetime import date
from math import log2

from seismic_dashboard.domain.filters import GeographicBounds, Period, next_month

AREAS = {
    "América do Sul": GeographicBounds(-92, -30, -60, 15),
    "Ásia": GeographicBounds(26, 180, -12, 82),
    "Oceano Pacífico": GeographicBounds(120, -68, -62, 66),
}


def intersect_month(periods: tuple[Period, ...], month: date) -> tuple[Period, ...]:
    start = month.replace(day=1)
    end = next_month(start)
    return tuple(
        Period(max(start, period.start), min(end, period.end_exclusive))
        for period in periods
        if period.start < end and start < period.end_exclusive
    )


def next_playback_month(months: tuple[date, ...], current: date | None) -> date | None:
    if current not in months:
        return months[0] if months else None
    upcoming = months[months.index(current) + 1 :]
    return upcoming[0] if upcoming else None


def initial_view(bounds: GeographicBounds | None) -> tuple[float, float, float]:
    if bounds is None:
        return 0.0, 12.0, 0.45
    longitude = (bounds.west + bounds.longitude_span / 2 + 180) % 360 - 180
    latitude = (bounds.north + bounds.south) / 2
    width = max(bounds.longitude_span, (bounds.north - bounds.south) * 1.6)
    return longitude, latitude, max(0.0, min(8.0, log2(270 / width)))
