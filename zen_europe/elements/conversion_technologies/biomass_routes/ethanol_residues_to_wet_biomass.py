from .biomass_route import BiomassRoute


class EthanolResiduesToWetBiomass(BiomassRoute):
    """Dummy route of ethanol_residues into wet_biomass."""

    name: str = "ethanol_residues_to_wet_biomass"
    feedstock = "ethanol_residues"
    pool = "wet_biomass"
