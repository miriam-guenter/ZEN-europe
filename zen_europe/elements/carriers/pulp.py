from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator.elements import Carrier
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class Pulp(Carrier):
    """Pulp for paper, made from pulpwood (pulp_production) or from recovered paper
    (pulp_production_recycled) and used by paper_production.

    Pulp is traded between the nodes by pulp_transport. Today's net pulp trade of
    a node with the rest of the world is fixed: net exports are a demand, net
    imports an upper bound of the import."""

    name: str = "pulp"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    def _set_demand(self) -> Attribute:
        """Today's net pulp exports."""
        return self._paper.get_demand_pulp(self)

    def _set_availability_import(self) -> Attribute:
        """Today's net pulp imports."""
        return self._paper.get_availability_import_pulp(self)

    @property
    def _paper(self) -> PaperProductionData:
        return PaperProductionData(self.settings, self.source_path)
