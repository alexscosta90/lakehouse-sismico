"""Compila um recorte em predicados parametrizados para a Silver."""

from seismic_dashboard.data.analytical_sql import VALID_COORDINATES
from seismic_dashboard.data.reconciliation import REGION_SQL
from seismic_dashboard.data.repository import EARTHQUAKE
from seismic_dashboard.domain.filters import DEEP_KM, SHALLOW_KM, Filters


def compile_filters(filters: Filters) -> tuple[str, list[object]]:
    if not filters.periods or not filters.catalogs:
        return "FALSE", []

    ranges = " OR ".join("(evento_em >= ? AND evento_em < ?)" for _ in filters.periods)
    where = [f"({ranges})", "fonte IN (SELECT unnest(?))"]
    parameters: list[object] = [
        bound
        for period in filters.periods
        for bound in (period.start, period.end_exclusive)
    ]
    parameters.append(list(filters.catalogs))

    if filters.magnitude is not None:
        where.append("isfinite(magnitude) AND magnitude BETWEEN ? AND ?")
        parameters.extend(filters.magnitude)

    if filters.depth_mode == "all":
        if not filters.include_missing_depth:
            where.append("isfinite(profundidade_km)")
    else:
        depth_conditions = {
            "shallow": ("profundidade_km <= ?", [SHALLOW_KM]),
            "middle": (
                "profundidade_km > ? AND profundidade_km <= ?",
                [SHALLOW_KM, DEEP_KM],
            ),
            "deep": ("profundidade_km > ?", [DEEP_KM]),
            "custom": ("profundidade_km BETWEEN ? AND ?", list(filters.depth or ())),
        }
        clause, values = depth_conditions[filters.depth_mode]
        if filters.depth_mode == "custom" and filters.depth is None:
            raise ValueError(
                "O intervalo personalizado de profundidade requer dois limites."
            )
        depth_clause = f"(isfinite(profundidade_km) AND {clause})"
        missing = "NOT coalesce(isfinite(profundidade_km), false)"
        where.append(
            f"({depth_clause} OR {missing})"
            if filters.include_missing_depth
            else depth_clause
        )
        parameters.extend(values)

    if filters.event_mode == "earthquake":
        where.append("tipo = ?")
        parameters.append(EARTHQUAKE)
    elif filters.event_mode == "other":
        where.append("tipo IS NOT NULL AND tipo <> ?")
        parameters.append(EARTHQUAKE)
    elif filters.event_mode == "custom":
        if not filters.event_types:
            return "FALSE", []
        where.append("tipo IN (SELECT unnest(?))")
        parameters.append(list(filters.event_types))

    if filters.magnitude_types:
        where.append("tipo_magnitude IN (SELECT unnest(?))")
        parameters.append(list(filters.magnitude_types))
    if text := filters.place.strip():
        where.append("contains(lower(lugar), lower(?))")
        parameters.append(text)

    if bounds := filters.bounds:
        where.append(VALID_COORDINATES)
        where.append("latitude BETWEEN ? AND ?")
        parameters.extend((bounds.south, bounds.north))
        where.append(
            "(longitude >= ? OR longitude <= ?)"
            if bounds.crosses_antimeridian
            else "longitude BETWEEN ? AND ?"
        )
        parameters.extend((bounds.west, bounds.east))

    if filters.region is not None:
        where.append(f"({REGION_SQL}) = ?")
        parameters.append(filters.region)

    return " AND ".join(where), parameters
