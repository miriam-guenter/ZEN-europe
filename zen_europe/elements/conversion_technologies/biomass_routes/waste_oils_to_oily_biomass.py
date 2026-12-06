from .biomass_route import BiomassRoute


class WasteOilsToOilyBiomass(BiomassRoute):
    """Route of waste oils and fats (UCO, animal fats) into oily_biomass, 1:1.
    Their pretreatment (filtering, and for FAME the esterification of free
    fatty acids) is not modelled."""

    name: str = "waste_oils_to_oily_biomass"
    feedstock = "waste_oils"
    pool = "oily_biomass"
