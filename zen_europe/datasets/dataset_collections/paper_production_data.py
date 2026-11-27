from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import Attribute, DatasetCollection
from zen_creator.datasets.datasets.metadata import (
    AssumptionInformation,
    SourceInformation,
)

from zen_europe.datasets.dataset_collections.industry_production_data import (
    DATA_YEAR,
    IndustryProductionData,
)
from zen_europe.datasets.datasets.carrier.faostat_forestry import FAOSTATForestry
from zen_europe.datasets.datasets.carrier.rehfeldt2017 import Rehfeldt2017
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import class_attribute, conversion_entries, instance_cache

if TYPE_CHECKING:
    from zen_creator import Carrier, ConversionTechnology, Dataset
    from zen_creator.utils.settings import Settings

SECTOR = "paper"
# the Rehfeldt et al. (2017) sub-process and its JRC-EU-TIMES process of each
# technology, by its class attribute `stage`: pulp from pulpwood (pulp_production),
# pulp from recovered paper (pulp_production_recycled) and paper from pulp
# (paper_production, the paper machine)
STAGE_SUB_PROCESS = {
    "pulp": ("chemical_pulp", "IPPPUPCHE01"),
    "recycled_pulp": ("recovered_fibres", "IPPLOWQUA01"),
    "paper": ("paper", "IPPHIGQUA01"),
}
# material inputs; they are no energy input for the waste heat
MATERIAL_CARRIERS = ("pulpwood", "pulp")
# FAOSTAT items; "Pulp for paper" is wood pulp without dissolving pulp, plus pulp
# from other fibres
PAPER = "Paper and paperboard"
PULP = "Pulp for paper"
RECOVERED_PAPER = "Recovered paper"
# pulpwood per tonne of air-dry pulp (90 % dry matter): dry wood per dry pulp is
# 1 / yield. Yield of chemical pulp: about 43 % for fully bleached and about 50 % for
# unbleached kraft pulp (Environmental Paper Network, paper calculator; FAO); of
# mechanical pulp 90-98 %, lower for the semi-chemical pulp that FAOSTAT reports with
# it. 
PULP_YIELD = {"Chemical wood pulp": 0.47, "Mechanical and semi-chemical wood pulp": 0.9}
AIR_DRY_CONTENT = 0.9
WOOD_LHV_DRY = 19.0  # GJ/t oven-dry wood (Forest Research, UK; NIBIO: 19.1 GJ/t for softwood)


