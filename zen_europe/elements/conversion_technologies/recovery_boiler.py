from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator import ConversionTechnology
from zen_creator.datasets.datasets.metadata import AssumptionInformation
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class RecoveryBoiler(ConversionTechnology):
    """Recovery boiler of a chemical pulp mill with its back-pressure turbine: it
    burns the black liquor for process heat (150-200 °C) and electricity.

    It is modeled as combined heat and power, since pulp mills generate most of
    their electricity from the recovery boiler steam; the condensing power of
    surplus steam is not modeled."""

    name: str = "recovery_boiler"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """Heat of the 150-200 °C band."""
        return Attribute(
            "reference_carrier", default_value=["heat_industry_150_200"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """Black liquor."""
        return Attribute("input_carrier", default_value=["black_liquor"], element=self)

    def _set_output_carrier(self) -> Attribute:
        """Heat of the 150-200 °C band and electricity."""
        return Attribute(
            "output_carrier",
            default_value=["heat_industry_150_200", "electricity"],
            element=self,
        )

    # ---------- Required methods that are called during object build ----------

    def _set_conversion_factor(self) -> Attribute:
        """Black liquor and electricity per heat, from the Energiforsk (2025)
        reference mills."""
        return self._paper.get_conversion_factor_recovery_boiler(self)

    def _set_lifetime(self) -> Attribute:
        """Lifetime of chemical pulping from JRC-EU-TIMES, of which the recovery
        boiler is part."""
        return self._paper.get_lifetime(self, stage="pulp")

    def _set_capex_specific_conversion(self) -> Attribute:
        """No cost: the costs of pulp mills are not modeled."""
        return self._paper.get_no_cost(self.capex_specific_conversion)

    def _set_opex_specific_fixed(self) -> Attribute:
        """No cost: the costs of pulp mills are not modeled."""
        return self._paper.get_no_cost(self.opex_specific_fixed)

    def _set_opex_specific_variable(self) -> Attribute:
        """No cost: the costs of pulp mills are not modeled."""
        return self._paper.get_no_cost(self.opex_specific_variable)

    def _set_capacity_existing(self) -> Attribute:
        """The heat of today's black liquor."""
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing.set_data(
                default_value=0,
                df=None,
                source=AssumptionInformation(
                    description="We do not consider existing capacities."
                ),
            )
        return self._paper.get_capacity_existing_recovery_boiler(self)

    @property
    def _paper(self) -> PaperProductionData:
        return PaperProductionData(self.settings, self.source_path)
