from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator import ConversionTechnology
from zen_creator.datasets.datasets.metadata import AssumptionInformation
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.industrial_waste_heat import (
    IndustrialWasteHeat,
)
from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class PulpProduction(ConversionTechnology):
    """Production of pulp from pulpwood, with heat and electricity. It outputs the
    black liquor of chemical pulping, burned in the recovery_boiler, and bark as
    solid biomass.

    The pulpwood, black liquor and bark per tonne of pulp follow the node's mix
    of chemical and mechanical pulp. The energy is the European mix of chemical
    pulp (heat and electricity of chemical pulping) and mechanical pulp (refiner
    electricity, no process heat)."""

    name: str = "pulp_production"
    sector: ClassVar[str] = "paper"
    stage: ClassVar[str] = "pulp"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """Pulp."""
        return Attribute("reference_carrier", default_value=["pulp"], element=self)

    def _set_input_carrier(self) -> Attribute:
        """Pulpwood, electricity and the heat bands of chemical pulping (100-200
        °C)."""
        return Attribute(
            "input_carrier",
            default_value=[
                "pulpwood",
                "electricity",
                "heat_industry_100_150",
                "heat_industry_150_200",
            ],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """Pulp, black liquor, bark (solid biomass) and the waste heat of the
        process."""
        return Attribute(
            "output_carrier",
            default_value=[
                "pulp",
                "black_liquor",
                "solid_biomass",
                *self.settings.operation.waste_heat_carriers,
            ],
            element=self,
        )

    # ---------- Required methods that are called during object build ----------

    def _set_conversion_factor(self) -> Attribute:
        """Pulpwood from FAOSTAT and the pulp yields, black liquor and bark from
        Energiforsk (2025), energy from Rehfeldt (2017), plus the waste heat from
        sEEnergies."""
        return IndustrialWasteHeat(
            self.settings, self.source_path
        ).get_conversion_factor_paper_production(self)

    def _set_lifetime(self) -> Attribute:
        """Lifetime from JRC-EU-TIMES."""
        return self._paper.get_lifetime(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """No cost: the costs of pulp and paper mills are not modeled."""
        return self._paper.get_no_cost(self.capex_specific_conversion)

    def _set_opex_specific_fixed(self) -> Attribute:
        """No cost: the costs of pulp and paper mills are not modeled."""
        return self._paper.get_no_cost(self.opex_specific_fixed)

    def _set_opex_specific_variable(self) -> Attribute:
        """No cost: the costs of pulp and paper mills are not modeled."""
        return self._paper.get_no_cost(self.opex_specific_variable)

    def _set_capacity_existing(self) -> Attribute:
        """Today's pulp production from FAOSTAT."""
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing.set_data(
                default_value=0,
                df=None,
                source=AssumptionInformation(
                    description="We do not consider existing capacities."
                ),
            )
        return self._paper.get_capacity_existing(self)

    def _set_capacity_limit(self) -> Attribute:
        """Today's pulp production from FAOSTAT, so that the pulpwood freed for the
        biomass pools is only the pulpwood saved by recycling."""
        return self._paper.get_capacity_limit_pulp(self)

    @property
    def _paper(self) -> PaperProductionData:
        return PaperProductionData(self.settings, self.source_path)
