from .biomass_route import BiomassRoute


class ImportedPelletsToSolidBiomass(BiomassRoute):
    """Dummy route of imported pellets into solid_biomass."""

    name: str = "imported_pellets_to_solid_biomass"
    feedstock = "imported_pellets"
    pool = "solid_biomass"
