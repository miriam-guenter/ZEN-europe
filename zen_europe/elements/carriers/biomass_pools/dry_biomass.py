from .biomass_pool import BiomassPool


class DryBiomass(BiomassPool):
    """Dry, easily digestible biomass (starch crops, grasses, agricultural
    residues, oilseed meal), used as co-substrate in anaerobic digestion."""

    name: str = "dry_biomass"
