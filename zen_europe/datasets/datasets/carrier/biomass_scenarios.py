from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.carrier.biomass_availability import (
    BiomassAvailability,
)


class BiomassScenarioAvailability(BiomassAvailability):
    """Dataset class for the biomass potentials of the factor method.

    The potentials are computed outside ZEN-europe (thesis folder
    ``Sustainable_Biomass/factor_method``, script ``export_zen.py``) and
    written to ``biomass_potentials.csv``. For every bio-commodity, country and
    year::

        P_sus    = T x E x L x P       ecological extraction limit, land, policy
        P_energy = P_sus x (1 - C)     minus cascading / material use
        P        = M x P_energy        collection / mobilisation

    with T the technical potential from ENSPRESO (High divided by the factors
    ENSPRESO documents; never below today's use from Eurostat) and the factors
    set per scenario from the literature. In 2020 the potential equals today's
    use.

    Scenarios: ``S1`` (business as usual), ``S2`` (energy security), ``S3``
    (materials & carbon sink), ``S4`` (ancillary only) and ``TECH`` (technical
    potential T, domestic, without imports). Codes: the ENSPRESO codes, 5112
    (biowaste, Mopo-based), UCO (domestic used cooking oil, Concawe), IMP_UCO and
    IMP_PELLETS (imports). Animal fats are not included. Years 2020-2050 every 10
    years, values in PJ/a.
    """

    name = "biomass_scenario_availability"
    _source_label: ClassVar[str] = (
        "biomass potentials of the factor method (ENSPRESO technical potential "
        "x scenario factors, biomass_potentials.csv)"
    )
    COLUMNS: ClassVar[list[str]] = [
        "Year",
        "Scenario",
        "NUTS0",
        "Energy Commodity",
        "Value",
    ]

    def __init__(self, source_path: Path | str | None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Biomass potentials S1-S4 of the factor method based on ENSPRESO",
            author=["Joint Research Centre (JRC)", "Eurostat", "Concawe"],
            publication="Own calculation from ENSPRESO (Ruiz et al. 2019) with "
            "factors from the literature, today's use from Eurostat energy "
            "balances, UCO and import potentials from Concawe (Panoutsou & "
            "Maniatis 2021)",
            publication_year=2026,
            url="https://doi.org/10.1016/j.esr.2019.100379",
        )

    def _set_path(self) -> Path:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path / "02-carrier" / "biomass" / "biomass_potentials.csv"

    def _set_data(self) -> pd.DataFrame:
        data = pd.read_csv(self.path, dtype={"Energy Commodity": str})
        missing = set(self.COLUMNS) - set(data.columns)
        if missing:
            raise ValueError(f"Columns missing in {self.path.name}: {sorted(missing)}")
        return data[self.COLUMNS]
