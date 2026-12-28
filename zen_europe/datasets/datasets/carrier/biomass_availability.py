from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from zen_creator.elements.carriers.carrier import Carrier

import pandas as pd
from zen_creator import Scenario
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.utils.attribute import Attribute, SourceInformation

from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import interpolate_missing_years


class BiomassAvailabilityMixin:
    """Turns biomass potentials into the import availability of a carrier.

    The potentials are a table with the columns Year, Scenario, NUTS0, Energy
    Commodity (a code) and Value (PJ/a), given by `_potential_table`. The
    potential of a carrier (the sum over its codes) in one scenario becomes its
    import availability (GW) or yearly import availability (GWh). Used by the
    datasets of BiomassAvailability and by the collection BiomassPotentials.
    """

    # source named in the attribute descriptions
    _source_label: ClassVar[str] = "biomass potentials"

    def _potential_table(self) -> pd.DataFrame:
        """Return the potentials (Year, Scenario, NUTS0, Energy Commodity, Value)."""
        raise NotImplementedError

    def _source_metadata(self) -> Any:
        """Return the metadata cited in the attribute sources."""
        raise NotImplementedError

    def get_availability_import(
        self,
        element: Carrier,
        biomass_types: list[str],
        scenario: str = "ENS_Med",
        shares: dict[str, float] | None = None,
    ) -> Attribute:
        """
        Compute the import availability of a biomass carrier from the potentials.

        Filters the potentials to the given
        scenario and energy-commodity codes, converts to GW, and derives the
        reference-year value per node plus its yearly variation relative to
        that reference year.

        :param element: The Carrier element for which to compute the import
        availability.
        :param biomass_types:
            List of energy-commodity codes to filter the data.
        :param scenario: The scenario for which to compute the import availability.
        :param shares: Optional share of each energy-commodity code assigned to
            this carrier (see `_get_availability_import`).

        Returns:
            Attribute: the element's `availability_import` attribute, updated
                with the computed data.
        """
        reference_year_values, yearly_variation = self._compute_availability_import(
            element=element,
            biomass_types=biomass_types,
            scenario=scenario,
            shares=shares,
        )

        source = SourceInformation(
            description=(
                f"Biomass import availability derived from {self._source_label} "
                f"{biomass_types}, scenario '{scenario}'. "
                "Values are converted from PJ/a to GW and interpolated to fill "
                "missing years; the yearly variation is expressed relative to "
                "the reference year."
            ),
            metadata=self._source_metadata(),
        )
        return element.availability_import.set_data(
            source=source,
            df=reference_year_values,
            unit="GW",
            yearly_variations_df=yearly_variation,
        )

    def get_availability_import_scenario(
        self,
        element: Carrier,
        biomass_types: list[str],
        name: str,
        scenario: str,
        suffix: str,
        shares: dict[str, float] | None = None,
        factor: float = 1.0,
    ) -> Scenario:
        """
        Build a scenario variation of the import availability from another
        scenario of the dataset, e.g. for a biomass sensitivity analysis.

        :param element: The Carrier element for which to compute the availability.
        :param biomass_types:
            List of energy-commodity codes to filter the data.
        :param name: The name of the scenario, e.g. 'biomass_low'.
        :param scenario: The scenario of the dataset to read, e.g. 'ENS_Low' or 'S1'.
        :param suffix: Suffix of the generated files, e.g. 'low'.
        :param factor: Factor on the potential of `scenario`, e.g. 0.5 to
            keep half of it. The yearly variation is unchanged.

        Returns:
            Scenario: Variation of `availability_import` for this scenario.
        """
        reference_year_values, yearly_variation = self._compute_availability_import(
            element=element,
            biomass_types=biomass_types,
            scenario=scenario,
            shares=shares,
        )
        reference_year_values = reference_year_values * factor
        return Scenario(
            name,
            suffix=suffix,
            df=reference_year_values,
            yearly_variations_df=yearly_variation,
        )

    def _compute_availability_import(
        self,
        element: Carrier,
        biomass_types: list[str],
        scenario: str,
        shares: dict[str, float] | None = None,
    ) -> tuple[pd.Series, pd.DataFrame]:
        """
        Compute the reference-year import availability and its yearly
        variation from the potentials.

        :param element: The Carrier element for which to compute the availability.
        :param biomass_types:
            List of energy-commodity codes to filter the data.
        :param scenario: The scenario of the dataset to read, e.g. 'ENS_Med'.

        Returns:
            tuple: The reference-year import availability (GW) per node, and
                its yearly variation relative to that reference year.
        """
        potential = self._get_availability_import(
            biomass_types=biomass_types, scenario=scenario, shares=shares
        )
        potential = potential.groupby(["NUTS0", "Year"]).sum()["Value"].unstack()
        potential = (
            potential / Constants.GJ_PER_MWH * 1000 / Constants.HOURS_PER_YEAR
        )  # PJ/a -> GW
        potential = interpolate_missing_years(potential)

        nodes = pd.Index(element.model.config.system.set_nodes)
        common_nodes = nodes.intersection(potential.index)
        potential = potential.loc[common_nodes].sort_index()
        potential.index.name = "node"

        reference_year = element.settings.time.reference_year
        potential = potential.loc[:, reference_year:]
        yearly_variation = potential.div(potential[reference_year], axis=0)
        reference_year_values = potential[reference_year]
        reference_year_values.name = "availability_import"

        return reference_year_values, yearly_variation

    def get_availability_import_yearly(
        self,
        element: Carrier,
        biomass_types: list[str],
        scenario: str = "ENS_Med",
        shares: dict[str, float] | None = None,
    ) -> Attribute:
        """
        Compute the yearly import availability of a biomass carrier from the
        potentials.

        Filters the potentials to the given
        scenario and energy-commodity codes, converts to GWh

        :param element: The Carrier element for which to compute the import
        availability.
        :param biomass_types:
            List of energy-commodity codes to filter the data.
        :param scenario: The scenario for which to compute the import availability.

        Returns:
            Attribute: the element's `availability_import` attribute, updated
                with the computed data.
        """
        potential = self._compute_availability_import_yearly(
            element=element,
            biomass_types=biomass_types,
            scenario=scenario,
            shares=shares,
        )
        source = SourceInformation(
            description=(
                f"Annual biomass import availability derived from {self._source_label} "
                f"{biomass_types}, scenario '{scenario}'. "
                "Values are converted from PJ/a to GWh and interpolated to fill "
                "missing years."
            ),
            metadata=self._source_metadata(),
        )
        return element.availability_import_yearly.set_data(
            source=source,
            default_value=0.0,  # nodes without data get no biomass, not unlimited
            df=potential,
            unit="GWh",
        )

    def get_availability_import_yearly_scenario(
        self,
        element: Carrier,
        biomass_types: list[str],
        name: str,
        scenario: str,
        suffix: str,
        shares: dict[str, float] | None = None,
        factor: float = 1.0,
    ) -> Scenario:
        """
        Build a scenario variation of the yearly import availability, see
        `get_availability_import_scenario`.
        """
        potential = self._compute_availability_import_yearly(
            element=element,
            biomass_types=biomass_types,
            scenario=scenario,
            shares=shares,
        )
        return Scenario(name, suffix=suffix, df=potential * factor)

    def _compute_availability_import_yearly(
        self,
        element: Carrier,
        biomass_types: list[str],
        scenario: str,
        shares: dict[str, float] | None = None,
    ) -> pd.DataFrame:
        """Return the yearly import availability (GWh), one row per year and one
        column per node."""
        potential = self._get_availability_import(
            biomass_types=biomass_types, scenario=scenario, shares=shares
        )
        potential = potential.groupby(["NUTS0", "Year"]).sum()["Value"].unstack()
        potential = potential / Constants.GJ_PER_MWH * 1000  # PJ/a -> GWh
        potential = interpolate_missing_years(potential)

        nodes = pd.Index(element.model.config.system.set_nodes)
        common_nodes = nodes.intersection(potential.index)
        potential = potential.loc[common_nodes].sort_index()

        reference_year = element.settings.time.reference_year
        potential = potential.loc[:, reference_year:].T
        potential.index.name = "year"
        return potential

    def _get_availability_import(
        self,
        biomass_types: list[str],
        scenario: str = "ENS_Med",
        shares: dict[str, float] | None = None,
    ) -> pd.DataFrame:
        """
        Compute the import availability of a biomass carrier from the potentials.

        Filters the potentials to the given
        scenario and energy-commodity codes.

        :param biomass_types:
            List of energy-commodity codes to filter the data.
        :param scenario: The scenario for which to compute the import availability.
        :param shares:
            Optional share of each energy-commodity code assigned to
            this carrier, for codes that are split across several carriers. Codes not in
            `shares` are fully assigned.
        Returns:
            potential: DataFrame with the availability of biomass per node and year.
        """
        data = self._potential_table()
        potential = data[
            (data["Scenario"] == scenario)
            & (data["Energy Commodity"].isin(biomass_types))
        ].copy()
        if shares:
            potential["Value"] *= potential["Energy Commodity"].map(shares).fillna(1.0)
        return potential


class BiomassAvailability(BiomassAvailabilityMixin, Dataset[pd.DataFrame]):
    """Base class for datasets of biomass potentials per country.

    Subclasses provide the metadata, the path and the data, the table of
    BiomassAvailabilityMixin. Subclasses: EnspresoBiomassAvailability,
    MopoBiomassAvailability.
    """

    name = "biomass_availability"

    def _potential_table(self) -> pd.DataFrame:
        return self.data

    def _source_metadata(self) -> Any:
        return self.metadata
