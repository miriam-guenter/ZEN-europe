from .biomass_route import BiomassRoute


class ManureToWetBiomass(BiomassRoute):
    """Dummy route of manure into wet_biomass."""

    name: str = "manure_to_wet_biomass"
    feedstock = "manure"
    pool = "wet_biomass"
