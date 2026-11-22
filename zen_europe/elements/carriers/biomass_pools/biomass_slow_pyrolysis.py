from .biomass_pool import BiomassPool


class BiomassSlowPyrolysis(BiomassPool):
    """Biomass for slow pyrolysis, filled from the solid_biomass and
    wet_biomass pools."""

    name: str = "biomass_slow_pyrolysis"
