"""Biomass scenarios of the potentials of the biomass feedstocks.

The scenarios are switched on together by
`ScenarioSettings.sensitivity_biomass_sustainability` and run by ZEN-garden next
to the default scenario (ENSPRESO ENS_Med; Mopo for biowaste; Concawe and EFPRA
for waste oils and imported pellets, with imports held at the 2020 level).

The potentials of S1-S4 are computed in zen_europe/utils/biomass_potentials.py
from the ENSPRESO technical potential and the factors in
data/raw_data/02-carrier/biomass/biomass_scenarios.xlsx (sheet 'Factors', every
value with its source):

    potential = technical potential x f_sus x f_use (+ imports)

- ``bio_s1_current``: current trajectory. RED III rules as in force, today's
  material uses, food & feed crops kept; imports held at the 2020 level.
- ``bio_s2_security``: energy security. High mobilisation, little competition
  from materials, food & feed crops phased out 2030-2050; Concawe imports.
- ``bio_s3_materials``: materials first. Cascading use of straw and wood, food &
  feed crops phased out by 2030; only UCO imported.
- ``bio_s4_nature``: nature first. Lower harvests for the carbon sink, half the
  energy-crop land, no food & feed crops after 2030; no imports.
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
        potentials: Scenario in biomass_scenarios.xlsx (a column set on sheet
            'Factors') the potentials are read from.
        factor: Factor on every potential (0 for no biomass).
    """

    name: str
    potentials: str
    factor: float = 1.0


BIOMASS_SCENARIOS: tuple[BiomassScenario, ...] = (
    BiomassScenario(name="bio_s1_current", potentials="S1"),
    BiomassScenario(name="bio_s2_security", potentials="S2"),
    BiomassScenario(name="bio_s3_materials", potentials="S3"),
    BiomassScenario(name="bio_s4_nature", potentials="S4"),
    BiomassScenario(name="bio_none", potentials="S1", factor=0.0),
)
