from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator.datasets.datasets.metadata import AssumptionInformation
from zen_creator.elements import TransportTechnology
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.dataset_collections.paper_production_data import (
    PaperProductionData,
)

if TYPE_CHECKING:
    from zen_creator.model import Model


class PulpTransport(TransportTechnology):
    """Trade of market pulp between the nodes, by ship, rail and truck.

    The freight uses existing infrastructure, so there is no investment and no loss:
    only a freight cost per tonne-km of the distance of the edge."""

    name: str = "pulp_transport"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """Pulp."""
        return Attribute(name="reference_carrier", default_value=["pulp"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """A freight service without investment; the lifetime has no effect."""
        return self.lifetime.set_data(
            default_value=50,
            source=AssumptionInformation(
                description="Freight service without investment; the lifetime has "
                "no economic effect."
            ),
        )

    def _set_opex_specific_variable(self) -> Attribute:
        """Freight cost per tonne-km times the distance of the edge."""
        return PaperProductionData(
            self.settings, self.source_path
        ).get_opex_specific_variable_pulp_transport(self)
