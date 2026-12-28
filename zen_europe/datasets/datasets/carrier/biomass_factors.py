from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class BiomassFactors(Dataset[dict[str, pd.DataFrame]]):
    """Dataset class for the factors of the biomass factor method.

    The factors are set per biomass group and scenario from the literature
    (thesis workbook ``Sustainable_Biomass/factor_method/factor_inputs.xlsx``,
    exported by ``export_factors.py``). BiomassPotentials applies them to the
    ENSPRESO and Mopo potentials. Tables in ``02-carrier/biomass/factor_method``:

    - factors: Scenario, Year, Group, Energy Commodity, NUTS0, t, E, L, P, C,
      M, source. Rows without NUTS0 hold the EU27 factors; a row with NUTS0
      replaces them for that country, where the factor comes from country data
      (e.g. Concawe's material use of sawmill by-products). t is the
      theoretical potential relative to the base of the code (ENSPRESO High;
      Mopo High for 5112; Concawe for UCO), for imports the scenario's import
      volume relative to today's. E (extraction limit), L (land), P (policy
      eligibility), C (cascading / material use) and M (mobilisation) are means
      of the group. Year 2020 only where a scenario applies from 2020.
    - groups: Group, Energy Commodity, kind (domestic, import),
      today_share_of_T (today's use as a share of the theoretical potential).
    - agri_shares: NUTS0, Year, Group, Share: split of ENSPRESO code
      MINBIOAGRW1 into straw, prunings, olive pits, silage maize and other
      residues (ENSPRESO High, sheet "ENER - NUTS2 BioCom E").
    - current_use: NUTS0, Group, Energy Commodity, Value: today's use
      (Eurostat energy balances 2021-2023), PJ/a.
    - uco_potential: NUTS0, Year, Value: domestic used-cooking-oil collection
      potential (Concawe), PJ/a.
    """

    name = "biomass_factors"
    TABLES: ClassVar[tuple[str, ...]] = (
        "factors",
        "groups",
        "agri_shares",
        "current_use",
        "uco_potential",
    )

    def __init__(self, source_path: Path | str | None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Factors of the biomass factor method (E, L, P, C, M) per group "
            "and scenario",
            author=["Joint Research Centre (JRC)", "Eurostat", "Concawe"],
            publication="Own calculation with factors from the literature, today's "
            "use from Eurostat energy balances and UCO and import potentials from "
            "Concawe (Panoutsou & Maniatis 2021), applied to ENSPRESO "
            "(Ruiz et al. 2019)",
            publication_year=2026,
            url="https://doi.org/10.1016/j.esr.2019.100379",
        )

    def _set_path(self) -> Path:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path / "02-carrier" / "biomass" / "factor_method"

    def _set_data(self) -> dict[str, pd.DataFrame]:
        return {
            table: pd.read_csv(
                self.path / f"{table}.csv", dtype={"Energy Commodity": str}
            )
            for table in self.TABLES
        }
