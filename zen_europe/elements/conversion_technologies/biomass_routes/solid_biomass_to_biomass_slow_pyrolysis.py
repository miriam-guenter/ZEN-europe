from .biomass_route import BiomassRoute


class SolidBiomassToBiomassSlowPyrolysis(BiomassRoute):
    """Dummy route of the solid_biomass pool into biomass_slow_pyrolysis.
    Pretreatment (e.g. chipping of SRC) is already applied on the way into
    solid_biomass."""

    name: str = "solid_biomass_to_biomass_slow_pyrolysis"
    feedstock = "solid_biomass"
    pool = "biomass_slow_pyrolysis"
