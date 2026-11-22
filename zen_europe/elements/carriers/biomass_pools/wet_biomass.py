from .biomass_pool import BiomassPool


class WetBiomass(BiomassPool):
    """Wet biomass (high moisture content: manure, sugar crops, biowaste,
    sludge, ethanol residues, glycerine) for anaerobic digestion and slow
    pyrolysis."""

    name: str = "wet_biomass"
