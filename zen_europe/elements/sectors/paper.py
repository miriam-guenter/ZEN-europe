from zen_creator import Sector

from zen_europe.elements.carriers.paper import Paper
from zen_europe.elements.carriers.pulp import Pulp
from zen_europe.elements.carriers.pulpwood import Pulpwood
from zen_europe.elements.conversion_technologies.paper_production import (
    PaperProduction,
)
from zen_europe.elements.conversion_technologies.pulp_production import (
    PulpProduction,
)
from zen_europe.elements.conversion_technologies.pulp_production_recycled import (
    PulpProductionRecycled,
)


class PaperSector(Sector):
    """Pulp from pulpwood or from recovered paper, and paper from pulp.

    Pulpwood is only used for pulp and is separate from the biomass potentials.
    The process heat below 200 °C comes from the shared `industrial_heat` sector.
    """

    name = "paper"
    required_sectors = [
        "electricity",
        "gas",
        "district_heating",
        "industrial_heat",
    ]

    def __init__(self) -> None:
        super().__init__()
        self.elements = [
            Paper,
            Pulp,
            Pulpwood,
            PulpProduction,
            PulpProductionRecycled,
            PaperProduction,
        ]
