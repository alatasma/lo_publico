"""Source catalog: official datasets the Andalucía connector knows how to acquire.

Every entry here was verified against the publisher's own pages on 2026-12-08
(see docs/source-inventory.md). The list of period files is NOT hardcoded: it is
discovered on every run from the dataset landing page (`discover_files`), because
the publisher mixes annual ZIPs (closed years) and monthly ZIPs (recent years)
and changes the mix over time.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PLACSP_LICENSE = (
    "Reutilización de información del sector público (Ley 37/2007, RD 1495/2011). "
    "Aviso legal Ministerio de Hacienda: https://www.hacienda.gob.es/es-ES/Paginas/Avisolegal.aspx . "
    "Condiciones: citar la fuente, no desnaturalizar la información, indicar fecha de actualización."
)


@dataclass(frozen=True)
class Dataset:
    source_id: str          # stable id used in paths and metadata
    source_name: str
    landing_url: str        # page that lists the downloadable files
    feed_dir: str           # sindicacion_<n>
    file_stem: str          # file name stem before _YYYY / _YYYYMM
    documented_since: str   # coverage start as stated by the publisher
    license: str = PLACSP_LICENSE
    notes: str = ""
    raw_dir: str = "placsp"
    tags: tuple[str, ...] = field(default_factory=tuple)

    @property
    def file_regex(self) -> re.Pattern[str]:
        return re.compile(
            r'href="(https?://[^"]+/' + re.escape(self.feed_dir) + "/"
            + re.escape(self.file_stem) + r'_(\d{4}|\d{6})\.zip)"',
            re.I,
        )

    def discover_files(self, landing_html: str) -> dict[str, str]:
        """Return {period: url} for every ZIP linked from the landing page."""
        out: dict[str, str] = {}
        for url, period in self.file_regex.findall(landing_html):
            out[period] = url
        return dict(sorted(out.items()))


def select_periods(available: dict[str, str], current_year: int) -> list[str]:
    """Pick a non-redundant set of files covering the whole history.

    Annual file for every closed year (< current_year). For the current year,
    the monthly files (the annual file of the running year is either missing or
    still growing). If a closed year has no annual file but has monthly ones,
    take the monthly ones.
    """
    years = sorted({p[:4] for p in available})
    chosen: list[str] = []
    for y in years:
        monthly = sorted(p for p in available if len(p) == 6 and p.startswith(y))
        if int(y) < current_year and y in available:
            chosen.append(y)
        elif monthly:
            chosen.extend(monthly)
        elif y in available:
            chosen.append(y)
    return chosen


DATASETS: dict[str, Dataset] = {
    d.source_id: d
    for d in [
        Dataset(
            source_id="placsp_licitaciones",
            source_name="PLACSP - Licitaciones en perfiles de contratante alojados en la Plataforma (sin menores)",
            landing_url="https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitacionescontratante.aspx",
            feed_dir="sindicacion_643",
            file_stem="licitacionesPerfilesContratanteCompleto3",
            documented_since="2012-01-01",
            tags=("licitaciones", "adjudicaciones", "formalizaciones"),
        ),
        Dataset(
            source_id="placsp_agregacion",
            source_name="PLACSP - Licitaciones publicadas mediante agregación (plataformas autonómicas, sin menores)",
            landing_url="https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitacionesagregacion.aspx",
            feed_dir="sindicacion_1044",
            file_stem="PlataformasAgregadasSinMenores",
            documented_since="2016-01-01",
            notes="Plataformas autonómicas agregadas en PLACSP (entre ellas, la de la Junta de Andalucía).",
            tags=("licitaciones", "agregacion"),
        ),
        Dataset(
            source_id="placsp_menores",
            source_name="PLACSP - Contratos menores en perfiles de contratante alojados en la Plataforma",
            landing_url="https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/contratosmenores.aspx",
            feed_dir="sindicacion_1143",
            file_stem="contratosMenoresPerfilesContratantes",
            documented_since="2018-01-01",
            tags=("menores",),
        ),
        Dataset(
            source_id="placsp_encargos",
            source_name="PLACSP - Encargos a medios propios",
            landing_url="https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/encargosmediospropios.aspx",
            feed_dir="sindicacion_1383",
            file_stem="EMP_SectorPublico",
            documented_since="2021-07-01",
            tags=("encargos",),
        ),
        Dataset(
            source_id="placsp_cpm",
            source_name="PLACSP - Consultas preliminares de mercado",
            landing_url="https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/consultaspreliminaresmercado.aspx",
            feed_dir="sindicacion_1403",
            file_stem="CPM_SectorPublico",
            documented_since="2022-04-01",
            tags=("cpm",),
        ),
    ]
}

# Single-file resources (no periods)
STATIC_RESOURCES: dict[str, dict[str, str]] = {
    "placsp_organos": {
        "source_name": "PLACSP - Órganos de contratación alojados en la Plataforma (XLSX)",
        "landing_url": "https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitaciones_plataforma_contratacion.aspx",
        "url": "https://contrataciondelsectorpublico.gob.es/datosabiertos/OrganosContratacion.xlsx",
        "raw_dir": "placsp",
        "license": PLACSP_LICENSE,
    },
    "placsp_doc_resumen": {
        "source_name": "PLACSP - Documento resumen de datos abiertos (PDF)",
        "landing_url": "https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitaciones_plataforma_contratacion.aspx",
        "url": "https://contrataciondelsectorpublico.gob.es/datosabiertos/DGPE_PLACSP_ResumenDatosAbiertos.pdf",
        "raw_dir": "placsp",
        "license": PLACSP_LICENSE,
    },
    "placsp_doc_sindicacion": {
        "source_name": "PLACSP - Especificación del formato de sindicación (PDF)",
        "landing_url": "https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitaciones_plataforma_contratacion.aspx",
        "url": "https://contrataciondelsectorpublico.gob.es/datosabiertos/especificacion-sindicacion.pdf",
        "raw_dir": "placsp",
        "license": PLACSP_LICENSE,
    },
}
