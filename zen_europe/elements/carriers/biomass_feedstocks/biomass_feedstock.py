from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from zen_creator import Model

import numpy as np
from zen_creator import AssumptionInformation
from zen_creator.elements import Carrier
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.datasets.carrier.enspreso_biomass import (
    EnspresoBiomassAvailability,
    EnspresoBiomassPrice,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.biomass_sustainability import biomass_sustainability_scenarios


class BiomassFeedstock(Carrier):
    """Base class for primary biomass feedstocks with ENSPRESO potentials and
    prices. Subclasses only set `name`, `_biomass_types` and, if needed,
    `_biomass_shares` / `_price_types`, and `_availability_dataset` for
    potentials that do not come from ENSPRESO."""

    name: str = "biomass_feedstock"
    # intermediate base class: adds no folder level to the output path
    subpath: ClassVar[str] = ""

    # ENSPRESO energy-commodity codes belonging to this feedstock
    _biomass_types: ClassVar[list[str]] = []
    # share of a code assigned to this feedstock, for codes split across carriers
    _biomass_shares: ClassVar[dict[str, float]] = {}
    # codes used for the price; defaults to `_biomass_types`
    _price_types: ClassVar[list[str] | None] = None
    # dataset of the potentials; the price is always taken from ENSPRESO
    _availability_dataset: ClassVar[type[EnspresoBiomassAvailability]] = (
        EnspresoBiomassAvailability
    )

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)
        ecb = ECBInflation(source_path=self.source_path)
        self.get_inflation_rate = ecb.get_inflation_rate

    def _set_availability_import(self) -> Attribute:
        """Return the import availability from ENSPRESO potentials."""
        if self.settings.availability.annual_cap_biomass_import:
            # no hourly cap: the annual cap lets the model use biomass unevenly
            return self.availability_import.set_data(
                default_value=np.inf,
                source=AssumptionInformation(
                    description="Not capped hourly, as availability_import_yearly "
                    "caps the annual ENSPRESO potential."
                ),
            )

        enspreso = self._availability_dataset(self.source_path)
        attr = enspreso.get_availability_import(
            element=self, biomass_types=self._biomass_types, shares=self._biomass_shares
        )
        if self.settings.scenario.sensitivity_biomass_sustainability:
            # restricted potentials, see zen_europe/utils/biomass_sustainability.py
            attr.add_scenarios(
                [
                    enspreso.get_availability_import_scenario(
                        element=self,
                        biomass_types=self._biomass_types,
                        shares=self._biomass_shares,
                        name=scenario.name,
                        ens_scenario=scenario.ens_scenario,
                        suffix=scenario.name,
                        factor=factor,
                    )
                    for scenario, factor in biomass_sustainability_scenarios(self.name)
                ]
            )
        if self.settings.scenario.sensitivity_biomass:
            attr.add_scenarios(
                [
                    enspreso.get_availability_import_scenario(
                        element=self,
                        biomass_types=self._biomass_types,
                        shares=self._biomass_shares,
                        name="biomass_low",
                        ens_scenario="ENS_Low",
                        suffix="low",
                    ),
                    enspreso.get_availability_import_scenario(
                        element=self,
                        biomass_types=self._biomass_types,
                        shares=self._biomass_shares,
                        name="biomass_high",
                        ens_scenario="ENS_High",
                        suffix="high",
                    ),
                ]
            )
        return attr

    def _set_availability_import_yearly(self) -> Attribute:
        """Return the yearly import availability from ENSPRESO potentials."""
        if not self.settings.availability.annual_cap_biomass_import:
            return self.availability_import_yearly
        enspreso = self._availability_dataset(self.source_path)
        attr = enspreso.get_availability_import_yearly(
            element=self, biomass_types=self._biomass_types, shares=self._biomass_shares
        )
        # same scenarios as the hourly cap: (name, ENSPRESO scenario, suffix, factor)
        variations = []
        if self.settings.scenario.sensitivity_biomass_sustainability:
            variations += [
                (scenario.name, scenario.ens_scenario, scenario.name, factor)
                for scenario, factor in biomass_sustainability_scenarios(self.name)
            ]
        if self.settings.scenario.sensitivity_biomass:
            variations += [
                ("biomass_low", "ENS_Low", "low", 1.0),
                ("biomass_high", "ENS_High", "high", 1.0),
            ]
        attr.add_scenarios(
            [
                enspreso.get_availability_import_yearly_scenario(
                    element=self,
                    biomass_types=self._biomass_types,
                    shares=self._biomass_shares,
                    name=name,
                    ens_scenario=ens_scenario,
                    suffix=suffix,
                    factor=factor,
                )
                for name, ens_scenario, suffix, factor in variations
            ]
        )
        return attr

    def _set_price_import(self) -> Attribute:
        """Return the import price from ENSPRESO prices."""
        enspreso = EnspresoBiomassPrice(self.source_path)
        return enspreso.get_price_import(
            element=self,
            biomass_types=self._price_types or self._biomass_types,
            regional_prices=self.settings.cost.use_nodal_biomass_prices,
        )
