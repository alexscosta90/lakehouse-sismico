"""Contagem de registros por célula para leitura conjunta das duas medidas."""

MAGNITUDE_DEPTH_DENSITY = """
    SELECT floor(magnitude * 2)::BIGINT AS faixa_magnitude,
           floor(profundidade_km / 25)::BIGINT AS faixa_profundidade,
           count(*) AS total
    FROM filtered
    WHERE isfinite(magnitude) AND isfinite(profundidade_km)
    GROUP BY faixa_magnitude, faixa_profundidade
    ORDER BY faixa_magnitude, faixa_profundidade
"""
