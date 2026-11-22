from .biomass_route import BiomassRoute


class WetBiomassToBiomassSlowPyrolysis(BiomassRoute):
    """Dummy route of the wet_biomass pool into biomass_slow_pyrolysis."""

    name: str = "wet_biomass_to_biomass_slow_pyrolysis"
    feedstock = "wet_biomass"
    pool = "biomass_slow_pyrolysis"
