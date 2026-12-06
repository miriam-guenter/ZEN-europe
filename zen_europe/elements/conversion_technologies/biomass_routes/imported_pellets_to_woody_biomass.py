from .biomass_route import BiomassRoute


class ImportedPelletsToWoodyBiomass(BiomassRoute):
    """Dummy route of imported pellets into woody_biomass."""

    name: str = "imported_pellets_to_woody_biomass"
    feedstock = "imported_pellets"
    pool = "woody_biomass"
