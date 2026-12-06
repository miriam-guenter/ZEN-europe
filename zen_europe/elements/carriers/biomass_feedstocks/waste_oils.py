from __future__ import annotations

from typing import ClassVar

from zen_creator import SourceInformation
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.datasets.carrier.biomass_scenarios import (
    BiomassScenarioAvailability,
)

from .biomass_feedstock import BiomassFeedstock


class WasteOils(BiomassFeedstock):
    """Waste oils and fats: used cooking oil (UCO, domestic collection and
    imports) and animal fats of categories 1 and 2 (RED III Annex IX Part B),
    routed 1:1 into oily_biomass for FAME and HVO.

    ENSPRESO has no such potential. It is taken from BiomassScenarioAvailability:
    domestic UCO from Concawe (code UCO), animal fats from EFPRA (ANIFAT) and
    imported UCO from Concawe (IMP_UCO). By default, imports are held at the
    2020 level (sheet 'Import scenarios' of biomass_scenarios.xlsx)."""

    name: str = "waste_oils"
    _biomass_types = ["UCO", "ANIFAT", "IMP_UCO"]
    _availability_dataset = BiomassScenarioAvailability
    _default_scenario = "default"
    _has_ens_levels = False

    LHV: ClassVar[float] = 37.0  # GJ/t, as in biomass_scenarios.xlsx
    PRICE_PER_TONNE: ClassVar[float] = 1050.0  # EUR/t
    PRICE_MONEY_YEAR: ClassVar[int] = 2024

    def _set_price_import(self) -> Attribute:
        """Market price of UCO, also used for animal fats."""
        return self._fixed_price_import(
            price=self.PRICE_PER_TONNE / (self.LHV / 3.6),
            base_year=self.PRICE_MONEY_YEAR,
            source=SourceInformation(
                description=(
                    "Market price of UCO in northwest Europe: midpoint of the 2024 "
                    "range of the Fastmarkets assessment 'UCO DDP NWE' (920-1,175 "
                    f"EUR/t, about {self.PRICE_PER_TONNE:.0f} EUR/t), converted with "
                    f"an LHV of {self.LHV} GJ/t and inflated to the price year. Used "
                    "for animal fats as well (cat. 1 and 2 fats trade below UCO, so "
                    "this is a conservative assumption)."
                ),
                metadata=MetaData(
                    name="fastmarkets_uco_2024",
                    title="UCO prices reach two-year high in 2024, increases to "
                    "continue in 2025 amid demand",
                    author=["Fastmarkets"],
                    publication="Fastmarkets",
                    publication_year=2025,
                    url="https://www.fastmarkets.com/insights/uco-prices-reach-"
                    "two-year-high-in-2024-increases-to-continue-in-2025-amid-demand/",
                ),
            ),
        )
