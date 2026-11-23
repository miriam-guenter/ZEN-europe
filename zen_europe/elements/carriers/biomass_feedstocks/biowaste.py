from zen_europe.datasets.datasets.carrier.mopo_biomass import MopoBiomassAvailability

from .biomass_feedstock import BiomassFeedstock


class Biowaste(BiomassFeedstock):
    """Separately collected biowaste (food and garden waste), suitable for
    anaerobic digestion.

    The potential is taken from Mopo, as ENSPRESO MINBIOMUN1 excludes waste
    that is already recycled (composting, digestion). The price is the ENSPRESO
    price of municipal waste."""

    name: str = "biowaste"
    _availability_dataset = MopoBiomassAvailability
    _biomass_types = ["5112"]  # Mopo: biowaste, separately collected
    _price_types = ["MINBIOMUN1"]
