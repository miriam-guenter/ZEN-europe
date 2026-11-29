from typing import ClassVar

from pydantic import Field
from zen_creator.utils.settings import SettingsCategory


class OperationSettings(SettingsCategory):
    """Operation settings: the maximum load of nuclear plants, the recoverable
    waste heat of the industrial processes and the limits of paper recycling."""

    name: ClassVar[str] = "operation"

    use_seasonal_nuclear_max_load: bool = True
    use_nodal_nuclear_max_load: bool = True
    use_industrial_waste_heat: bool = True
    # the two limits of pulp_production_recycled, see its capacity limit; where
    # today's recycling is higher, today's is the limit.
    # Fibre quality: the maximum share of the pulp made from recovered paper. Today's
    # share of the model countries is about 0.57 (FAOSTAT 2023); the technical limit
    # is about 0.67-0.73 (van Ewijk et al. 2017, doi:10.1111/jiec.12613)
    max_recycled_paper_share: float = Field(default=0.7, ge=0.0, le=1.0)
    # Recovered paper: the maximum collection rate of the paper consumed at a node;
    # about 20 % of paper (tissue, archives, laminates) cannot be collected, so the
    # theoretical maximum is about 0.81 (Blanco et al. 2013, doi:10.5424/fs/
    # 2013223-03677). Today's rate of the model countries is about 0.78
    max_paper_collection_rate: float = Field(default=0.81, ge=0.0, le=1.0)

    @property
    def waste_heat_carriers(self) -> list[str]:
        """The recoverable waste heat carrier of an industrial process, if industrial
        waste heat is used."""
        return ["recoverable_waste_heat"] if self.use_industrial_waste_heat else []
