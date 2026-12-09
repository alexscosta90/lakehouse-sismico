"""Emite o relatório JSON de integridade do snapshot para execução local."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from seismic_dashboard.data.manifest import DEFAULT_SNAPSHOT, SnapshotError
from seismic_dashboard.data.repository import validate_snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--snapshot", type=Path, default=DEFAULT_SNAPSHOT, help="Diretório do snapshot."
    )
    args = parser.parse_args()

    try:
        report = validate_snapshot(args.snapshot)
    except SnapshotError as exc:
        print(exc, file=sys.stderr)
        if exc.__cause__ is not None:
            print(exc.__cause__, file=sys.stderr)
        return 2

    print(json.dumps(asdict(report), default=str, ensure_ascii=False, indent=2))
    return int(bool(report.silver_issues or report.gold_issues))


if __name__ == "__main__":
    sys.exit(main())
