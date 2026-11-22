from .biomass_route import BiomassRoute


class BiowasteToWetBiomass(BiomassRoute):
    """Dummy route of biowaste into wet_biomass."""

    name: str = "biowaste_to_wet_biomass"
    feedstock = "biowaste"
    pool = "wet_biomass"
