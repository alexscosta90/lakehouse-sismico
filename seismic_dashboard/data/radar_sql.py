"""Consultas do Radar sobre o mesmo recorte parametrizado das demais páginas."""

from seismic_dashboard.data.analytical_sql import DEPTH, EVENT_PROJECTION, MAGNITUDE
from seismic_dashboard.data.reconciliation import REGION_SQL

HIGHLIGHTS = f"""
    SELECT {EVENT_PROJECTION}
    FROM filtered WHERE isfinite(magnitude)
    ORDER BY magnitude DESC, evento_em DESC, fonte, id
    LIMIT ?
"""

REGION_OPTIONS = f"""
    SELECT DISTINCT label
    FROM (SELECT {REGION_SQL} AS label FROM filtered WHERE fonte = ?) labels
    WHERE label NOT IN ('', 'NAO INFORMADA') ORDER BY label
"""

REGION_RANKING = f"""
    SELECT label, count(*) AS records, max({MAGNITUDE}) AS maximum,
           avg({DEPTH}) AS mean_depth
    FROM (SELECT {REGION_SQL} AS label, magnitude, profundidade_km
          FROM filtered WHERE fonte = ?) labels
    WHERE label NOT IN ('', 'NAO INFORMADA')
    GROUP BY label
    ORDER BY CASE WHEN ? = 'magnitude' THEN maximum END DESC NULLS LAST,
             records DESC, label
    LIMIT ?
"""