class PaperProductionData(DatasetCollection):
    """The paper sector: pulp from pulpwood or from recovered paper, and paper from
    pulp. Demand, pulp trade, pulpwood supply, recycling limit, energy intensity,
    capacity and lifetime."""

    name = "paper_production_data"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "industry_production_data": IndustryProductionData(
                self.settings, self.source_path
            ),
            "rehfeldt2017": Rehfeldt2017(self.source_path),
            "faostat_forestry": FAOSTATForestry(self.source_path),
        }

    # ---------- carriers ----------

    def get_demand_paper(self, element: Carrier) -> Attribute:
        """Get the paper demand: today's production."""
        return self._industry.get_demand(
            element,
            self.calculate_production(self._nodes(element)),
            f"The production is the FAOSTAT production of '{PAPER}' in {DATA_YEAR}.",
        )

    def get_demand_pulp(self, element: Carrier) -> Attribute:
        """Get the pulp demand: today's net pulp exports."""
        net_export = self.calculate_pulp_net_export(self._nodes(element))
        return element.demand.set_data(
            default_value=0.0,
            unit="tproduct/h",
            df=net_export.clip(lower=0.0).rename("demand"),
            source=self._source(
                "The pulp demand is today's net pulp export, flat over the year, where "
                f"positive. {self._describe_pulp_balance()}"
            ),
        )

    def get_availability_import_pulp(self, element: Carrier) -> Attribute:
        """Limit the pulp imports to today's net pulp imports."""
        net_export = self.calculate_pulp_net_export(self._nodes(element))
        return element.availability_import.set_data(
            default_value=0.0,
            unit="tproduct/h",
            df=(-net_export).clip(lower=0.0).rename("availability_import"),
            source=self._source(
                "The pulp import is at most today's net pulp import, where positive. "
                f"{self._describe_pulp_balance()}"
            ),
        )

    def get_availability_import_pulpwood(self, element: Carrier) -> Attribute:
        """Limit the pulpwood to today's pulpwood use."""
        nodes = self._nodes(element)
        supply = self.calculate_pulp_production(nodes) * self.calculate_wood_per_pulp(
            nodes
        )
        return element.availability_import.set_data(
            default_value=0.0,
            unit="GW",
            df=supply.rename("availability_import"),
            source=self._source(
                "The pulpwood is at most today's pulpwood use: the FAOSTAT production "
                f"of '{PULP}' in {DATA_YEAR} times the pulpwood per tonne of pulp. "
                "Pulpwood is only used by pulp_production, so the pulpwood that "
                "recycling saves stays unused."
            ),
        )

    # ---------- technologies ----------

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Get the material and energy input per tonne of product of the element's
        stage. The pulpwood of pulp_production is set per node, see
        `add_nodal_pulpwood`; its default value is the production-weighted mean."""
        stage = class_attribute(element, "stage")
        entries: list[dict[str, Any]] = []
        if stage == "pulp":
            wood = self._calculate_mean_wood_per_pulp()
            entries.append({"pulpwood": self._entry(wood, "GW/(tproduct/h)")})
            description = (
                "A tonne of pulp takes pulpwood (yields of "
                f"{', '.join(f'{v:.0%}' for v in PULP_YIELD.values())} for chemical "
                "and mechanical pulp, by the node's mix) and the energy of chemical "
                "pulping."
            )
        elif stage == "paper":
            fibre = self.calculate_fibre_per_paper()
            entries.append({"pulp": self._entry(fibre, "tproduct/tproduct")})
            description = (
                f"A tonne of paper takes {fibre:.3f} t of pulp, the FAOSTAT apparent "
                "consumption of pulp and recovered paper per paper production in "
                f"{DATA_YEAR}, and the energy of the paper machine."
            )
        else:
            description = (
                "A tonne of pulp takes the energy of processing recovered fibre; the "
                "recovered paper is not a carrier, see capacity_limit."
            )
        energy = self.calculate_conversion_factors(stage)
        entries += [
            {str(carrier): self._entry(value, "GW/(tproduct/h)")}
            for carrier, value in energy.items()
        ]
        carriers = sorted(str(carrier) for entry in entries for carrier in entry)
        declared = sorted(cast(list[str], element.input_carrier.default_value))
        if declared != carriers:
            raise ValueError(
                f"The input carriers of {element.name} {declared} differ from the "
                f"carriers of its data {carriers}."
            )
        efficiency = self._industry.reference_boiler_efficiency
        return element.conversion_factor.set_data(
            default_value=entries,
            source=self._source(
                f"{description} The energy intensity is that of the Rehfeldt et al. "
                "(2017) sub-process; the fuel above 200 °C is split by the JRC-IDEES "
                "fuel mix of paper, the heat below 200 °C into bands with the "
                "Rehfeldt temperature distribution and, for 100-200 °C, with Wolf "
                "(2017), and converted from final energy to useful heat with a "
                f"reference boiler efficiency of {efficiency:.1%}."
            ),
        )

    def add_nodal_pulpwood(
        self, element: ConversionTechnology, attr: Attribute
    ) -> Attribute:
        """Set the pulpwood input of pulp_production per node in the conversion
        factor `attr`; the other technologies are returned unchanged.

        All carriers are columns of the table: ZEN-garden reads a column per carrier
        and would apply a single column to every carrier."""
        if class_attribute(element, "stage") != "pulp":
            return attr
        wood = self.calculate_wood_per_pulp(self._nodes(element))
        df = pd.DataFrame(
            {
                carrier: wood
                if carrier == "pulpwood"
                else pd.Series(values["default_value"], index=wood.index)
                for entry in conversion_entries(attr)
                for carrier, values in entry.items()
            }
        ).rename_axis("node")
        return attr.set_data(
            df=df,
            source=self._source(
                "The pulpwood per tonne of pulp is given per node, from the node's "
                "mix of chemical and mechanical pulp."
            ),
        )

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """Get the existing capacity: today's production."""
        stage = class_attribute(element, "stage")
        production = self.calculate_stage_production(self._nodes(element))[stage]
        return self._industry.get_capacity_existing(
            element,
            production,
            f"The existing capacity is today's production (FAOSTAT {DATA_YEAR}; "
            f"{self._describe_pulp_use()}). The technologies have no cost, so the "
            "capacity utilisation does not matter.",
        )

    def get_capacity_limit_recycled_pulp(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Limit the pulp from recovered paper to the maximum recycled share of
        today's pulp use, or today's recycled share where higher."""
        nodes = self._nodes(element)
        max_share = self.settings.operation.max_recycled_paper_share
        share = (1.0 - self.calculate_wood_pulp_share(nodes)).clip(lower=max_share)
        limit = self.calculate_pulp_use(nodes) * share
        return element.capacity_limit.set_data(
            default_value=0.0,
            unit="tproduct/h",
            df=limit.rename("capacity_limit").to_frame(),
            source=self._source(
                "The pulp from recovered paper is at most the maximum recycled share "
                f"of {max_share:.0%} (setting operation.max_recycled_paper_share) of "
                "today's pulp use, or today's recycled share where higher. "
                f"{self._describe_pulp_use()}"
            ),
        )

    def get_lifetime(self, element: ConversionTechnology) -> Attribute:
        """Get the JRC-EU-TIMES lifetime of the stage's sub-process."""
        sub_process, process = STAGE_SUB_PROCESS[class_attribute(element, "stage")]
        return self._industry.get_lifetime(
            element,
            {sub_process: process},
            pd.Series({sub_process: 1.0}),
            f"JRC-EU-TIMES lifetime of the paper sub-process '{sub_process}'.",
        )

    @staticmethod
    def get_no_cost(attribute: Attribute) -> Attribute:
        """Set a cost of a paper sector technology to 0."""
        return attribute.set_data(
            default_value=0.0,
            source=AssumptionInformation(
                description=(
                    "Not modeled: the costs of pulp and paper mills are not modeled, "
                    "so the choice between pulp from pulpwood and from recovered "
                    "paper follows their energy demand only, within the pulpwood "
                    "availability and the recycling limit."
                )
            ),
        )

    # ---------- production and pulp ----------

    @instance_cache
    def calculate_production(self, nodes: tuple[str, ...]) -> pd.Series:
        """Paper production (t/h): FAOSTAT."""
        return self._to_t_per_hour(PAPER, nodes)

    def calculate_pulp_production(self, nodes: tuple[str, ...]) -> pd.Series:
        """Pulp production from pulpwood (t/h): FAOSTAT."""
        return self._to_t_per_hour(PULP, nodes)

    @instance_cache
    def calculate_fibre_per_paper(self) -> float:
        """Pulp (from pulpwood or recovered paper) per tonne of paper: the FAOSTAT
        apparent consumption of pulp and recovered paper per paper production,
        summed over the countries of the data, so that stock changes and trade
        mismatches of single countries cancel."""
        fibre = self._consumption(PULP).sum() + self._consumption(RECOVERED_PAPER).sum()
        return float(fibre / self._faostat.get_production(PAPER, DATA_YEAR).sum())

    def calculate_pulp_use(self, nodes: tuple[str, ...]) -> pd.Series:
        """Today's pulp use of the paper production (t/h)."""
        return self.calculate_production(nodes) * self.calculate_fibre_per_paper()

    @instance_cache
    def calculate_wood_pulp_share(self, nodes: tuple[str, ...]) -> pd.Series:
        """Today's share of the pulp use that is made from wood: the FAOSTAT
        apparent consumption of pulp per that of pulp and recovered paper, each
        clipped at 0; the share of all countries of the data where a node consumes
        neither."""
        pulp, recovered = self._consumption(PULP), self._consumption(RECOVERED_PAPER)
        default = float(pulp.sum() / (pulp.sum() + recovered.sum()))
        pulp, recovered = pulp.clip(lower=0.0), recovered.clip(lower=0.0)
        share = pulp / (pulp + recovered).where(pulp + recovered > 0)
        return share.reindex(list(nodes)).fillna(default).rename_axis("node")

    @instance_cache
    def calculate_stage_production(self, nodes: tuple[str, ...]) -> pd.DataFrame:
        """Today's production (t/h) per node (rows) and stage (columns)."""
        use = self.calculate_pulp_use(nodes)
        return pd.DataFrame(
            {
                "pulp": self.calculate_pulp_production(nodes),
                "recycled_pulp": use * (1.0 - self.calculate_wood_pulp_share(nodes)),
                "paper": self.calculate_production(nodes),
            }
        ).rename_axis("node")

    def calculate_pulp_net_export(self, nodes: tuple[str, ...]) -> pd.Series:
        """Today's net pulp export (t/h; negative: net import): the pulp production
        from pulpwood minus the pulp use made from wood. It closes today's pulp
        balance of each node."""
        wood_pulp = self.calculate_pulp_use(nodes) * self.calculate_wood_pulp_share(
            nodes
        )
        return (self.calculate_pulp_production(nodes) - wood_pulp).round(12)

    # ---------- pulpwood ----------

    @instance_cache
    def calculate_wood_per_pulp(self, nodes: tuple[str, ...]) -> pd.Series:
        """Pulpwood (GW per t/h of pulp, LHV of dry wood) per node: the wood of the
        node's chemical and mechanical pulp per pulp production; the mean of all
        countries of the data where a node produces no pulp. Pulp from other fibres
        needs no pulpwood."""
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        wood = pd.Series(0.0, index=pulp.index)
        for item, pulp_yield in PULP_YIELD.items():
            wood_per_pulp = AIR_DRY_CONTENT / pulp_yield * WOOD_LHV_DRY  # GJ/t
            wood = wood.add(
                self._faostat.get_production(item, DATA_YEAR) * wood_per_pulp,
                fill_value=0.0,
            )
        default = float(wood.sum() / pulp.sum())
        intensity = (wood / pulp.where(pulp > 0)).reindex(list(nodes)).fillna(default)
        return (intensity / Constants.SECONDS_PER_HOUR).round(12).rename_axis("node")

    # ---------- energy ----------

    def calculate_energy_intensity(self, stage: str) -> pd.Series:
        """Fuel (above 200 °C), heat and electricity demand (GW per t/h) per tonne
        of product of `stage` from its Rehfeldt et al. (2017) sub-process."""
        sub_process = STAGE_SUB_PROCESS[stage][0]
        data = self._rehfeldt.get_sub_processes(SECTOR)
        return self._industry.calculate_energy_intensity(
            SECTOR,
            cast(float, data.at[sub_process, "fuels_GJ_t"]),
            cast(float, data.at[sub_process, "elec_GJ_t"]),
            pd.Series({sub_process: 1.0}),
        )

    def calculate_conversion_factors(self, stage: str) -> pd.Series:
        """Energy demand (GW per t/h) per input carrier of `stage`; no fuel carriers
        where the stage needs no fuel above 200 °C."""
        energy = self.calculate_energy_intensity(stage)
        fuel_shares = self._industry.calculate_fuel_shares(SECTOR)
        if energy["fuel"] <= 0:
            fuel_shares = fuel_shares.iloc[:0]
        return self._industry.calculate_conversion_factors(SECTOR, energy, fuel_shares)

    @instance_cache
    def calculate_heat_demand(self, nodes: tuple[str, ...]) -> pd.DataFrame:
        """Today's useful heat demand (GW) per node (rows) and band (columns) of the
        paper sector: the production of each stage times its heat per tonne."""
        production = self.calculate_stage_production(nodes)
        demand = pd.DataFrame(0.0, index=production.index, columns=[])
        for stage in STAGE_SUB_PROCESS:
            heat = self._industry.calculate_heat_conversion_factors(
                SECTOR, self.calculate_energy_intensity(stage)
            )
            demand = demand.add(
                pd.DataFrame({band: production[stage] * h for band, h in heat.items()}),
                fill_value=0.0,
            )
        return demand

    # ---------- helpers ----------

    @property
    def _industry(self) -> IndustryProductionData:
        return cast(IndustryProductionData, self.data["industry_production_data"])

    @property
    def _rehfeldt(self) -> Rehfeldt2017:
        return cast(Rehfeldt2017, self.data["rehfeldt2017"])

    @property
    def _faostat(self) -> FAOSTATForestry:
        return cast(FAOSTATForestry, self.data["faostat_forestry"])

    @staticmethod
    def _nodes(element: Carrier | ConversionTechnology) -> tuple[str, ...]:
        return tuple(element.model.config.system.set_nodes)

    @staticmethod
    def _entry(value: float, unit: str) -> dict[str, Any]:
        """A conversion factor entry."""
        return {"default_value": round(float(value), 12), "unit": unit}

    def _source(self, description: str) -> SourceInformation:
        return SourceInformation(description=description, metadata=self.metadata)

    def _consumption(self, item: str) -> pd.Series:
        """FAOSTAT apparent consumption (kt/a) of `item` per node."""
        return self._faostat.get_apparent_consumption(item, DATA_YEAR)

    def _to_t_per_hour(self, item: str, nodes: tuple[str, ...]) -> pd.Series:
        """FAOSTAT production of `item` at the model nodes (0 without data), in
        t/h."""
        production = self._faostat.get_production(item, DATA_YEAR)
        return self._industry.to_t_per_hour(
            self._industry.reindex_nodes(production, nodes)
        ).rename_axis("node")

    def _calculate_mean_wood_per_pulp(self) -> float:
        """Pulpwood (GW per t/h of pulp), weighted by the pulp production of all
        countries of the data."""
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        wood = self.calculate_wood_per_pulp(tuple(pulp.index))
        return float((wood * pulp).sum() / pulp.sum())

    def _describe_pulp_use(self) -> str:
        return (
            "today's pulp use is the paper production times "
            f"{self.calculate_fibre_per_paper():.3f} t of pulp per t of paper; its "
            "share made from wood is that of the FAOSTAT apparent consumption of "
            f"'{PULP}' and '{RECOVERED_PAPER}' in {DATA_YEAR}, the rest is made from "
            "recovered paper"
        )

    def _describe_pulp_balance(self) -> str:
        return (
            f"Today's net pulp export is the FAOSTAT production of '{PULP}' in "
            f"{DATA_YEAR} minus the pulp use made from wood "
            f"({self._describe_pulp_use()}). Pulp is not traded between the nodes: "
            "today's net trade is with the rest of the world."
        )
