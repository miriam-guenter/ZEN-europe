from zen_europe.datasets.datasets.carrier.mopo_biomass import MopoBiomassAvailability

from .biomass_feedstock import BiomassFeedstock


class Biowaste(BiomassFeedstock):
    """Separately collected biowaste (food and garden waste), suitable for
    anaerobic digestion.

    The potential (code 5112) is based on Mopo, as ENSPRESO MINBIOMUN1 excludes
    waste that is already recycled (composting, digestion); the Mopo levels are
    used for `sensitivity_biomass`. The price is the ENSPRESO price of municipal
    waste."""

    name: str = "biowaste"
    _ens_levels_dataset = MopoBiomassAvailability
    _biomass_types = ["5112"]  # Mopo: biowaste, separately collected
    _price_types = ["MINBIOMUN1"]
