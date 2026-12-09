"""Reprodução das três agregações de 04_gold.py em DuckDB."""

from dataclasses import dataclass

from duckdb import DuckDBPyConnection

REGION_SQL = r"""
    CASE
        WHEN lugar IS NULL OR trim(lugar) = '' THEN 'NAO INFORMADA'
        WHEN fonte IN ('usgs', 'emsc') AND lugar LIKE '%,%'
            THEN upper(trim(string_split(lugar, ',')[-1]))
        ELSE upper(trim(regexp_replace(lugar, '\s+', ' ', 'g')))
    END
"""


def _spark_round(expression: str) -> str:
    # Spark uses BigDecimal.valueOf(double) before HALF_UP. Direct casting from
    # DOUBLE would reintroduce binary rounding. The fallback covers large values
    # beyond the decimal's integer capacity, where cents cannot affect a DOUBLE.
    return f"coalesce(round(try_cast(({expression})::VARCHAR AS DECIMAL(38,18)), 2)::DOUBLE, round({expression}, 2))"


# A ordem por ID estabiliza a acumulação de valores DOUBLE no DuckDB.
GOLD_QUERIES = {
    "terremotos_por_mes": f"""
        SELECT date_trunc('month', evento_em)::DATE AS mes,
               fonte, count(*) AS terremotos,
               {_spark_round("avg(magnitude ORDER BY id)")} AS magnitude_media,
               max(magnitude) AS magnitude_max,
               count(*) FILTER (WHERE magnitude >= 5) AS m5_ou_mais
        FROM terremotos
        GROUP BY mes, fonte
    """,
    "terremotos_por_magnitude": """
        SELECT fonte, grau_magnitude, total_terremotos,
               round(
                   100.0 * total_terremotos / sum(total_terremotos) OVER (PARTITION BY fonte), 2
               )::DECIMAL(27,2) AS percentual
        FROM (
            SELECT fonte, floor(magnitude)::BIGINT AS grau_magnitude,
                   count(*) AS total_terremotos
            FROM terremotos
            GROUP BY fonte, grau_magnitude
        )
    """,
    "terremotos_por_regiao": f"""
        WITH lugares AS (
            SELECT fonte, id, magnitude, profundidade_km,
                   {REGION_SQL} AS regiao
            FROM terremotos
        )
        SELECT fonte, regiao, count(*) AS terremotos,
               count(*) FILTER (WHERE magnitude >= 5) AS m5_ou_mais,
               max(magnitude) AS magnitude_max,
               {_spark_round("avg(profundidade_km ORDER BY id)")} AS profundidade_media_km
        FROM lugares
        GROUP BY fonte, regiao
    """,
}


@dataclass(frozen=True)
class GoldValidation:
    table: str
    rows: int
    records: int
    missing_rows: int
    extra_rows: int
    expected_examples: list[dict[str, object]]
    observed_examples: list[dict[str, object]]


def reconcile_gold(
    db: DuckDBPyConnection, earthquake_type: str
) -> tuple[GoldValidation, ...]:
    results = []
    for table, aggregation in GOLD_QUERIES.items():
        count_column = (
            "total_terremotos" if table == "terremotos_por_magnitude" else "terremotos"
        )
        result = db.execute(
            f"""
            WITH terremotos AS (SELECT * FROM eventos WHERE tipo = ?),
                 esperado AS ({aggregation}),
                 observado AS (SELECT * FROM {table}),
                 ausente AS (SELECT * FROM esperado EXCEPT ALL SELECT * FROM observado),
                 extra AS (SELECT * FROM observado EXCEPT ALL SELECT * FROM esperado)
            SELECT count(*), coalesce(sum({count_column}), 0),
                   (SELECT count(*) FROM ausente), (SELECT count(*) FROM extra),
                   (SELECT coalesce(list(amostra), []) FROM (
                       SELECT a AS amostra FROM ausente AS a ORDER BY to_json(a) LIMIT 5
                   )),
                   (SELECT coalesce(list(amostra), []) FROM (
                       SELECT e AS amostra FROM extra AS e ORDER BY to_json(e) LIMIT 5
                   ))
            FROM observado
            """,
            [earthquake_type],
        ).fetchall()[0]
        results.append(GoldValidation(table, *result))
    return tuple(results)
