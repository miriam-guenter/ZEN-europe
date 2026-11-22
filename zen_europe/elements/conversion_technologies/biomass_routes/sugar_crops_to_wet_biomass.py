from .biomass_route import BiomassRoute


class SugarCropsToWetBiomass(BiomassRoute):
    """Dummy route of sugar_crops into wet_biomass."""

    name: str = "sugar_crops_to_wet_biomass"
    feedstock = "sugar_crops"
    pool = "wet_biomass"
