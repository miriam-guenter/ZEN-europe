"""Data of the paper sector: pulp from pulpwood or recovered paper, paper from pulp,
and the black liquor of chemical pulp (recovery boiler, its CCS, lignin).

Pulp_production follows the node's mix of chemical and mechanical pulp: all its flows
come from one table per tonne of pulp, see `calculate_pulp_flows`. The literature
values are in `paper_parameters.py`."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import Attribute, DatasetCollection
from zen_creator.datasets.datasets.metadata import (
    AssumptionInformation,
    SourceInformation,
)

from zen_europe.datasets.dataset_collections.edges import Edges
from zen_europe.datasets.dataset_collections.industry_production_data import (
    DATA_YEAR,
    IndustryProductionData,
)
from zen_europe.datasets.dataset_collections.paper_parameters import PARAMETERS
from zen_europe.datasets.datasets.carrier.faostat_forestry import FAOSTATForestry
from zen_europe.datasets.datasets.carrier.ipcc_emission_factors import (
    IPCCEmissionFactors,
)
from zen_europe.datasets.datasets.carrier.rehfeldt2017 import Rehfeldt2017
from zen_europe.datasets.datasets.financial.dea import DEA
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    class_attribute,
    conversion_entries,
    format_capacity_existing,
    instance_cache,
)

if TYPE_CHECKING:
    from zen_creator import (
        Carrier,
        ConversionTechnology,
        Dataset,
        RetrofittingTechnology,
        TransportTechnology,
    )
    from zen_creator.utils.settings import Settings

SECTOR = "paper"
# the Rehfeldt et al. (2017) sub-process and its JRC-EU-TIMES process of each
# technology, by its class attribute `stage`
STAGE_SUB_PROCESS = {
    "pulp": ("chemical_pulp", "IPPPUPCHE01"),  # pulp_production
    "recycled_pulp": ("recovered_fibres", "IPPLOWQUA01"),  # pulp_production_recycled
    "paper": ("paper", "IPPHIGQUA01"),  # paper_production, the paper machine
}
# material inputs; they are no energy input for the waste heat
MATERIAL_CARRIERS = ("pulpwood", "pulp", "black_liquor")
# FAOSTAT items; "Pulp for paper" is wood pulp without dissolving pulp, plus pulp
# from other fibres
PAPER = "Paper and paperboard"
PULP = "Pulp for paper"
RECOVERED_PAPER = "Recovered paper"
CHEMICAL_PULP = "Chemical wood pulp"
MECHANICAL_PULP = "Mechanical and semi-chemical wood pulp"
PULP_TYPES = (CHEMICAL_PULP, MECHANICAL_PULP)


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
            "ipcc_emission_factors": IPCCEmissionFactors(self.source_path),
            "dea": DEA(self.source_path),
            "ecb": ECBInflation(source_path=self.source_path),
            "edges": Edges(self.source_path),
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
        pulpwood = self.calculate_pulp_flows(nodes)["pulpwood"]
        supply = self.calculate_pulp_production(nodes) * pulpwood
        return element.availability_import.set_data(
            default_value=0.0,
            unit="GW",
            df=supply.rename("availability_import"),
            source=self._source(
                "The pulpwood is at most today's pulpwood use: the FAOSTAT production "
                f"of '{PULP}' in {DATA_YEAR} times the pulpwood per tonne of pulp. "
                "It is wood for material use, so it comes on top of the ENSPRESO "
                "potentials for energy: only pulp_production uses it directly, and "
                "what it does not use goes to the woody and solid biomass pools."
            ),
        )

    # ---------- pulp and paper technologies ----------

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Get the material and energy flows per tonne of product of the element's
        stage. The flows of pulp_production are the means of all countries of the
        data; `add_nodal_flows` sets them per node."""
        stage = class_attribute(element, "stage")
        if stage == "pulp":
            entries = [
                {str(carrier): self._entry(value, "GW/(tproduct/h)")}
                for carrier, value in self.calculate_mean_pulp_flows().items()
            ]
            p = PARAMETERS
            description = (
                "A tonne of pulp takes pulpwood (yields of "
                f"{p.chemical_pulp_yield:.0%} and {p.mechanical_pulp_yield:.0%} for "
                "chemical and mechanical pulp) and energy, both by the node's mix of "
                "chemical and mechanical pulp: the energy of chemical pulping "
                "(Rehfeldt et al. 2017) and, for mechanical pulp, "
                f"{p.mechanical_pulp_electricity} GJ/t of refiner electricity and no "
                "process heat (Kerekes and Sandberg 2025). It outputs the black "
                f"liquor of its chemical pulp ({p.black_liquor_solids} t of dry "
                f"solids per t at {p.black_liquor_hhv} GJ/t) and bark "
                f"({p.bark_per_wood:.0%} of the pulpwood) as solid biomass "
                "(Energiforsk 2025, reference mills for bleached kraft market pulp)."
            )
        elif stage == "paper":
            fibre = self.calculate_fibre_per_paper()
            entries = [
                {"pulp": self._entry(fibre, "tproduct/tproduct")},
                *self._energy_entries(stage),
            ]
            description = (
                f"A tonne of paper takes {fibre:.3f} t of pulp, the FAOSTAT apparent "
                "consumption of pulp and recovered paper per paper production in "
                f"{DATA_YEAR}, and the energy of the paper machine."
            )
        else:
            entries = self._energy_entries(stage)
            description = (
                "A tonne of pulp takes the energy of processing recovered fibre; the "
                "recovered paper is not a carrier, see capacity_limit."
            )
        self._check_carriers(element, entries)
        efficiency = self._industry.reference_boiler_efficiency
        return element.conversion_factor.set_data(
            default_value=entries,
            source=self._source(
                f"{description} The energy intensity is that of the Rehfeldt et al. "
                "(2017) sub-process; the fuel above 200 °C (gas-fired hoods and "
                "infrared dryers of the paper machine) is natural gas, which can be "
                "fossil, biomethane or synthetic methane; the heat below 200 °C is "
                "split into bands with the Rehfeldt temperature distribution and, for "
                "100-200 °C, with Wolf (2017), and converted from final energy to "
                f"useful heat with a reference boiler efficiency of {efficiency:.1%}."
            ),
        )

    def add_nodal_flows(
        self, element: ConversionTechnology, attr: Attribute
    ) -> Attribute:
        """Set the flows of pulp_production per node in the conversion factor
        `attr`, with its waste heat in proportion to its energy input; the other
        technologies are returned unchanged.

        All carriers are columns of the table: ZEN-garden reads a column per carrier
        and would apply a single column to every carrier."""
        if class_attribute(element, "stage") != "pulp":
            return attr
        flows = self.calculate_pulp_flows(self._nodes(element))
        defaults = {
            carrier: values["default_value"]
            for entry in conversion_entries(attr)
            for carrier, values in entry.items()
        }
        energy = self._energy_carriers(flows.columns)
        ratio = flows[energy].sum(axis=1) / sum(defaults[c] for c in energy)
        columns = {}
        for carrier, default in defaults.items():
            if carrier in flows:
                columns[carrier] = flows[carrier]
            elif carrier in self.settings.operation.waste_heat_carriers:
                columns[carrier] = (default * ratio).round(12)
            else:
                columns[carrier] = pd.Series(default, index=flows.index)
        return attr.set_data(
            df=pd.DataFrame(columns).rename_axis("node"),
            source=self._source(
                "The pulpwood, energy, black liquor and bark per tonne of pulp are "
                "given per node, from the node's mix of chemical and mechanical pulp; "
                "the waste heat is in proportion to the energy input."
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

    def get_lifetime(
        self, element: ConversionTechnology, stage: str | None = None
    ) -> Attribute:
        """Get the JRC-EU-TIMES lifetime of the sub-process of `stage`, by default
        the element's stage."""
        stage = stage or class_attribute(element, "stage")
        sub_process, process = STAGE_SUB_PROCESS[cast(str, stage)]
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
                    "paper follows their energy flows and the prices of pulpwood and "
                    "recovered paper only, within the pulpwood availability and the "
                    "recycling limit."
                )
            ),
        )

    def get_capacity_limit_pulp(self, element: ConversionTechnology) -> Attribute:
        """Limit the pulp from pulpwood to today's production of the node."""
        production = self.calculate_stage_production(self._nodes(element))["pulp"]
        return element.capacity_limit.set_data(
            default_value=0.0,
            unit="tproduct/h",
            df=production.rename("capacity_limit").to_frame(),
            source=self._source(
                "The pulp from pulpwood is at most today's production of the node "
                f"(FAOSTAT production of '{PULP}' in {DATA_YEAR}). Without it, nodes "
                "whose pulp needs no pulpwood (pulp from other fibres only) could "
                "make any amount of pulp at no cost and free the pulpwood of the "
                "other nodes. With the limit, the paper and pulp demand fixed and "
                "the pulp imports at most today's, the pulpwood that pulp_production "
                "does not use is the pulpwood saved by more recycling than today."
            ),
        )

    # ---------- recycling ----------

    def get_capacity_limit_recycled_pulp(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Limit the pulp from recovered paper by the recovered paper of the node and
        by the fibre quality; today's pulp from recovered paper where higher."""
        nodes = self._nodes(element)
        operation = self.settings.operation
        today = self.calculate_stage_production(nodes)["recycled_pulp"]
        quality = self.calculate_pulp_use(nodes) * operation.max_recycled_paper_share
        limit = self.calculate_recovered_paper_potential(nodes).clip(upper=quality)
        limit = limit.clip(lower=today)
        return element.capacity_limit.set_data(
            default_value=0.0,
            unit="tproduct/h",
            df=limit.rename("capacity_limit").to_frame(),
            source=self._source(
                "The pulp from recovered paper (a tonne per tonne of recovered paper) "
                "is at most the recovered paper of the node: the maximum collection "
                f"rate of {operation.max_paper_collection_rate:.0%} (setting "
                "operation.max_paper_collection_rate) of the node's paper "
                f"consumption (FAOSTAT apparent consumption of '{PAPER}' in "
                f"{DATA_YEAR}), or today's collection (FAOSTAT production of "
                f"'{RECOVERED_PAPER}') where higher. It is also at most the maximum "
                f"share of {operation.max_recycled_paper_share:.0%} of today's pulp "
                "use for the fibre quality (setting "
                "operation.max_recycled_paper_share). Where today's pulp from "
                "recovered paper is higher, today's is the limit. Recovered paper is "
                "not traded between the nodes. Pulpwood and pulp imports from the "
                "rest of the world are at most today's, so the pulp from recovered "
                "paper of all nodes together is at least today's. "
                f"{self._describe_pulp_use()}"
            ),
        )

    def get_opex_specific_variable_recycled_pulp(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the variable cost of the pulp from recovered paper: the price of the
        recovered paper, a tonne per tonne of pulp."""
        p = PARAMETERS
        price = p.recovered_paper_price * self._inflation(p.recovered_paper_price_year)
        return element.opex_specific_variable.set_data(
            default_value=round(price, 6),
            unit="Euro/tproduct",
            source=self._source(
                "The price of recovered paper: the Eurostat secondary material price "
                "indicator of paper and cardboard (cei_srm040), "
                f"{p.recovered_paper_price:.0f} EUR/t in "
                f"{p.recovered_paper_price_year}, the unit value of its international "
                "trade (COMEXT), inflated with the ECB inflation rate. A tonne of "
                "recovered paper makes a tonne of pulp. The other costs of the mill "
                "are not modeled."
            ),
        )

    # ---------- pulp trade ----------

    def get_opex_specific_variable_pulp_transport(
        self, element: TransportTechnology
    ) -> Attribute:
        """Get the freight cost of pulp per edge: the cost per tonne-km times the
        distance of the edge."""
        p = PARAMETERS
        cost = p.pulp_transport_cost * self._inflation(p.pulp_transport_cost_year)
        distance = cast(Edges, self.data["edges"]).calculate_distances(element)
        freight = (distance * cost).round(6).rename("opex_specific_variable")
        return element.opex_specific_variable.set_data(
            default_value=round(float(freight.mean()), 6),
            unit="Euro/tproduct",
            df=freight,
            source=self._source(
                f"Freight cost of pulp: {p.pulp_transport_cost} EUR per t and km "
                f"({p.pulp_transport_cost_year}, inflated with the ECB inflation "
                "rate) times the straight-line distance between the node centroids "
                "of the edge, as ZEN-garden computes it. The cost is an assumption, "
                "about a mix of short sea shipping and rail; the actual routes are "
                "longer than the straight line. The default value is the mean of the "
                "edges."
            ),
        )

    # ---------- recovery boiler ----------

    def get_conversion_factor_recovery_boiler(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the black liquor input and electricity output per heat output of the
        recovery boiler."""
        heat = PARAMETERS.recovery_boiler_heat
        electricity = PARAMETERS.recovery_boiler_electricity
        return element.conversion_factor.set_data(
            default_value=[
                {"black_liquor": self._entry(1.0 / heat, "GW/GW")},
                {"electricity": self._entry(electricity / heat, "GW/GW")},
            ],
            source=self._source(
                "Recovery boiler with back-pressure turbine of the Energiforsk (2025) "
                "reference mills for bleached kraft market pulp: per black liquor "
                f"(HHV), {heat:.0%} process heat after the turbine and "
                f"{electricity:.1%} back-pressure power. The condensing power of the "
                "reference mills is not modeled."
            ),
        )

    def get_capacity_existing_recovery_boiler(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the existing recovery boilers: the heat of today's black liquor."""
        heat = self.calculate_recovery_boiler_heat(self._nodes(element))
        data = heat.to_frame(element.settings.time.reference_year - 1)
        capacity_addition = calculate_capacity_addition_from_cumulative(data, element)
        return element.capacity_existing.set_data(
            default_value=0.0,
            unit="GW",
            df=format_capacity_existing(capacity_addition),
            source=self._source(
                "The existing capacity is the heat of today's black liquor: the "
                f"FAOSTAT production of '{CHEMICAL_PULP}' in {DATA_YEAR} times the "
                "black liquor per tonne, times the heat efficiency. It is assumed to "
                "be built evenly over the lifetime of the technology."
            ),
        )

    def get_retrofit_flow_coupling_factor_recovery_boiler_CCS(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """Get the captured CO2 per heat of the recovery boiler: the CO2 of the black
        liquor times the capture rate, per heat efficiency."""
        p = PARAMETERS
        ipcc = cast(IPCCEmissionFactors, self.data["ipcc_emission_factors"])
        capture_rate = cast(DEA, self.data["dea"]).get_capture_rate_CCS()
        # tCO2 per MWh of black liquor (NCV) -> per MWh (HHV)
        co2 = ipcc.get_emission_factor("black_liquor") * p.black_liquor_ncv
        co2 /= p.black_liquor_hhv
        captured = co2 * capture_rate / p.recovery_boiler_heat
        return element.retrofit_flow_coupling_factor.set_data(
            default_value=round(captured, 12),
            unit="tCO2/MWh",
            base_technology=element.base_technology_name,
            source=self._source(
                f"The CO2 of black liquor, {co2:.3f} t per MWh (HHV): the IPCC 2006 "
                "emission factor of black liquor (sulphite lyes) at its IPCC net "
                f"calorific value of {p.black_liquor_ncv} GJ/t, per the higher heating "
                f"value of {p.black_liquor_hhv} GJ/t; times the DEA capture rate of "
                f"{capture_rate:.0%}, per the heat efficiency of the recovery boiler "
                f"of {p.recovery_boiler_heat:.0%}."
            ),
        )

    def get_conversion_factor_recovery_boiler_CCS(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """Get the heat and electricity per captured CO2 of the DEA capture unit of a
        biomass CHP plant."""
        return element.conversion_factor.set_data(
            default_value=cast(
                DEA, self.data["dea"]
            ).get_conversion_factor_biomass_CCS(),
            source=self._source(
                "The DEA post-combustion capture retrofit of a 100 MW(th) WtE or "
                "biomass CHP plant, as for biomass_plant_CCS: the heat demand is "
                "supplied at 100-150 °C and output as recoverable waste heat."
            ),
        )

    # ---------- lignin extraction ----------

    def get_conversion_factor_lignin_extraction(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the black liquor per lignin: the lignin keeps the energy it takes out
        of the black liquor."""
        return element.conversion_factor.set_data(
            default_value=[{"black_liquor": self._entry(1.0, "GW/GW")}],
            source=self._source(
                "The lignin, sold as solid biomass, keeps the energy it takes out of "
                "the black liquor. The chemicals (CO2, sulfuric acid), the "
                "electricity and the drying heat of the extraction are not modeled."
            ),
        )

    def get_capacity_limit_lignin_extraction(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Limit the lignin to the share of today's black liquor that can be
        extracted."""
        share = PARAMETERS.lignin_max_share
        limit = self.calculate_black_liquor(self._nodes(element)) * share
        return element.capacity_limit.set_data(
            default_value=0.0,
            unit="GW",
            df=limit.rename("capacity_limit").to_frame(),
            source=self._source(
                f"At most {share:.0%} of the energy of today's black liquor: 25 % of "
                "its about 0.39 t lignin per t of pulp (TAPPI IBBC 2009) at "
                f"{PARAMETERS.lignin_hhv} GJ/t (Valmet)."
            ),
        )

    def get_capex_lignin_extraction(self, element: ConversionTechnology) -> Attribute:
        """Get the investment cost of lignin extraction: the LignoBoost plant at
        Stora Enso Sunila."""
        p = PARAMETERS
        capacity = p.lignin_capex_capacity * p.lignin_hhv / Constants.HOURS_PER_YEAR
        capacity /= 3.6  # MW of lignin
        capex = p.lignin_capex * self._inflation(p.lignin_capex_year)
        capex /= capacity * 1000.0  # EUR/kW
        return element.capex_specific_conversion.set_data(
            default_value=round(capex, 6),
            unit="Euro/kW",
            source=self._source(
                f"The investment of {p.lignin_capex / 1e6:.0f} M EUR "
                f"({p.lignin_capex_year}) of the LignoBoost plant at Stora Enso "
                f"Sunila, {p.lignin_capex_capacity / 1e3:.0f} kt lignin per year, "
                "inflated with the ECB inflation rate; the capacity is in lignin at "
                f"{p.lignin_hhv} GJ/t. Operating costs are not modeled."
            ),
        )

    # ---------- production and pulp balance ----------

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

    def calculate_recovered_paper_potential(self, nodes: tuple[str, ...]) -> pd.Series:
        """Recovered paper (t/h) of a node: the maximum collection rate of its paper
        consumption, or today's collection where higher."""
        rate = self.settings.operation.max_paper_collection_rate
        consumption = self._consumption(PAPER).clip(lower=0.0)
        consumption = self._industry.to_t_per_hour(
            self._industry.reindex_nodes(consumption, nodes)
        )
        collection = self._to_t_per_hour(RECOVERED_PAPER, nodes)
        return (consumption * rate).clip(lower=collection).rename_axis("node")

    # ---------- flows of pulp_production ----------

    @instance_cache
    def calculate_pulp_flows(self, nodes: tuple[str, ...]) -> pd.DataFrame:
        """Flows of pulp_production (GW per t/h of pulp) per node (rows) and carrier
        (columns): pulpwood and energy in, black liquor and bark (solid_biomass)
        out, by the node's mix of chemical and mechanical pulp. Nodes without pulp
        production get the mean of all countries of the data."""
        totals = self._calculate_pulp_flow_totals()
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        per_tonne = totals.div(pulp.where(pulp > 0), axis=0).reindex(list(nodes))
        per_tonne = per_tonne.fillna(totals.sum() / pulp.sum())
        return (per_tonne / Constants.SECONDS_PER_HOUR).round(12).rename_axis("node")

    def calculate_mean_pulp_flows(self) -> pd.Series:
        """Flows of pulp_production (GW per t/h of pulp) of all countries of the
        data."""
        totals = self._calculate_pulp_flow_totals()
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        return totals.sum() / pulp.sum() / Constants.SECONDS_PER_HOUR

    def calculate_black_liquor(self, nodes: tuple[str, ...]) -> pd.Series:
        """Today's black liquor (GW, HHV) per node."""
        black_liquor = self.calculate_pulp_flows(nodes)["black_liquor"]
        return (self.calculate_pulp_production(nodes) * black_liquor).rename_axis(
            "node"
        )

    def calculate_recovery_boiler_heat(self, nodes: tuple[str, ...]) -> pd.Series:
        """Heat (GW) of today's black liquor in the recovery boilers per node."""
        return self.calculate_black_liquor(nodes) * PARAMETERS.recovery_boiler_heat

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
        """Energy demand (GW per t/h) per input carrier of `stage`.

        The fuel above 200 °C (hoods and infrared dryers of the paper machine) is
        natural gas, not the JRC-IDEES fuel mix of paper: its biomass is mostly black
        liquor and bark burned for steam below 200 °C, which the recovery boiler and
        the industrial heat bands supply."""
        energy = self.calculate_energy_intensity(stage)
        fuel_shares = pd.Series(
            {"natural_gas": 1.0} if energy["fuel"] > 0 else {}, dtype=float
        )
        return self._industry.calculate_conversion_factors(SECTOR, energy, fuel_shares)

    @instance_cache
    def calculate_heat_demand(self, nodes: tuple[str, ...]) -> pd.DataFrame:
        """Today's useful heat demand (GW) per node (rows) and band (columns) of the
        paper sector: the production of each stage times its heat per tonne; for
        pulp_production, by the node's mix of chemical and mechanical pulp."""
        production = self.calculate_stage_production(nodes)
        pulp_flows = self.calculate_pulp_flows(nodes)
        prefix = "heat_industry_"
        demand = pd.DataFrame(0.0, index=production.index, columns=[])
        for stage in STAGE_SUB_PROCESS:
            heat: dict[str, Any]
            if stage == "pulp":
                heat = {
                    str(carrier).removeprefix(prefix): pulp_flows[carrier]
                    for carrier in pulp_flows
                    if str(carrier).startswith(prefix)
                }
            else:
                heat = dict(
                    self._industry.calculate_heat_conversion_factors(
                        SECTOR, self.calculate_energy_intensity(stage)
                    )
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

    def _energy_entries(self, stage: str) -> list[dict[str, Any]]:
        """The conversion factor entries of the energy demand of `stage`."""
        return [
            {str(carrier): self._entry(value, "GW/(tproduct/h)")}
            for carrier, value in self.calculate_conversion_factors(stage).items()
        ]

    @staticmethod
    def _energy_carriers(carriers: pd.Index) -> list[str]:
        """The energy inputs among the carriers of pulp_production: all but
        pulpwood, black liquor and bark."""
        residues = (*MATERIAL_CARRIERS, "solid_biomass")
        return [str(carrier) for carrier in carriers if carrier not in residues]

    def _check_carriers(
        self, element: ConversionTechnology, entries: list[dict[str, Any]]
    ) -> None:
        """Raise if the carriers of the conversion factor `entries` differ from the
        carriers declared in the element (without its reference carrier and waste
        heat)."""
        carriers = sorted(str(carrier) for entry in entries for carrier in entry)
        declared = sorted(
            {
                *cast(list[str], element.input_carrier.default_value),
                *cast(list[str], element.output_carrier.default_value),
            }
            - {
                *cast(list[str], element.reference_carrier.default_value),
                *self.settings.operation.waste_heat_carriers,
            }
        )
        if declared != carriers:
            raise ValueError(
                f"The carriers of {element.name} {declared} differ from the carriers "
                f"of its data {carriers}."
            )

    def _inflation(self, base_year: int) -> float:
        """ECB inflation from `base_year` to the price year."""
        return cast(ECBInflation, self.data["ecb"]).get_inflation_rate(
            base_year=base_year, target_year=self.settings.time.price_year
        )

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

    @instance_cache
    def _calculate_pulp_flow_totals(self) -> pd.DataFrame:
        """Today's flows of pulp_production (kt/a of pulp times GJ/t) per country of
        the data (rows) and carrier (columns), from the FAOSTAT production of
        chemical and mechanical pulp. The pulp from other fibres needs no pulpwood
        and makes no black liquor; it takes the energy of the country's wood pulp."""
        production = pd.DataFrame(
            {
                item: self._faostat.get_production(item, DATA_YEAR)
                for item in (PULP, *PULP_TYPES)
            }
        ).fillna(0.0)
        totals = production[list(PULP_TYPES)] @ self._calculate_flows_per_pulp_type()
        # energy per tonne of wood pulp, applied to all pulp; that of all countries
        # where a country makes no wood pulp
        energy = self._energy_carriers(totals.columns)
        wood_pulp = production[list(PULP_TYPES)].sum(axis=1)
        per_wood_pulp = totals[energy].div(wood_pulp.where(wood_pulp > 0), axis=0)
        per_wood_pulp = per_wood_pulp.fillna(totals[energy].sum() / wood_pulp.sum())
        totals[energy] = per_wood_pulp.mul(production[PULP], axis=0)
        return totals

    def _calculate_flows_per_pulp_type(self) -> pd.DataFrame:
        """Flows (GJ/t) per tonne of chemical and mechanical pulp (rows) per carrier
        (columns): pulpwood and energy in, black liquor and bark out."""
        p = PARAMETERS
        wood_yield = {
            CHEMICAL_PULP: p.chemical_pulp_yield,
            MECHANICAL_PULP: p.mechanical_pulp_yield,
        }
        energy = {
            CHEMICAL_PULP: dict(
                self.calculate_conversion_factors("pulp") * Constants.SECONDS_PER_HOUR
            ),
            MECHANICAL_PULP: {"electricity": p.mechanical_pulp_electricity},
        }
        black_liquor = {
            CHEMICAL_PULP: p.black_liquor_solids * p.black_liquor_hhv,
            MECHANICAL_PULP: 0.0,
        }
        flows = {}
        for item in PULP_TYPES:
            wood = p.air_dry_content / wood_yield[item] * p.wood_lhv_dry
            flows[item] = {
                "pulpwood": wood,
                **energy[item],
                "black_liquor": black_liquor[item],
                "solid_biomass": wood * p.bark_per_wood,
            }
        return pd.DataFrame.from_dict(flows, orient="index").fillna(0.0)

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
            f"({self._describe_pulp_use()}). This net trade is with the rest of the "
            "world; between the nodes, pulp_transport trades pulp."
        )
