from __future__ import annotations

from typing import ClassVar

from zen_creator import SourceInformation
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.utils.attribute import Attribute

from .biomass_feedstock import BiomassFeedstock


class WasteOils(BiomassFeedstock):
    """Waste oils: used cooking oil (UCO, domestic collection and imports, RED
    III Annex IX Part B), routed 1:1 into oily_biomass for FAME and HVO.

    ENSPRESO has no such potential: domestic UCO is the Concawe collection
    potential (code UCO), imported UCO today's imports (IMP_UCO), scaled per
    scenario in BiomassScenarioAvailability. Animal fats are not included."""

    name: str = "waste_oils"
    _biomass_types = ["UCO", "IMP_UCO"]
    _ens_levels_dataset = None

    LHV: ClassVar[float] = 37.0  # GJ/t
    PRICE_PER_TONNE: ClassVar[float] = 1050.0  # EUR/t
    PRICE_MONEY_YEAR: ClassVar[int] = 2024

    def _set_price_import(self) -> Attribute:
        """Market price of UCO."""
        return self._fixed_price_import(
            price=self.PRICE_PER_TONNE / (self.LHV / 3.6),
            base_year=self.PRICE_MONEY_YEAR,
            source=SourceInformation(
                description=(
                    "Market price of UCO in northwest Europe: midpoint of the 2024 "
                    "range of the Fastmarkets assessment 'UCO DDP NWE' (920-1,175 "
                    f"EUR/t, about {self.PRICE_PER_TONNE:.0f} EUR/t), converted with "
                    f"an LHV of {self.LHV} GJ/t and inflated to the price year."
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
