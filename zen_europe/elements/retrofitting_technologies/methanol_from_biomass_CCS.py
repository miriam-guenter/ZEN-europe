from __future__ import annotations

from typing import TYPE_CHECKING, cast

from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.datasets.datasets.carrier.ipcc_emission_factors import (
    IPCCEmissionFactors,
)
from zen_europe.datasets.datasets.financial.dea import DEA
from zen_europe.datasets.datasets.technology.IOGP_carbon_storage_projects import (
    IOGPCarbonStorageProjects,
)
from zen_europe.datasets.dataset_collections.technology_diffusion import (
    TechnologyDiffusion,
)

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    RetrofittingTechnology,
    SourceInformation,
)

# Costs, lifetime and construction time are taken from the liquefaction of the
# (already separated) CO2 of biogas upgrading: the CO2 removed from the syngas
# in the acid gas removal of the methanol plant is nearly pure as well and only
# needs drying, compression and liquefaction.
_PROXY_TECHNOLOGY = "biogas_upgrading_CCS"

# Share of the biomass carbon that leaves the plant as a pure CO2 stream from
# the acid gas removal (Zisopoulos et al. 2022: ~45 %). This gives about
# 1.75 tCO2 per ton of methanol, in line with the -1.64 to -1.84 tCO2eq/t of
# Lombardelli et al. (2024) for bio-methanol with CO2 capture.
_CAPTURED_SHARE_OF_BIOMASS_CARBON = 0.45


