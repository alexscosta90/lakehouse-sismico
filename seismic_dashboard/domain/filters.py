"""Semântica do recorte, independente do Streamlit e do motor SQL."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

MONTHS = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
SHALLOW_KM = 70
DEEP_KM = 300
DepthMode = Literal["all", "shallow", "middle", "deep", "custom"]
EventMode = Literal["earthquake", "all", "other", "custom"]
Grain = Literal["day", "week", "month"]


@dataclass(frozen=True)
class Period:
    start: date
    end_exclusive: date

    @classmethod
    def inclusive(cls, start: date, end: date) -> "Period":
        if end < start:
            raise ValueError("A data final deve ser igual ou posterior à inicial.")
        return cls(start, end + timedelta(days=1))


@dataclass(frozen=True)
class GeographicBounds:
    west: float
    east: float
    south: float
    north: float

    def __post_init__(self) -> None:
        if not -90 <= self.south < self.north <= 90:
            raise ValueError("Informe latitudes entre −90° e 90°, do sul para o norte.")
        if not (-180 <= self.west <= 180 and -180 <= self.east <= 180):
            raise ValueError("Informe longitudes entre −180° e 180°.")
        if self.longitude_span <= 0:
            raise ValueError("As longitudes devem delimitar uma área.")

    @property
    def crosses_antimeridian(self) -> bool:
        return self.west > self.east

    @property
    def longitude_span(self) -> float:
        return self.east - self.west + (360 if self.crosses_antimeridian else 0)


@dataclass(frozen=True)
class Filters:
    periods: tuple[Period, ...]
    catalogs: tuple[str, ...]
    magnitude: tuple[float, float] | None = None
    depth_mode: DepthMode = "all"
    depth: tuple[float, float] | None = None
    include_missing_depth: bool = True
    event_mode: EventMode = "earthquake"
    event_types: tuple[str, ...] = ()
    magnitude_types: tuple[str, ...] = ()
    place: str = ""
    bounds: GeographicBounds | None = None
    region: str | None = None


def next_month(day: date) -> date:
    return (day.replace(day=28) + timedelta(days=4)).replace(day=1)


def month_periods(
    months: tuple[int, ...], start: date, end: date
) -> tuple[Period, ...]:
    periods = []
    available_end = end + timedelta(days=1)
    for month in sorted(set(months)):
        first = date(start.year, month, 1)
        lower = max(first, start)
        upper = min(next_month(first), available_end)
        if lower < upper:
            if periods and periods[-1].end_exclusive == lower:
                periods[-1] = Period(periods[-1].start, upper)
            else:
                periods.append(Period(lower, upper))
    return tuple(periods)


def time_buckets(periods: tuple[Period, ...], grain: Grain) -> tuple[date, ...]:
    buckets = set()
    for period in periods:
        day = period.start
        if grain == "week":
            day -= timedelta(days=day.weekday())
        elif grain == "month":
            day = day.replace(day=1)
        while day < period.end_exclusive:
            buckets.add(day)
            day = (
                next_month(day)
                if grain == "month"
                else day + timedelta(days=7 if grain == "week" else 1)
            )
    return tuple(sorted(buckets))
