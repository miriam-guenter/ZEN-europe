from .biomass_route import BiomassRoute


class ResidualWasteToSolidBiomass(BiomassRoute):
    """Dummy route of residual_waste into solid_biomass."""

    name: str = "residual_waste_to_solid_biomass"
    feedstock = "residual_waste"
    pool = "solid_biomass"
