from .biomass_feedstock import BiomassFeedstock


class ResidualWaste(BiomassFeedstock):
    """Biogenic fraction of municipal and industrial waste that is not
    separately collected for recycling (mixed residual waste, post-consumer
    wood, verge grass), used as solid fuel.

    This is the ENSPRESO MINBIOMUN1 potential, which only counts waste going to
    incineration or landfill (Ruiz et al. 2015, sec. 4.3)."""

    name: str = "residual_waste"
    _biomass_types = ["MINBIOMUN1"]
