from .biomass_feedstock import BiomassFeedstock


class AgriWaste(BiomassFeedstock):
    """Agricultural waste: residues from cultivation, harvesting and maintenance.
    Straw and stubbles, other solid agricultural residues (prunings, orchard
    residues) and olive pits. ENSPRESO also counts silage maize for biogas in
    this code (MINBIOAGRW1)."""

    name: str = "agri_waste"
    _biomass_types = ["MINBIOAGRW1"]
