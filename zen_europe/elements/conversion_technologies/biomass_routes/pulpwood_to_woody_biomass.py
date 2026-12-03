from .biomass_route import BiomassRoute


class PulpwoodToWoodyBiomass(BiomassRoute):
    """Dummy route of the pulpwood that pulp_production does not use into
    woody_biomass.

    Pulpwood is today's wood for pulp, which is not part of the ENSPRESO potentials
    for energy, so the pulpwood that recycling (or pulp imports) saves adds to them.
    It is part of the paper sector, as pulpwood is."""

    name: str = "pulpwood_to_woody_biomass"
    feedstock = "pulpwood"
    pool = "woody_biomass"
