"""Contrato da exportação de 2025 e resolução dos arquivos locais."""

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

DEFAULT_SNAPSHOT = (
    Path(__file__).resolve().parents[2] / "data" / "snapshots" / "snapshot_2025"
)

TABLE_SCHEMAS = {
    "eventos": (
        ("fonte", "string"),
        ("id", "string"),
        ("evento_em", "timestamp"),
        ("magnitude", "double"),
        ("tipo_magnitude", "string"),
        ("lugar", "string"),
        ("longitude", "double"),
        ("latitude", "double"),
        ("profundidade_km", "double"),
        ("tipo", "string"),
        ("url", "string"),
    ),
    "terremotos_por_mes": (
        ("mes", "date"),
        ("fonte", "string"),
        ("terremotos", "long"),
        ("magnitude_media", "double"),
        ("magnitude_max", "double"),
        ("m5_ou_mais", "long"),
    ),
    "terremotos_por_magnitude": (
        ("fonte", "string"),
        ("grau_magnitude", "long"),
        ("total_terremotos", "long"),
        ("percentual", "decimal(27,2)"),
    ),
    "terremotos_por_regiao": (
        ("fonte", "string"),
        ("regiao", "string"),
        ("terremotos", "long"),
        ("m5_ou_mais", "long"),
        ("magnitude_max", "double"),
        ("profundidade_media_km", "double"),
    ),
}


class SnapshotError(ValueError):
    """Snapshot ausente, ilegível ou incompatível com o contrato."""


@dataclass(frozen=True)
class SnapshotManifest:
    snapshot_id: str
    created_at_utc: datetime
    period_start: date
    period_end: date
    sources: tuple[str, ...]
    row_counts: dict[str, int]


def load_manifest(directory: Path = DEFAULT_SNAPSHOT) -> SnapshotManifest:
    manifest_path = directory / "manifest.json"
    expected_files = {f"{table}.parquet": table for table in TABLE_SCHEMAS}
    missing = [
        name
        for name in (manifest_path.name, *expected_files)
        if not (directory / name).is_file()
    ]
    if missing:
        raise SnapshotError(
            f"Arquivos ausentes no snapshot {directory.name}: {', '.join(missing)}."
        )

    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        snapshot_id = payload["snapshot_id"]
        created_at = datetime.fromisoformat(payload["manifesto_criado_em_utc"])
        period_start = date.fromisoformat(payload["periodo_inicio"])
        period_end = date.fromisoformat(payload["periodo_fim"])
        sources = tuple(source.lower() for source in payload["fontes"])
        files = payload["arquivos"]
        entries = {entry["nome"]: entry for entry in files}
        grain = payload["grao_silver"]
        scope = payload["escopo_analitico"]
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise SnapshotError(
            "O manifest.json está ilegível ou tem campos obrigatórios inválidos."
        ) from exc

    if not isinstance(snapshot_id, str) or not snapshot_id.strip():
        raise SnapshotError("O manifesto deve identificar o snapshot.")
    if (period_start, period_end) != (date(2025, 1, 1), date(2025, 12, 31)):
        raise SnapshotError(
            "O período do manifesto deve abranger janeiro a dezembro de 2025."
        )
    if created_at.utcoffset() != timedelta(0):
        raise SnapshotError("A data de criação do manifesto deve estar em UTC.")
    if sorted(sources) != ["emsc", "usgs"]:
        raise SnapshotError(
            "O manifesto deve declarar os catálogos EMSC e USGS uma vez cada."
        )
    if grain != ["fonte", "id"] or scope != "tipo = 'earthquake'":
        raise SnapshotError("O grão ou o escopo analítico do manifesto é incompatível.")
    if set(entries) != set(expected_files) or len(entries) != len(files):
        raise SnapshotError(
            "A lista de Parquets no manifesto deve conter os quatro arquivos do contrato."
        )

    row_counts = {}
    for name, table in expected_files.items():
        try:
            count = entries[name]["total_linhas"]
            schema = tuple(
                (field["name"], field["type"])
                for field in entries[name]["schema"]["fields"]
            )
        except (TypeError, KeyError) as exc:
            raise SnapshotError(
                f"Contagem ou schema ausente no manifesto para {name}."
            ) from exc
        if type(count) is not int or count < 0:
            raise SnapshotError(f"Contagem do manifesto inválida para {name}.")
        if schema != TABLE_SCHEMAS[table]:
            raise SnapshotError(
                f"O schema declarado no manifesto diverge do contrato de {name}."
            )
        row_counts[table] = count

    return SnapshotManifest(
        snapshot_id, created_at, period_start, period_end, sources, row_counts
    )
