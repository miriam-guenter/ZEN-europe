from .biomass_route import BiomassRoute


class PerennialGrassesToDryBiomass(BiomassRoute):
    """Dummy route of perennial_grasses into dry_biomass."""

    name: str = "perennial_grasses_to_dry_biomass"
    feedstock = "perennial_grasses"
    pool = "dry_biomass"
