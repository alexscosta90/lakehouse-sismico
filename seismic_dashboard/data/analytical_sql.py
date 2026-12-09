"""Agregações sobre a CTE `filtered`, compartilhada por todas as páginas."""

from seismic_dashboard.domain.filters import DEEP_KM, SHALLOW_KM

VALID_COORDINATES = "isfinite(latitude) AND isfinite(longitude) AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180"
MAGNITUDE = "CASE WHEN isfinite(magnitude) THEN magnitude END"
DEPTH = "CASE WHEN isfinite(profundidade_km) THEN profundidade_km END"
EVENT_COLUMNS = (
    "fonte",
    "id",
    "evento_em",
    "magnitude",
    "tipo_magnitude",
    "lugar",
    "longitude",
    "latitude",
    "profundidade_km",
    "tipo",
    "url",
)
EVENT_PROJECTION = f"""
    fonte, id, evento_em, {MAGNITUDE} AS magnitude, tipo_magnitude, lugar,
    CASE WHEN isfinite(longitude) THEN longitude END AS longitude,
    CASE WHEN isfinite(latitude) THEN latitude END AS latitude,
    {DEPTH} AS profundidade_km, tipo, url
"""

PROFILE = """
    SELECT min(magnitude) FILTER (WHERE isfinite(magnitude)),
           max(magnitude) FILTER (WHERE isfinite(magnitude)),
           min(profundidade_km) FILTER (WHERE isfinite(profundidade_km)),
           max(profundidade_km) FILTER (WHERE isfinite(profundidade_km)),
           list_sort(list(DISTINCT tipo) FILTER (WHERE tipo IS NOT NULL)),
           list_sort(list(DISTINCT tipo_magnitude) FILTER (WHERE tipo_magnitude IS NOT NULL))
    FROM filtered
"""
SUMMARY = f"""
    SELECT count(*), count(*) FILTER (WHERE tipo = ?), max({MAGNITUDE}), avg({MAGNITUDE}),
           median({DEPTH}), count(*) FILTER (WHERE isfinite(magnitude) AND magnitude >= 5),
           count(DISTINCT date_trunc('month', evento_em)), count(*) FILTER (WHERE {VALID_COORDINATES}),
           count(*) FILTER (WHERE isfinite(magnitude) AND isfinite(profundidade_km)),
           count(*) FILTER (WHERE isfinite(magnitude)), count(*) FILTER (WHERE isfinite(profundidade_km)),
           count(*) FILTER (WHERE isfinite(profundidade_km) AND profundidade_km < 0)
    FROM filtered
"""
BY_CATALOG = "SELECT fonte, count(*), count(*) FILTER (WHERE tipo = ?) FROM filtered GROUP BY fonte ORDER BY fonte"
TIME_SERIES = """
    SELECT date_trunc(?, evento_em)::DATE AS periodo, fonte, count(*)
    FROM filtered GROUP BY periodo, fonte ORDER BY periodo, fonte
"""
MAGNITUDE_HISTOGRAM = """
    SELECT fonte, faixa, total, 100.0 * total / sum(total) OVER (PARTITION BY fonte) AS percentual
    FROM (
        SELECT fonte, floor(magnitude * 2) / 2 AS faixa, count(*) AS total
        FROM filtered WHERE isfinite(magnitude) GROUP BY fonte, faixa
    ) bins ORDER BY faixa, fonte
"""
DEPTH_BANDS = f"""
    SELECT fonte,
           CASE WHEN NOT coalesce(isfinite(profundidade_km), false) THEN 3
                WHEN profundidade_km <= {SHALLOW_KM} THEN 0
                WHEN profundidade_km <= {DEEP_KM} THEN 1
                ELSE 2 END AS faixa, count(*)
    FROM filtered GROUP BY fonte, faixa ORDER BY faixa, fonte
"""
SCATTER = """
    SELECT fonte, magnitude, profundidade_km, evento_em, lugar
    FROM filtered WHERE isfinite(magnitude) AND isfinite(profundidade_km)
    ORDER BY row_number() OVER (PARTITION BY fonte ORDER BY hash(fonte,id), id), fonte
    LIMIT ?
"""
DENSITY = f"""
    SELECT least(119, floor((longitude + 180) / 3))::INTEGER AS x,
           least(59, floor((latitude + 90) / 3))::INTEGER AS y, count(*) AS total
    FROM filtered WHERE {VALID_COORDINATES} GROUP BY x, y ORDER BY y, x
"""
POINTS = f"""
    SELECT {EVENT_PROJECTION} FROM filtered WHERE {VALID_COORDINATES}
    ORDER BY magnitude DESC NULLS LAST, evento_em DESC, fonte, id LIMIT ?
"""
DETAIL = f"SELECT {EVENT_PROJECTION} FROM filtered WHERE fonte = ? AND id = ?"
SORT_COLUMNS = {
    "date": "evento_em",
    "magnitude": "magnitude",
    "depth": "profundidade_km",
}


def record_order(sort: str, descending: bool) -> str:
    direction = "DESC" if descending else "ASC"
    return f"{SORT_COLUMNS[sort]} {direction} NULLS LAST, fonte, id"


def record_page(sort: str, descending: bool) -> str:
    return f"SELECT {EVENT_PROJECTION} FROM filtered ORDER BY {record_order(sort, descending)} LIMIT ? OFFSET ?"
