from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator import RetrofittingTechnology
from zen_creator.datasets.datasets.metadata import (
    AssumptionInformation,
    SourceInformation,
)
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)
from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.datasets.datasets.technology.IOGP_carbon_storage_projects import (
    IOGPCarbonStorageProjects,
)
from zen_europe.datasets.datasets.technology.technology_diffusion_mannhardt import (
    TechnologyDiffusionMannhardt,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class RecoveryBoilerCCS(RetrofittingTechnology):
    """Post-combustion capture of the (biogenic) CO2 of the recovery boilers, which
    burn black liquor."""

    name: str = "recovery_boiler_CCS"
    base_technology_name: str = "recovery_boiler"
    sector: ClassVar[str] = "paper"
    # costs, lifetime, construction time and diffusion of the DEA post-combustion
    # capture unit, as for glass and ceramic
    cost_proxy: ClassVar[str] = "cement_post_comb"
    diffusion_proxy: ClassVar[str] = "cement_post_comb"

    def __init__(self, model: Model, power_unit: str = "tCO2/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """Captured carbon."""
        return Attribute("reference_carrier", default_value=["carbon"], element=self)

    def _set_input_carrier(self) -> Attribute:
        """Heat (100-150 °C) and electricity of the capture unit."""
        return Attribute(
            "input_carrier",
            default_value=["heat_industry_100_150", "electricity"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """Captured carbon and recoverable waste heat."""
        return Attribute(
            "output_carrier",
            default_value=["carbon", "recoverable_waste_heat"],
            element=self,
        )

    def _set_retrofit_reference_carrier(self) -> Attribute:
        """Captured carbon."""
        return Attribute(
            "retrofit_reference_carrier", default_value=["carbon"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_conversion_factor(self) -> Attribute:
        """Capture unit of a biomass CHP plant from DEA."""
        return self._paper.get_conversion_factor_recovery_boiler_CCS(self)

    def _set_retrofit_flow_coupling_factor(self) -> Attribute:
        """CO2 of the black liquor (IPCC) times the DEA capture rate, per heat."""
        return self._paper.get_retrofit_flow_coupling_factor_recovery_boiler_CCS(self)

    def _set_lifetime(self) -> Attribute:
        """Lifetime from DEA."""
        return self._cost_db.get_lifetime(self, proxy_element_name=self.cost_proxy)

    def _set_construction_time(self) -> Attribute:
        """Construction time from DEA."""
        if not self.settings.investment.use_construction_times:
            return self.construction_time
        return self._cost_db.get_construction_time(
            self, proxy_element_name=self.cost_proxy
        )

    def _set_capex_specific_conversion(self) -> Attribute:
        """Investment cost from DEA."""
        return self._cost_db.get_capex_specific_conversion(
            self, proxy_element_name=self.cost_proxy
        )

    def _set_opex_specific_fixed(self) -> Attribute:
        """Fixed O&M cost from DEA."""
        return self._cost_db.get_opex_specific_fixed(
            self, proxy_element_name=self.cost_proxy
        )

    def _set_opex_specific_variable(self) -> Attribute:
        """Variable O&M cost from DEA."""
        return self._cost_db.get_opex_specific_variable(
            self, proxy_element_name=self.cost_proxy
        )

    def _set_carbon_intensity_technology(self) -> Attribute:
        """No own emissions."""
        return self.carbon_intensity_technology.set_data(
            default_value=0.0,
            unit="ton/tCO2",
            source=AssumptionInformation(description="No own emissions."),
        )

    def _set_capacity_addition_unbounded(self) -> Attribute:
        """Capacity additions up to the median reference project (IOGP) are exempt
        from the diffusion limit, as for the other capture retrofits."""
        attr = self.capacity_addition_unbounded
        if not self.settings.investment.use_unbounded_capacity_addition_carbon:
            return attr
        iogp_projects = IOGPCarbonStorageProjects(
            settings=self.settings, source_path=self.source_path
        )
        return attr.set_data(
            default_value=iogp_projects.get_capacity_existing_data().median(),
            unit="tCO2/h",
            source=SourceInformation(
                description=(
                    "The median existing and future capacity of the IOGP carbon "
                    "storage projects, as for the other capture retrofits."
                ),
                metadata=iogp_projects.metadata,
            ),
        )

    def _set_max_diffusion_rate(self) -> Attribute:
        """Max diffusion rate of cement_post_comb."""
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        return TechnologyDiffusionMannhardt(
            source_path=self.source_path
        ).get_max_diffusion_rate(self, proxy_element_name=self.diffusion_proxy)

    @property
    def _paper(self) -> PaperProductionData:
        return PaperProductionData(self.settings, self.source_path)

    @property
    def _cost_db(self) -> TechnologyCostDatabase:
        return TechnologyCostDatabase(self.settings, self.source_path)
