from __future__ import annotations

from typing import TYPE_CHECKING

from zen_europe.datasets.dataset_collections.bioenergy_existing_capacity import (
    BioenergyExistingCapacity,
)
from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.datasets.datasets.financial.dea import DEA

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    SourceInformation,
)


class AnaerobicDigestion(ConversionTechnology):
    """Class containing all data and assumptions for anaerobic digestion
    (biogas production)."""

    name: str = "anaerobic_digestion"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of anaerobic digestion to biogas.
        """
        return Attribute(
            name="reference_carrier", default_value=["biogas"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of anaerobic digestion to biogas feedstock (wet and 
        dry biomass from co-digestion), electricity and industrial heat below 100 °C
        (process heat for the digester).
        """

        return Attribute(
            name="input_carrier",
            default_value=["biogas_feedstock", "electricity", "heat_industry_0_100"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of anaerobic digestion to biogas & digestate.
        """
        return Attribute(
            name="output_carrier", default_value=["biogas", "digestate"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of anaerobic digestion.

        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_lifetime(self)

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of anaerobic digestion.

        """
        attr = self.conversion_factor
        dea_dataset = DEA(source_path=self.source_path)
        cf = dea_dataset.get_conversion_factor_anaerobic_digestion()
        source = SourceInformation(
            description=(
                "The conversion factor of anaerobic digestion is obtained from the DEA "
                "dataset for renewable fuels"
            ),
            metadata=dea_dataset.metadata,
        )
        attr.set_data(default_value=cf, source=source)
        return attr

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time of anaerobic digestion.

        """
        if self.settings.investment.use_construction_times:
            tech_db = TechnologyCostDatabase(
                settings=self.settings, source_path=self.source_path
            )
            return tech_db.get_construction_time(self)
        else:
            return self.construction_time

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capital expenditure (capex) for anaerobic digestion.

        Returns:
            Attribute: An Attribute object containing the specific capex data.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_capex_specific_conversion(self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed operational expenditure (opex) for anaerobic
        digestion.

        Only DEA's O&M excluding electricity and heat is used, since the plant's
        electricity and heat demand is covered by its input carriers (electricity
        and natural gas).

        Returns:
            Attribute: An Attribute object containing the specific fixed opex data.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_opex_specific_fixed(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable operational expenditure (opex) for
        anaerobic digestion.

        The technology cost database does not contain any variable opex data for
        anaerobic digestion, so this method returns the default value of the attribute.

        Returns:
            Attribute: An Attribute object containing the specific variable opex data.
        """
        attr = self.opex_specific_variable
        return attr

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of anaerobic digestion.

        The existing capacity is derived from the biogas production from anaerobic
        digestion (Eurostat, and the BFE statistics for Switzerland), so that the
        existing biogas upgrading and biogas CHP plants have digesters to feed them.

        Returns:
            Attribute: An Attribute object containing the existing capacity data.
        """
        if self.settings.investment.use_existing_capacities:
            bioenergy_capacity = BioenergyExistingCapacity(
                settings=self.settings, source_path=self.source_path
            )
            return bioenergy_capacity.get_capacity_existing_anaerobic_digestion(self)
        attr = self.capacity_existing
        attr.set_data(
            default_value=0,
            df=None,
            source=AssumptionInformation(
                description=("We do not consider existing capacities."),
            ),
        )
        return attr
