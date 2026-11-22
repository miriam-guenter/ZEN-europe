from .biomass_route import BiomassRoute


class AgriWasteToDryBiomass(BiomassRoute):
    """Dummy route of agri_waste into dry_biomass."""

    name: str = "agri_waste_to_dry_biomass"
    feedstock = "agri_waste"
    pool = "dry_biomass"