class MethanolFromBiomassCCS(RetrofittingTechnology):
    """Class containing all data and assumptions for capturing the CO2 that
    the acid gas removal of methanol from biomass gasification separates from
    the syngas. The CO2 is nearly pure, so it only needs to be dried,
    compressed and liquefied."""

    name: str = "methanol_from_biomass_CCS"
    base_technology_name: str = "methanol_from_biomass"

    def __init__(self, model: Model, power_unit: str = "tCO2/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of methanol from biomass CCS to carbon.
        """
        return Attribute(
            name="reference_carrier", default_value=["carbon"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of methanol from biomass CCS to electricity (for
        drying, compression and liquefaction).
        """
        return Attribute(
            name="input_carrier", default_value=["electricity"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of methanol from biomass CCS to carbon.
        """
        return Attribute(name="output_carrier", default_value=["carbon"], element=self)

    def _set_retrofit_reference_carrier(self) -> Attribute:
        """
        Sets the retrofit reference carrier of methanol from biomass CCS to carbon.
        """
        return Attribute(
            name="retrofit_reference_carrier", default_value=["carbon"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of methanol from biomass CCS, from the biogas
        liquefaction proxy.

        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_lifetime(self, proxy_element_name=_PROXY_TECHNOLOGY)

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time of methanol from biomass CCS, from the biogas
        liquefaction proxy.

        """
        if self.settings.investment.use_construction_times:
            tech_db = TechnologyCostDatabase(
                settings=self.settings, source_path=self.source_path
            )
            return tech_db.get_construction_time(
                self, proxy_element_name=_PROXY_TECHNOLOGY
            )
        else:
            return self.construction_time

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of methanol from biomass CCS.

        This is the electricity demand for drying, compressing and liquefying
        the separated CO2, from DEA's liquefaction for biogas plants.
        """
        attr = self.conversion_factor
        dea_dataset = DEA(source_path=self.source_path)
        cf = dea_dataset.get_conversion_factor_biogas_upgrading_CCS()
        source = SourceInformation(
            description=(
                "The conversion factor of methanol from biomass CCS is the "
                "electricity demand for drying, compressing and liquefying CO2 from "
                "the DEA technology catalogue for carbon capture, transport and "
                "storage (Liquefaction for biogas plant retrofit), used as a proxy "
                "since the CO2 from the acid gas removal is nearly pure."
            ),
            metadata=dea_dataset.metadata,
        )
        attr.set_data(default_value=cf, source=source)
        return attr

    def _set_retrofit_flow_coupling_factor(self) -> Attribute:
        """
        Return the retrofit flow coupling factor of methanol from biomass CCS.

        This is the CO2 that can be captured per unit of methanol: the carbon
        intensity of biomass times the biomass input of the base technology per
        unit of methanol and the share of that carbon that leaves the acid gas
        removal as pure CO2.
        """
        ipcc_emission_factors = IPCCEmissionFactors(source_path=self.source_path)
        base_tech = cast(
            ConversionTechnology, self.model.elements[self.base_technology_name]
        )
        conversion_factors = cast(
            list[dict[str, dict[str, float]]], base_tech.conversion_factor.default_value
        )
        biomass_input = next(
            entry["solid_biomass"]["default_value"]
            for entry in conversion_factors
            if "solid_biomass" in entry
        )
        captured_co2 = (
            ipcc_emission_factors.data["solid_biomass"]
            * biomass_input
            * _CAPTURED_SHARE_OF_BIOMASS_CARBON
        )
        attr = self.retrofit_flow_coupling_factor
        return attr.set_data(
            default_value=captured_co2,
            unit="tCO2/MWh",
            source=AssumptionInformation(
                description=(
                    "The retrofit flow coupling factor of methanol from biomass CCS "
                    "is the IPCC carbon intensity of wood times the biomass input of "
                    "the base technology per unit of methanol and a share of 45 % of "
                    "the biomass carbon that the acid gas removal separates as pure "
                    "CO2 (Zisopoulos et al. (2022), Fuels 3(2), "
                    "doi:10.3390/fuels3020016). This gives about 1.75 tCO2 per ton of "
                    "methanol, in line with the negative emissions of -1.64 to -1.84 "
                    "tCO2eq/t of Lombardelli et al. (2024), Biomass and Bioenergy, "
                    "doi:10.1016/j.biombioe.2024.107315."
                ),
            ),
        )

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capital expenditure (capex) for methanol from biomass
        CCS, from the biogas liquefaction proxy.

        Returns:
            Attribute: An Attribute object containing the specific capex data.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_capex_specific_conversion(
            self, proxy_element_name=_PROXY_TECHNOLOGY
        )

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed operational expenditure (opex) for methanol from
        biomass CCS, from the biogas liquefaction proxy.

        Returns:
            Attribute: An Attribute object containing the specific fixed opex data.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_opex_specific_fixed(
            self, proxy_element_name=_PROXY_TECHNOLOGY
        )

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable operational expenditure (opex) for methanol
        from biomass CCS.

        DEA reports no variable O&M for the liquefaction; its electricity demand
        is covered by the electricity input.

        Returns:
            Attribute: An Attribute object containing the specific variable opex data.
        """
        return self.opex_specific_variable

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate of methanol from biomass CCS.
        """
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        diffusion_rates = TechnologyDiffusion(
            settings=self.settings, source_path=self.source_path
        )
        return diffusion_rates.get_max_diffusion_rate(self, proxy_technology="thermal")

    def _set_capacity_addition_unbounded(self) -> Attribute:
        """
        Sets the unbounded capacity addition of methanol from biomass CCS.

        Capacity additions up to the size of a single reference project are
        exempt from the diffusion limit, so that a first plant can be built
        from a zero installed base.
        """
        attr = self.capacity_addition_unbounded
        if not self.settings.investment.use_unbounded_capacity_addition_carbon:
            return attr
        iogp_projects = IOGPCarbonStorageProjects(
            settings=self.settings, source_path=self.source_path
        )
        data = iogp_projects.get_capacity_existing_data()
        median_add = data.median()
        return attr.set_data(
            default_value=median_add,
            unit="tCO2/h",
            source=SourceInformation(
                description=(
                    "The unbounded capacity addition of methanol from biomass CCS is "
                    "based on the median existing and future capacity from the IOGP "
                    "report, as for the other CCS retrofits."
                ),
                metadata=iogp_projects.metadata,
            ),
        )
