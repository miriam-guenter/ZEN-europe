from .biomass_route import BiomassRoute


class SludgeToWetBiomass(BiomassRoute):
    """Dummy route of sludge into wet_biomass."""

    name: str = "sludge_to_wet_biomass"
    feedstock = "sludge"
    pool = "wet_biomass"
