from .biomass_route import BiomassRoute


class GlycerineToWetBiomass(BiomassRoute):
    """Dummy route of glycerine into wet_biomass."""

    name: str = "glycerine_to_wet_biomass"
    feedstock = "glycerine"
    pool = "wet_biomass"
