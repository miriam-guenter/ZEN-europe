"""Biomass scenarios of the potentials of the biomass feedstocks.

The default potential of every biomass feedstock is scenario S1 (business as
usual) of BiomassScenarioAvailability
(data/raw_data/02-carrier/biomass/biomass_potentials.csv). The scenarios below
are switched on together by `ScenarioSettings.sensitivity_biomass_sustainability`
and run by ZEN-garden next to the default.

The potentials are computed outside ZEN-europe (thesis folder
``Sustainable_Biomass/factor_method``): a technical potential T from ENSPRESO and
five factors per feedstock group, country and year::

    P_sus    = T x E x L x P       ecological extraction limit, land, policy
    P_energy = P_sus x (1 - C)     minus cascading / material use
    P        = M x P_energy        collection / mobilisation

- default (S1): business as usual. Today's collection and mobilisation held
  constant, sustainability limits from the literature, RED III crop cap, no new
  energy crops; imports at the 2020 level.
- ``bio_s2_security``: energy security. ENSPRESO Med with higher removal, harvest
  and mobilisation, food and feed crops without cap, more energy crops; imports
  grow with Concawe.
- ``bio_s3_materials``: materials & carbon sink. Materials first, forest harvest
  at the reference level, low residue extraction; no food and feed crops, no
  imports.
- ``bio_s4_ancillary``: S3 without stemwood and energy crops, a quarter of the
  manure left on fields (ancillary biomass after Wu et al. 2023).
- ``bio_none``: every biomass feedstock is zero, and the pulpwood that the paper
  sector does not use cannot go into the biomass pools either
  (see BiomassRoute.blocked_without_biomass).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BiomassScenario:
    """One scenario of the biomass feedstock potentials.

    Attributes:
        name: Scenario name in ZEN-garden, also used as the file suffix.
        potentials: Scenario in biomass_potentials.csv (column 'Scenario') the
            potentials are read from.
        factor: Factor on every potential (0 for no biomass).
    """

    name: str
    potentials: str
    factor: float = 1.0


# scenario S1 of biomass_potentials.csv is the default potential, see BiomassFeedstock
DEFAULT_POTENTIALS = "S1"

BIOMASS_SCENARIOS: tuple[BiomassScenario, ...] = (
    BiomassScenario(name="bio_s2_security", potentials="S2"),
    BiomassScenario(name="bio_s3_materials", potentials="S3"),
    BiomassScenario(name="bio_s4_ancillary", potentials="S4"),
    BiomassScenario(name="bio_none", potentials=DEFAULT_POTENTIALS, factor=0.0),
)
