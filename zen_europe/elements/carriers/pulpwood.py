from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator.elements import Carrier
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)
from zen_europe.datasets.datasets.carrier.enspreso_biomass import (
    EnspresoBiomassPrice,
)
from zen_europe.elements.carriers.biomass_feedstocks.stemwood import Stemwood

if TYPE_CHECKING:
    from zen_creator.model import Model


class Pulpwood(Carrier):
    """Wood for pulping (roundwood and chips), in energy (LHV of dry wood).

    Its availability is today's use, on top of the ENSPRESO biomass potentials. Of
    the biomass consumers only pulp_production uses it directly; what it does not
    use, e.g. because of recycling, goes to woody_biomass or solid_biomass
    (pulpwood_to_woody_biomass, pulpwood_to_solid_biomass). Its price is that of
    ENSPRESO stemwood."""

    name: str = "pulpwood"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    def _set_availability_import(self) -> Attribute:
        """Today's pulpwood use."""
        return PaperProductionData(
            self.settings, self.source_path
        ).get_availability_import_pulpwood(self)

    def _set_price_import(self) -> Attribute:
        """The ENSPRESO price of stemwood, which is roundwood as pulpwood is."""
        return EnspresoBiomassPrice(self.source_path).get_price_import(
            element=self,
            biomass_types=Stemwood._biomass_types,
            regional_prices=self.settings.cost.use_nodal_biomass_prices,
        )
