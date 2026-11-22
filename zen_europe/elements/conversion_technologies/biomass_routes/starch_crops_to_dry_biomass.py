from .biomass_route import BiomassRoute


class StarchCropsToDryBiomass(BiomassRoute):
    """Dummy route of starch_crops into dry_biomass."""

    name: str = "starch_crops_to_dry_biomass"
    feedstock = "starch_crops"
    pool = "dry_biomass"
