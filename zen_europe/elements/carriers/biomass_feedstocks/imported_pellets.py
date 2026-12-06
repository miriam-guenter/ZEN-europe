from __future__ import annotations

from typing import ClassVar

from zen_creator import SourceInformation
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.datasets.carrier.biomass_scenarios import (
    BiomassScenarioAvailability,
)

from .biomass_feedstock import BiomassFeedstock


class ImportedPellets(BiomassFeedstock):
    """Pellets imported from outside Europe: wood pellets and pellets from
    agricultural residues, routed into solid_biomass and woody_biomass.

    The potential is the Concawe import potential (EU27+UK) of both pellet
    streams, distributed to countries in proportion to the technical potential
    of stemwood (wood pellets) and straw (residue pellets), code IMP_PELLETS in
    BiomassScenarioAvailability. By default, imports are held at the 2020 level
    (sheet 'Import scenarios' of biomass_scenarios.xlsx)."""

    name: str = "imported_pellets"
    _biomass_types = ["IMP_PELLETS"]
    _availability_dataset = BiomassScenarioAvailability
    _default_scenario = "default"
    _has_ens_levels = False

    # industrial wood pellets, 90-day spot, cif NWE: 40.24 USD/MWh at 1.03 USD/EUR
    PRICE_PER_MWH: ClassVar[float] = 40.24 / 1.03  # EUR/MWh
    PRICE_MONEY_YEAR: ClassVar[int] = 2025

    def _set_price_import(self) -> Attribute:
        """Spot price of industrial wood pellets delivered to northwest Europe,
        used for both pellet types."""
        return self._fixed_price_import(
            price=self.PRICE_PER_MWH,
            base_year=self.PRICE_MONEY_YEAR,
            source=SourceInformation(
                description=(
                    "Argus Biomass Markets, 15 January 2025: industrial wood pellets, "
                    "90-day spot, cif northwest Europe 40.24 USD/MWh, converted at "
                    "1.03 USD/EUR (about 39 EUR/MWh) and inflated to the price year. "
                    "Used for pellets from agricultural residues as well, which have "
                    "no traded market price."
                ),
                metadata=MetaData(
                    name="argus_biomass_markets_2025_01_15",
                    title="Argus Biomass Markets, 15 January 2025 (sample report)",
                    author=["Argus Media"],
                    publication="Argus Biomass Markets",
                    publication_year=2025,
                    url=(
                        "https://view.argusmedia.com/rs/584-BUW-606/images/"
                        "BIO-Sample-Report-Argus%20Biomass%20Markets%20%282025-01-15%29.pdf"
                    ),
                ),
            ),
        )
