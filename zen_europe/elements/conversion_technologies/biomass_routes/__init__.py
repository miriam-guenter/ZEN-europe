"""Dummy technologies routing biomass feedstocks into pools (see SC_charts.drawio)."""

from .agri_waste_to_cellulosic_biomass import AgriWasteToCellulosicBiomass
from .agri_waste_to_dry_biomass import AgriWasteToDryBiomass
from .agri_waste_to_solid_biomass import AgriWasteToSolidBiomass
from .biomass_route import BiomassRoute
from .biowaste_to_wet_biomass import BiowasteToWetBiomass
from .codigestion_mix import CoDigestionMix
from .digestate_to_solid_biomass import DigestateToSolidBiomass
from .ethanol_residues_to_wet_biomass import EthanolResiduesToWetBiomass
from .forestry_residues_to_solid_biomass import ForestryResiduesToSolidBiomass
from .forestry_residues_to_woody_biomass import ForestryResiduesToWoodyBiomass
from .glycerine_to_wet_biomass import GlycerineToWetBiomass
from .imported_pellets_to_solid_biomass import ImportedPelletsToSolidBiomass
from .imported_pellets_to_woody_biomass import ImportedPelletsToWoodyBiomass
from .manure_to_wet_biomass import ManureToWetBiomass
from .oil_crops_to_oily_biomass import OilCropsToOilyBiomass
from .oilseed_meal_to_dry_biomass import OilseedMealToDryBiomass
from .perennial_grasses_to_cellulosic_biomass import PerennialGrassesToCellulosicBiomass
from .perennial_grasses_to_dry_biomass import PerennialGrassesToDryBiomass
from .perennial_grasses_to_solid_biomass import PerennialGrassesToSolidBiomass
from .pulpwood_to_solid_biomass import PulpwoodToSolidBiomass
from .pulpwood_to_woody_biomass import PulpwoodToWoodyBiomass
from .residual_waste_to_solid_biomass import ResidualWasteToSolidBiomass
from .sludge_to_wet_biomass import SludgeToWetBiomass
from .solid_biomass_to_biomass_slow_pyrolysis import SolidBiomassToBiomassSlowPyrolysis
from .src_crops_to_solid_biomass import SrcCropsToSolidBiomass
from .src_crops_to_woody_biomass import SrcCropsToWoodyBiomass
from .starch_crops_to_dry_biomass import StarchCropsToDryBiomass
from .stemwood_to_solid_biomass import StemwoodToSolidBiomass
from .stemwood_to_woody_biomass import StemwoodToWoodyBiomass
from .waste_oils_to_oily_biomass import WasteOilsToOilyBiomass
from .wet_biomass_to_biogas_feedstock import WetBiomassToBiogasFeedstock
from .wet_biomass_to_biomass_slow_pyrolysis import WetBiomassToBiomassSlowPyrolysis

BIOMASS_ROUTE_TECHNOLOGIES = [
    # -> solid_biomass
    StemwoodToSolidBiomass,
    ForestryResiduesToSolidBiomass,
    SrcCropsToSolidBiomass,
    PerennialGrassesToSolidBiomass,
    AgriWasteToSolidBiomass,
    ResidualWasteToSolidBiomass,
    DigestateToSolidBiomass,
    ImportedPelletsToSolidBiomass,
    # -> woody_biomass
    StemwoodToWoodyBiomass,
    ForestryResiduesToWoodyBiomass,
    SrcCropsToWoodyBiomass,
    ImportedPelletsToWoodyBiomass,
    # -> dry_biomass
    StarchCropsToDryBiomass,
    PerennialGrassesToDryBiomass,
    AgriWasteToDryBiomass,
    OilseedMealToDryBiomass,
    # -> wet_biomass
    ManureToWetBiomass,
    BiowasteToWetBiomass,
    SludgeToWetBiomass,
    EthanolResiduesToWetBiomass,
    GlycerineToWetBiomass,
    # -> cellulosic_biomass
    AgriWasteToCellulosicBiomass,
    PerennialGrassesToCellulosicBiomass,
    # -> oily_biomass
    OilCropsToOilyBiomass,
    WasteOilsToOilyBiomass,
    # -> biomass_slow_pyrolysis (pool to pool)
    SolidBiomassToBiomassSlowPyrolysis,
    WetBiomassToBiomassSlowPyrolysis,
    # -> biogas_feedstock
    WetBiomassToBiogasFeedstock,
]

# the pulpwood routes belong to the paper sector, which has the pulpwood
__all__ = [
    "BiomassRoute",
    "CoDigestionMix",
    "PulpwoodToSolidBiomass",
    "PulpwoodToWoodyBiomass",
    "BIOMASS_ROUTE_TECHNOLOGIES",
]
