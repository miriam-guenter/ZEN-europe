from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator.elements import Carrier

if TYPE_CHECKING:
    from zen_creator.model import Model


class BlackLiquor(Carrier):
    """Black liquor, the residue of chemical pulping, in energy (higher heating value
    of its dry solids).

    pulp_production outputs it and the recovery_boiler burns it. It can be neither
    imported nor exported, and it is not part of the biomass potentials."""

    name: str = "black_liquor"
    sector: ClassVar[str] = "paper"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)
