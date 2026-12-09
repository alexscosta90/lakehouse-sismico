"""Identidade dos catálogos e formatação da interface."""

from dataclasses import dataclass
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
NUMBER_SEPARATORS = str.maketrans(",.", ".,")


@dataclass(frozen=True)
class Catalog:
    acronym: str
    name: str
    translation: str
    color: str
    ink: str
    url: str
    description: str = ""


CATALOGS = {
    "emsc": Catalog(
        "EMSC",
        "European-Mediterranean Seismological Centre",
        "Centro Sismológico Euro-Mediterrânico",
        "#0284C7",
        "#075985",
        "https://www.emsc-csem.org/",
        "Reúne observações de redes e instituições sismológicas de vários países.",
    ),
    "usgs": Catalog(
        "USGS",
        "United States Geological Survey",
        "Serviço Geológico dos Estados Unidos",
        "#F97316",
        "#9A3412",
        "https://www.usgs.gov/",
        "Publica registros de terremotos dos Estados Unidos e de redes parceiras no mundo.",
    ),
}


def format_number(value: int | float, decimals: int = 0) -> str:
    formatted = (
        f"{value:,}"
        if isinstance(value, int) and decimals == 0
        else f"{value:,.{decimals}f}"
    )
    return formatted.translate(NUMBER_SEPARATORS)
