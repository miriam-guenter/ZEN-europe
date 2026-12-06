from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from zen_creator import Model

import numpy as np
from zen_creator import AssumptionInformation, SourceInformation
from zen_creator.elements import Carrier
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.datasets.carrier.biomass_availability import (
    BiomassAvailability,
)
from zen_europe.datasets.datasets.carrier.biomass_scenarios import (
    BiomassScenarioAvailability,
)
from zen_europe.datasets.datasets.carrier.enspreso_biomass import (
    EnspresoBiomassAvailability,
    EnspresoBiomassPrice,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.biomass_sustainability import BIOMASS_SCENARIOS


class BiomassFeedstock(Carrier):
    """Base class for primary biomass feedstocks with ENSPRESO potentials and
    prices. Subclasses only set `name`, `_biomass_types` and, if needed,
    `_biomass_shares` / `_price_types`, and `_availability_dataset` /
    `_default_scenario` for potentials that do not come from ENSPRESO.

    Default potential: `_default_scenario` of `_availability_dataset` (ENSPRESO
    ENS_Med). With `sensitivity_biomass_sustainability`, the biomass scenarios
    (S1-S4, no biomass) are added from BiomassScenarioAvailability, see
    zen_europe/utils/biomass_sustainability.py."""

    name: str = "biomass_feedstock"
    # intermediate base class: adds no folder level to the output path
    subpath: ClassVar[str] = ""

    # energy-commodity codes belonging to this feedstock (ENSPRESO codes, or the
    # codes of the dataset in `_availability_dataset`)
    _biomass_types: ClassVar[list[str]] = []
    # share of a code assigned to this feedstock, for codes split across carriers
    _biomass_shares: ClassVar[dict[str, float]] = {}
    # codes used for the ENSPRESO price; defaults to `_biomass_types`
    _price_types: ClassVar[list[str] | None] = None
    # dataset and scenario of the default potential
    _availability_dataset: ClassVar[type[BiomassAvailability]] = (
        EnspresoBiomassAvailability
    )
    _default_scenario: ClassVar[str] = "ENS_Med"
    # whether the dataset has ENS_Low/ENS_High for `sensitivity_biomass`
    _has_ens_levels: ClassVar[bool] = True

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)
        ecb = ECBInflation(source_path=self.source_path)
        self.get_inflation_rate = ecb.get_inflation_rate

    # ---------------------------------------------------------------- scenarios
    def _scenario_variations(self) -> list[tuple[type, str, str, str, float]]:
        """Scenario variations of the potential:
        (dataset class, scenario name, dataset scenario, file suffix, factor)."""
        variations = []
        if self.settings.scenario.sensitivity_biomass_sustainability:
            variations += [
                (BiomassScenarioAvailability, s.name, s.potentials, s.name, s.factor)
                for s in BIOMASS_SCENARIOS
            ]
        if self.settings.scenario.sensitivity_biomass and self._has_ens_levels:
            variations += [
                (self._availability_dataset, "biomass_low", "ENS_Low", "low", 1.0),
                (self._availability_dataset, "biomass_high", "ENS_High", "high", 1.0),
            ]
        return variations

    def _set_availability_import(self) -> Attribute:
        """Return the hourly import availability (default and scenarios)."""
        if self.settings.availability.annual_cap_biomass_import:
            # no hourly cap: the annual cap lets the model use biomass unevenly
            return self.availability_import.set_data(
                default_value=np.inf,
                source=AssumptionInformation(
                    description="Not capped hourly, as availability_import_yearly "
                    "caps the annual potential."
                ),
            )
        attr = self._availability_dataset(self.source_path).get_availability_import(
            element=self,
            biomass_types=self._biomass_types,
            shares=self._biomass_shares,
            scenario=self._default_scenario,
        )
        attr.add_scenarios(
            [
                dataset(self.source_path).get_availability_import_scenario(
                    element=self,
                    biomass_types=self._biomass_types,
                    shares=self._biomass_shares,
                    name=name,
                    scenario=scenario,
                    suffix=suffix,
                    factor=factor,
                )
                for dataset, name, scenario, suffix, factor in self._scenario_variations()
            ]
        )
        return attr

    def _set_availability_import_yearly(self) -> Attribute:
        """Return the yearly import availability (default and scenarios)."""
        if not self.settings.availability.annual_cap_biomass_import:
            return self.availability_import_yearly
        attr = self._availability_dataset(self.source_path).get_availability_import_yearly(
            element=self,
            biomass_types=self._biomass_types,
            shares=self._biomass_shares,
            scenario=self._default_scenario,
        )
        attr.add_scenarios(
            [
                dataset(self.source_path).get_availability_import_yearly_scenario(
                    element=self,
                    biomass_types=self._biomass_types,
                    shares=self._biomass_shares,
                    name=name,
                    scenario=scenario,
                    suffix=suffix,
                    factor=factor,
                )
                for dataset, name, scenario, suffix, factor in self._scenario_variations()
            ]
        )
        return attr

    # ---------------------------------------------------------------- price
    def _set_price_import(self) -> Attribute:
        """Return the import price from ENSPRESO prices."""
        enspreso = EnspresoBiomassPrice(self.source_path)
        return enspreso.get_price_import(
            element=self,
            biomass_types=self._price_types or self._biomass_types,
            regional_prices=self.settings.cost.use_nodal_biomass_prices,
        )

    def _fixed_price_import(
        self, price: float, base_year: int, source: SourceInformation
    ) -> Attribute:
        """Set a constant import price [Euro/MWh of `base_year`], inflated to
        the price year, for feedstocks without an ENSPRESO price."""
        inflation = self.get_inflation_rate(
            base_year=base_year, target_year=self.settings.time.price_year
        )
        return self.price_import.set_data(
            default_value=price * inflation, unit="Euro/MWh", source=source
        )
