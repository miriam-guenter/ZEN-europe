"""Sustainability scenarios for the primary biomass potentials.

Each scenario restricts the ENSPRESO potentials of the biomass feedstocks. 
The scenarios are switched on together by `ScenarioSettings.sensitivity_biomass_sustainability`
and run by ZEN-garden next to the default scenario (ENS_Med, unrestricted).

Single constraints:

- ``bio_no_food_crops``: no sugar, starch or oil crops
- ``bio_ens_low``: every feedstock at its ENS_Low potential
- ``bio_stemwood_half``: half of the ENS_Med stemwood potential

Uniform shares, to see the model's response to general scarcity:

- ``bio_share_75`` and ``bio_share_50``: 75 % and 50 % of every ENS_Med
  potential.

All constraints:

- ``bio_all``: ENS_Low potentials, without food crops and with half of the
  stemwood. The uniform shares are not part of it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# food and feed crops, excluded from RED II Annex IX
FOOD_CROPS: tuple[str, ...] = ("sugar_crops", "starch_crops", "oil_crops")

# share of the ENSPRESO stemwood potential kept in the stemwood scenarios
STEMWOOD_FACTOR = 0.5


@dataclass(frozen=True)
class BiomassSustainabilityScenario:
    """One restriction of the biomass feedstock potentials.

    Attributes:
        name: Scenario name in ZEN-garden, also used as the file suffix.
        ens_scenario: ENSPRESO scenario the potentials are read from.
        factors: Factor on the potential of single feedstocks, by carrier name.
        default_factor: Factor on the potential of every other feedstock.
            ``None`` leaves the other feedstocks out of the scenario, so they
            keep their default potential.
    """

    name: str
    ens_scenario: str
    factors: dict[str, float] = field(default_factory=dict)
    default_factor: float | None = None

    def factor(self, feedstock: str) -> float | None:
        """Return the factor on a feedstock's potential.

        Args:
            feedstock: Carrier name of the feedstock, e.g. 'stemwood'.

        Returns:
            The factor on the potential of `ens_scenario`, or ``None`` if the
            scenario does not change this feedstock.
        """
        return self.factors.get(feedstock, self.default_factor)


BIOMASS_SUSTAINABILITY_SCENARIOS: tuple[BiomassSustainabilityScenario, ...] = (
    BiomassSustainabilityScenario(
        name="bio_no_food_crops",
        ens_scenario="ENS_Med",
        factors={crop: 0.0 for crop in FOOD_CROPS},
    ),
    BiomassSustainabilityScenario(
        name="bio_ens_low",
        ens_scenario="ENS_Low",
        default_factor=1.0,
    ),
    BiomassSustainabilityScenario(
        name="bio_stemwood_half",
        ens_scenario="ENS_Med",
        factors={"stemwood": STEMWOOD_FACTOR},
    ),
    BiomassSustainabilityScenario(
        name="bio_share_75",
        ens_scenario="ENS_Med",
        default_factor=0.75,
    ),
    BiomassSustainabilityScenario(
        name="bio_share_50",
        ens_scenario="ENS_Med",
        default_factor=0.5,
    ),
    BiomassSustainabilityScenario(
        name="bio_all",
        ens_scenario="ENS_Low",
        factors={**{crop: 0.0 for crop in FOOD_CROPS}, "stemwood": STEMWOOD_FACTOR},
        default_factor=1.0,
    ),
)


def biomass_sustainability_scenarios(
    feedstock: str,
) -> list[tuple[BiomassSustainabilityScenario, float]]:
    """Return the sustainability scenarios that change a feedstock.

    Args:
        feedstock: Carrier name of the feedstock, e.g. 'stemwood'.

    Returns:
        list: Pairs of scenario and the factor on the feedstock's potential in
            that scenario, for every scenario that changes the feedstock.
    """
    pairs = []
    for scenario in BIOMASS_SUSTAINABILITY_SCENARIOS:
        factor = scenario.factor(feedstock)
        if factor is not None:
            pairs.append((scenario, factor))
    return pairs
