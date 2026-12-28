from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Dict, cast

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset

import numpy as np
import pandas as pd
from zen_creator import DatasetCollection, instance_cache

from zen_europe.datasets.datasets.carrier.biomass_availability import (
    BiomassAvailabilityMixin,
)
from zen_europe.datasets.datasets.carrier.biomass_factors import BiomassFactors
from zen_europe.datasets.datasets.carrier.enspreso_biomass import (
    EnspresoBiomassAvailability,
)
from zen_europe.datasets.datasets.carrier.mopo_biomass import MopoBiomassAvailability

GROUP_KEYS = ["Group", "NUTS0", "Year"]
FACTORS = ["t", "E", "L", "P", "C", "M"]


class BiomassPotentials(BiomassAvailabilityMixin, DatasetCollection):
    """Biomass potentials of the factor method, from ENSPRESO, Mopo and factors.

    Per scenario, country, year and energy-commodity code (PJ/a), computed with
    the factors of BiomassFactors. For each group of a code::

        T = max(base x t, today's use / today_share_of_T)  theoretical potential
        P = T x E x L x P x (1 - C) x M                    2030-2050

    The base is ENSPRESO High (Mopo High for biowaste 5112, Concawe for UCO,
    today's net imports for IMP_UCO and IMP_PELLETS); ENSPRESO code MINBIOAGRW1
    is split into its groups with the shares of BiomassFactors. Imports are not
    raised to today's use. In 2020 the potential is today's use, except where a
    scenario applies from 2020. Scenarios: S1 (business as usual), S2 (energy
    security), S3 (materials & carbon sink), S4 (ancillary only).
    """

    name = "biomass_potentials"
    _source_label: ClassVar[str] = (
        "biomass potentials of the factor method (ENSPRESO and Mopo x factors)"
    )
    YEARS: ClassVar[list[int]] = [2020, 2030, 2040, 2050]

    def __init__(self, source_path: Path | str | None):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "enspreso": EnspresoBiomassAvailability(self.source_path),
            "mopo": MopoBiomassAvailability(self.source_path),
            "factors": BiomassFactors(self.source_path),
        }

    def _source_metadata(self) -> Any:
        return self.metadata

    @instance_cache
    def _potential_table(self) -> pd.DataFrame:
        tables = cast(BiomassFactors, self.data["factors"]).data
        base = self._base(tables)
        today = tables["current_use"].rename(columns={"Value": "U0"})
        base = base.merge(
            today, on=["NUTS0", "Group", "Energy Commodity"], how="left"
        ).fillna({"U0": 0.0})
        potentials = [
            self._scenario(base, factors).assign(Scenario=scenario)
            for scenario, factors in tables["factors"].groupby("Scenario")
        ]
        keys = ["Year", "Scenario", "NUTS0", "Energy Commodity"]
        return pd.concat(potentials).groupby(keys)["Value"].sum().reset_index()

    def _base(self, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Base of every group and code per country and year (PJ/a)."""
        high = [
            cast(EnspresoBiomassAvailability, self.data["enspreso"]).data,
            cast(MopoBiomassAvailability, self.data["mopo"]).data,
        ]
        high = [d[d["Scenario"] == "ENS_High"] for d in high]
        uco = tables["uco_potential"].assign(**{"Energy Commodity": "UCO"})
        values = pd.concat([*high, uco])
        values["Value"] = pd.to_numeric(values["Value"], errors="coerce").fillna(0.0)
        keys = ["NUTS0", "Year", "Energy Commodity"]
        values = values.groupby(keys)["Value"].sum().reset_index()

        groups = tables["groups"]
        domestic = groups[groups["kind"] == "domestic"].merge(
            values, on="Energy Commodity"
        )
        domestic = domestic.merge(tables["agri_shares"], on=GROUP_KEYS, how="left")
        split = domestic["Energy Commodity"] == "MINBIOAGRW1"
        domestic["base"] = domestic["Value"] * domestic["Share"].where(split, 1.0)
        imports = groups[groups["kind"] == "import"].merge(
            tables["current_use"], on=["Group", "Energy Commodity"]
        )
        imports = pd.concat([imports.assign(Year=y) for y in self.YEARS])
        imports = imports.rename(columns={"Value": "base"})
        columns = [*GROUP_KEYS, "Energy Commodity", "kind", "today_share_of_T", "base"]
        base = pd.concat([domestic[columns], imports[columns]], ignore_index=True)
        return base[base["Year"].isin(self.YEARS)]

    def _scenario(self, base: pd.DataFrame, factors: pd.DataFrame) -> pd.DataFrame:
        """Potential of one scenario per group, code, country and year (PJ/a)."""
        keys = ["Group", "Energy Commodity", "Year"]
        eu = factors[factors["NUTS0"].isna()].drop(columns="NUTS0")
        country = factors[factors["NUTS0"].notna()][[*keys, "NUTS0", *FACTORS]]
        x = base.merge(eu, on=keys, how="left")
        # country rows replace the EU27 factors of that country
        x = x.merge(country, on=[*keys, "NUTS0"], how="left", suffixes=("", "_c"))
        for f in FACTORS:
            x[f] = x[f"{f}_c"].fillna(x[f])
        group = [x[k] for k in GROUP_KEYS]
        theoretical = x["base"] * x["t"]
        # the group's theoretical potential is never below today's use (domestic),
        # shared among its codes like the potential above it
        total = theoretical.groupby(group).transform("sum")
        count = theoretical.groupby(group).transform("size")
        weight = (theoretical / total).where(total > 0, 1.0 / count)
        floor = x["U0"].groupby(group).transform("sum") / x["today_share_of_T"].fillna(
            1.0
        )
        floor = floor.where(x["kind"] == "domestic", 0.0)
        T = np.maximum(total, floor) * weight
        P = T * x["E"] * x["L"] * x["P"] * (1 - x["C"]) * x["M"]
        today = x["Year"].eq(2020) & x["t"].isna()  # no scenario row: today's use
        return x.assign(Value=P.where(~today, x["U0"]))
