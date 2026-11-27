from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator.elements import Carrier
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class Pulpwood(Carrier):
    """Wood for pulping (roundwood and chips), in energy (LHV of dry wood).

    Only pulp_production uses it, and it is kept separate from the ENSPRESO
    biomass potentials. The pulpwood that recycling saves stays unused."""

    name: str = "pulpwood"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    def _set_availability_import(self) -> Attribute:
        """Today's pulpwood use."""
        return PaperProductionData(
            self.settings, self.source_path
        ).get_availability_import_pulpwood(self)
