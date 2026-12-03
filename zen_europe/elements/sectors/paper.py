from zen_creator import Sector

from zen_europe.elements.carriers.black_liquor import BlackLiquor
from zen_europe.elements.carriers.paper import Paper
from zen_europe.elements.carriers.pulp import Pulp
from zen_europe.elements.carriers.pulpwood import Pulpwood
from zen_europe.elements.conversion_technologies.biomass_routes import (
    PulpwoodToSolidBiomass,
    PulpwoodToWoodyBiomass,
)
from zen_europe.elements.conversion_technologies.lignin_extraction import (
    LigninExtraction,
)
from zen_europe.elements.conversion_technologies.paper_production import (
    PaperProduction,
)
from zen_europe.elements.conversion_technologies.pulp_production import (
    PulpProduction,
)
from zen_europe.elements.conversion_technologies.pulp_production_recycled import (
    PulpProductionRecycled,
)
from zen_europe.elements.conversion_technologies.recovery_boiler import (
    RecoveryBoiler,
)
from zen_europe.elements.retrofitting_technologies.recovery_boiler_CCS import (
    RecoveryBoilerCCS,
)
from zen_europe.elements.transport_technologies.pulp_transport import PulpTransport


class PaperSector(Sector):
    """Pulp from pulpwood or from recovered paper, and paper from pulp. The black
    liquor of chemical pulping is burned in the recovery boilers for heat and
    electricity, whose CO2 can be captured, or partly extracted as lignin.

    Pulpwood is today's wood for pulp, on top of the ENSPRESO biomass potentials:
    only pulp_production uses it, and what it does not use goes to the woody and
    solid biomass pools.
    Pulp is traded between the nodes (pulp_transport); today's net trade with the
    rest of the world is fixed. The process heat below 200 °C comes from the
    shared `industrial_heat` sector.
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
            BlackLiquor,
            PulpProduction,
            PulpProductionRecycled,
            PaperProduction,
            RecoveryBoiler,
            RecoveryBoilerCCS,
            LigninExtraction,
            PulpwoodToWoodyBiomass,
            PulpwoodToSolidBiomass,
            PulpTransport,
        ]
