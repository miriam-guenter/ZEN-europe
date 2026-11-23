from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.carrier.enspreso_biomass import (
    EnspresoBiomassAvailability,
)


class MopoBiomassAvailability(EnspresoBiomassAvailability):
    """Dataset class for the Mopo biomass potential data.

    The biomass potentials of the Mopo Pan-European dataset were produced by
    VTT (Louis et al. 2024, https://doi.org/10.5281/zenodo.14220992), mainly
    from S2Biom. They are given per NUTS3 region and Mopo scenario (low,
    medium, high) without a year dimension.

    The NUTS3 potentials are aggregated to NUTS0 and brought into the format of
    the ENSPRESO NUTS0 energy-commodity table, so that the ENSPRESO methods for
    the import availability can be reused:

    - "Energy Commodity" is the Mopo type_id as a string, e.g. "5112".
    - "Scenario" maps the Mopo scenarios to ENS_Low, ENS_Med and ENS_High.
    - "Year": the potentials are constant over the ENSPRESO years.

    Mopo type_ids of organic waste:
    5100 biowaste total (only reported for NO), 5111 biowaste unseparately
    collected, 5112 biowaste separately collected; wood waste is 5211 and 5212.
    """

    name = "mopo_biomass_availability"
    _source_label = "Mopo (VTT) NUTS3 biomass potentials aggregated to NUTS0"

    # Mopo scenario -> ENSPRESO scenario name used by the biomass feedstocks
    _SCENARIOS: ClassVar[dict[str, str]] = {
        "low": "ENS_Low",
        "medium": "ENS_Med",
        "high": "ENS_High",
    }
    # Mopo has no year dimension: potentials are kept constant over these years
    _YEARS: ClassVar[list[int]] = [2010, 2020, 2030, 2040, 2050]
    # Countries that only report the biowaste total (5100). It is split into
    # unseparately (5111) and separately (5112) collected biowaste with the mean
    # share of the proxy countries, following the JRC proxy for Norway's waste
    # potentials (Ruiz et al. 2015, JRC-EU-TIMES bioenergy potentials, sec. 4.3).
    _BIOWASTE_PROXY_NODES: ClassVar[dict[str, list[str]]] = {"NO": ["SE", "DK"]}

    def __init__(self, source_path: Path | str | None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Mopo: Pan-European Dataset for Energy System Planning",
            author=["EPRI Europe DAC", "Porras Cabrera, Álvaro"],
            publication="Zenodo",
            publication_year=2026,
            url="https://doi.org/10.5281/zenodo.23496362",
        )

    def _set_path(self) -> Path:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path / "02-carrier" / "biomass" / "db_biomass_ener_mopo.csv"

    def _set_data(self) -> pd.DataFrame:
        raw = pd.read_csv(self.path)
        assert (raw["unit"] == "PJ").all(), "Unexpected unit in Mopo biomass data."
        potential = (
            raw.groupby(["scenario", "nuts0", "type_id"])["quantity"]
            .sum()
            .unstack("type_id", fill_value=0.0)
        )
        potential = self._split_biowaste_total(potential)
        potential = potential.stack().rename("Value").reset_index()
        potential = potential.rename(
            columns={"nuts0": "NUTS0", "type_id": "Energy Commodity"}
        )
        potential["Scenario"] = potential["scenario"].map(self._SCENARIOS)
        potential["Energy Commodity"] = potential["Energy Commodity"].astype(str)
        potential["units"] = "PJ"
        potential = potential[["Scenario", "NUTS0", "Energy Commodity", "Value", "units"]]
        data = pd.concat(
            [potential.assign(Year=year) for year in self._YEARS], ignore_index=True
        )
        return data[["Year", "Scenario", "NUTS0", "Energy Commodity", "Value", "units"]]

    # -------- methods ------------------------

    def _split_biowaste_total(self, potential: pd.DataFrame) -> pd.DataFrame:
        """Split the biowaste total (5100) of the proxy nodes into unseparately
        (5111) and separately (5112) collected biowaste.

        :param potential: Potential in PJ, indexed by (scenario, nuts0) with one
            column per Mopo type_id.

        Returns:
            The potential with the biowaste total of the proxy nodes split.
        """
        potential = potential.copy()
        biowaste = potential[5111] + potential[5112]
        separate_share = potential[5112] / biowaste.where(biowaste > 0)
        for node, proxies in self._BIOWASTE_PROXY_NODES.items():
            for scenario in potential.index.get_level_values("scenario").unique():
                share = separate_share.loc[scenario].loc[proxies].mean()
                total = potential.loc[(scenario, node), 5100]
                potential.loc[(scenario, node), 5112] += share * total
                potential.loc[(scenario, node), 5111] += (1 - share) * total
                potential.loc[(scenario, node), 5100] = 0.0
        return potential
