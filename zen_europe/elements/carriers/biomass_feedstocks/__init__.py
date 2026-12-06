"""Primary biomass feedstocks, one carrier per file."""

from .agri_waste import AgriWaste
from .biomass_feedstock import BiomassFeedstock
from .biowaste import Biowaste
from .forestry_residues import ForestryResidues
from .imported_pellets import ImportedPellets
from .manure import Manure
from .oil_crops import OilCrops
from .perennial_grasses import PerennialGrasses
from .residual_waste import ResidualWaste
from .sludge import Sludge
from .src_crops import SRCCrops
from .starch_crops import StarchCrops
from .stemwood import Stemwood
from .sugar_crops import SugarCrops
from .waste_oils import WasteOils

BIOMASS_FEEDSTOCKS = [
    # Agriculture
    StarchCrops,
    SugarCrops,
    OilCrops,
    PerennialGrasses,
    SRCCrops,
    Manure,
    AgriWaste,
    # Forestry
    Stemwood,
    ForestryResidues,
    # Waste
    Biowaste,
    ResidualWaste,
    Sludge,
    WasteOils,
    # Imports
    ImportedPellets,
]

__all__ = ["BiomassFeedstock", "BIOMASS_FEEDSTOCKS"]
