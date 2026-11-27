from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator import ConversionTechnology
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class LigninExtraction(ConversionTechnology):
    """Extraction of lignin from black liquor (LignoBoost), sold as solid biomass.

    The extracted lignin no longer reaches the recovery boiler, so the pulp mill
    loses its heat, its electricity and the CO2 that recovery_boiler_CCS could
    capture."""

    name: str = "lignin_extraction"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """Lignin, as solid biomass."""
        return Attribute(
            "reference_carrier", default_value=["solid_biomass"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """Black liquor."""
        return Attribute("input_carrier", default_value=["black_liquor"], element=self)

    def _set_output_carrier(self) -> Attribute:
        """Lignin, as solid biomass."""
        return Attribute(
            "output_carrier", default_value=["solid_biomass"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_conversion_factor(self) -> Attribute:
        """Black liquor per lignin."""
        return self._paper.get_conversion_factor_lignin_extraction(self)

    def _set_lifetime(self) -> Attribute:
        """Lifetime of chemical pulping from JRC-EU-TIMES."""
        return self._paper.get_lifetime(self, stage="pulp")

    def _set_capex_specific_conversion(self) -> Attribute:
        """Investment of the LignoBoost plant at Stora Enso Sunila."""
        return self._paper.get_capex_lignin_extraction(self)

    def _set_capacity_limit(self) -> Attribute:
        """The share of today's black liquor that can be extracted as lignin."""
        return self._paper.get_capacity_limit_lignin_extraction(self)

    @property
    def _paper(self) -> PaperProductionData:
        return PaperProductionData(self.settings, self.source_path)
