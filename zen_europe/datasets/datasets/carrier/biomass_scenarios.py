from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.carrier.biomass_availability import (
    BiomassAvailability,
)
from zen_europe.datasets.datasets.carrier.enspreso_biomass import (
    EnspresoBiomassAvailability,
)
from zen_europe.datasets.datasets.carrier.mopo_biomass import MopoBiomassAvailability
from zen_europe.utils.biomass_potentials import compute_biomass_potentials


class BiomassScenarioAvailability(BiomassAvailability):
    """Dataset class for the biomass scenarios S1-S4 and for the feedstocks that
    ENSPRESO does not cover (waste oils, imported pellets).

    The potentials are computed from the ENSPRESO and Mopo potentials and the
    workbook ``biomass_scenarios.xlsx`` (see zen_europe/utils/biomass_potentials.py):
    technical potential x sustainability factor x share left for energy, plus
    imports. Scenarios: ``default`` (only UCO, ANIFAT, IMP_UCO, IMP_PELLETS),
    S1-S4 and TECH (technical potential). Codes: the ENSPRESO codes, 5112 (Mopo
    biowaste), UCO, ANIFAT, IMP_UCO and IMP_PELLETS.
    """

    name = "biomass_scenario_availability"
    _source_label: ClassVar[str] = (
        "biomass scenario potentials (ENSPRESO technical potential x scenario "
        "factors, biomass_scenarios.xlsx)"
    )

    def __init__(self, source_path: Path | str | None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Biomass scenarios S1-S4 based on ENSPRESO",
            author=["Joint Research Centre (JRC)", "Concawe", "VTT (Mopo)"],
            publication="Own calculation from ENSPRESO (Ruiz et al. 2019) with "
            "assumptions from RED III, Ruiz et al. (2015) and Concawe "
            "(Panoutsou & Maniatis 2021); UCO and imports from Concawe, animal "
            "fats from EFPRA (Cerulogy 2023)",
            publication_year=2026,
            url="https://doi.org/10.1016/j.esr.2019.100379",
        )

    def _set_path(self) -> Path:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path / "02-carrier" / "biomass" / "biomass_scenarios.xlsx"

    def _set_data(self) -> pd.DataFrame:
        enspreso = EnspresoBiomassAvailability(self.source_path).data
        mopo = MopoBiomassAvailability(self.source_path).data
        data = compute_biomass_potentials(enspreso, mopo, self.path)
        return data[["Year", "Scenario", "NUTS0", "Energy Commodity", "Value"]]
