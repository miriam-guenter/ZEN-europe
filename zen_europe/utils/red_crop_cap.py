"""RED cap on biofuels from food and feed crops (scenario ``red_crop_cap``).

RED III (Directive (EU) 2023/2413, Art. 26(1)) limits the share of biofuels
from food and feed crops in a member state's transport energy to its 2020
share plus one percentage point, and to at most 7 %.

The scenario approximates this cap in the simplest way: crop-based biofuel
production in a country cannot grow beyond what today's capacity (the Eurostat
existing capacity) allows. Plants may be rebuilt when they retire, but not
expanded. Switched on by `ScenarioSettings.sensitivity_red_crop_cap` and run
next to the default scenario.

- Ethanol: the capacity of ethanol_1G_starch and ethanol_1G_sugar is limited
  to their own existing capacity.
- Biodiesel and renewable diesel/jet: FAME, HVO_diesel and HVO_jet all take
  vegetable oil (oily_biomass), which only comes from oil crops via
  oil_crops_to_oily_biomass. That route is limited to the vegetable oil that
  today's FAME capacity (Eurostat biodiesels, which include HVO plants)
  consumes at full load. The three technologies share this budget, so HVO can
  grow in the future at the expense of FAME.

Simplifications:

- The cap is an absolute amount (today's capacity), not a share of the
  transport energy, which is endogenous in the model.
- Without existing capacities (`use_existing_capacities = False`) the limit
  is zero, i.e. no crop-based biofuels at all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import numpy as np
import pandas as pd
from zen_creator import AssumptionInformation, Scenario

if TYPE_CHECKING:
    from zen_creator import Attribute, ConversionTechnology

RED_CROP_CAP_SCENARIO = "red_crop_cap"

# crop-based ethanol, capped at its own existing capacity
CROP_ETHANOL_TECHNOLOGIES: tuple[str, ...] = ("ethanol_1G_starch", "ethanol_1G_sugar")
# route supplying the vegetable oil of FAME, HVO_diesel and HVO_jet, capped at
# the vegetable oil use of today's FAME capacity
VEGETABLE_OIL_ROUTE = "oil_crops_to_oily_biomass"
_BIODIESEL_TECHNOLOGY = "FAME"

_DESCRIPTION = (
    "Not limited by default. In scenario red_crop_cap, the RED III cap on biofuels "
    "from food and feed crops (Art. 26(1): at most the 2020 share plus one "
    "percentage point, and at most 7 % of transport energy) is approximated by "
    "limiting crop-based biofuel production in each country to what today's "
    "existing capacity (Eurostat) allows, and to zero where there is none. "
)


def get_capacity_limit_red_crop_cap(element: ConversionTechnology) -> Attribute:
    """Return the capacity limit of a crop-based ethanol technology or of the
    vegetable oil route.

    Unlimited by default. In scenario ``red_crop_cap``, limited per node:

    - ethanol_1G_starch / ethanol_1G_sugar: to their own existing capacity.
    - oil_crops_to_oily_biomass: to the vegetable oil input of today's FAME
      capacity, shared by FAME, HVO_diesel and HVO_jet.

    Args:
        element: One of `CROP_ETHANOL_TECHNOLOGIES` or `VEGETABLE_OIL_ROUTE`.

    Returns:
        Attribute: The capacity limit attribute of the element.
    """
    assert element.name in (*CROP_ETHANOL_TECHNOLOGIES, VEGETABLE_OIL_ROUTE), (
        f"This function is only applicable to {list(CROP_ETHANOL_TECHNOLOGIES)} "
        f"and {VEGETABLE_OIL_ROUTE}."
    )
    attr = element.capacity_limit
    if not element.settings.scenario.sensitivity_red_crop_cap:
        return attr

    if element.name == VEGETABLE_OIL_ROUTE:
        basis = cast(
            "ConversionTechnology", element.model.elements[_BIODIESEL_TECHNOLOGY]
        )
        # MWh vegetable oil per MWh biodiesel
        factor = _input_per_output(basis, carrier="oily_biomass")
        description = _DESCRIPTION + (
            "For vegetable oil, the crushing route is limited to the oil input "
            f"of today's FAME capacity ({factor:.3f} MWh oil per MWh biodiesel, "
            "at full load); FAME, HVO_diesel and HVO_jet share this oil."
        )
    else:
        basis, factor = element, 1.0
        description = _DESCRIPTION

    existing = basis.capacity_existing
    unit = existing.unit
    limit = None
    if existing.df is not None:
        # today's capacity per node, summed over the construction years
        limit = cast(pd.Series, existing.df.groupby(level="node").sum() * factor)
        limit.name = "capacity_limit"
    scenario = Scenario(RED_CROP_CAP_SCENARIO, default_value=0, unit=unit, df=limit)
    return attr.set_data(
        default_value=np.inf,
        unit=unit,
        source=AssumptionInformation(description=description),
        scenarios=scenario,
    )


def _input_per_output(element: ConversionTechnology, carrier: str) -> float:
    """Return the input of a carrier per unit of the reference carrier output."""
    for entry in element.conversion_factor.default_value:
        if carrier in entry:
            return float(entry[carrier]["default_value"])
    raise KeyError(f"{element.name} has no conversion factor for {carrier}.")
