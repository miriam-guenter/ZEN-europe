from typing import ClassVar

from pydantic import Field
from zen_creator.utils.settings import SettingsCategory


class OperationSettings(SettingsCategory):
    """Operation settings: the maximum load of nuclear plants, the recoverable
    waste heat of the industrial processes and the maximum share of recycled
    paper."""

    name: ClassVar[str] = "operation"

    use_seasonal_nuclear_max_load: bool = True
    use_nodal_nuclear_max_load: bool = True
    use_industrial_waste_heat: bool = True
    # maximum share of the pulp made from recovered paper, where today's share is
    # lower; it sets the capacity limit of pulp_production_recycled. Today's share
    # of the model countries is about 0.58 (FAOSTAT 2023)
    max_recycled_paper_share: float = Field(default=0.7, ge=0.0, le=1.0)

    @property
    def waste_heat_carriers(self) -> list[str]:
        """The recoverable waste heat carrier of an industrial process, if industrial
        waste heat is used."""
        return ["recoverable_waste_heat"] if self.use_industrial_waste_heat else []
