from .biomass_route import BiomassRoute


class WetBiomassToBiogasFeedstock(BiomassRoute):
    """Dummy route of wet_biomass into biogas_feedstock."""

    name: str = "wet_biomass_to_biogas_feedstock"
    feedstock = "wet_biomass"
    pool = "biogas_feedstock"
