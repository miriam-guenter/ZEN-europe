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
    )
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
MATERIAL_CARRIERS = ("pulpwood", "pulp", "black_liquor")
# fuel above 200 °C of the paper machine (gas-fired hoods and infrared dryers). Not
# the JRC-IDEES fuel mix of paper, whose biomass is mostly black liquor and bark
# burned for steam below 200 °C, which the recovery boiler and the industrial heat
# bands supply.
PAPER_FUEL_SHARES = pd.Series({"natural_gas": 1.0})
# FAOSTAT items; "Pulp for paper" is wood pulp without dissolving pulp, plus pulp
# from other fibres
PAPER = "Paper and paperboard"
PULP = "Pulp for paper"
RECOVERED_PAPER = "Recovered paper"
CHEMICAL_PULP = "Chemical wood pulp"
# pulpwood per tonne of air-dry pulp (90 % dry matter): dry wood per dry pulp is
# 1 / yield. Yield of chemical pulp: about 43 % for fully bleached and about 50 % for
# unbleached kraft pulp (Environmental Paper Network, paper calculator; FAO); of
# mechanical pulp 90-98 %, lower for the semi-chemical pulp that FAOSTAT reports with
# it.
PULP_YIELD = {CHEMICAL_PULP: 0.47, "Mechanical and semi-chemical wood pulp": 0.9}
AIR_DRY_CONTENT = 0.9
WOOD_LHV_DRY = (
    19.0  # GJ/t oven-dry wood (Forest Research, UK; NIBIO: 19.1 GJ/t for softwood)
)
# black liquor, bark and recovery boiler of the Energiforsk (2025) reference mills for
# bleached kraft market pulp (Tables 2-1 and 2-2, Appendix D), softwood and birch
# weighted 76/24, the softwood share of the CEPI wood consumption in 2023.
# Black liquor solids per air-dry tonne of chemical pulp (1.77 softwood, 1.47 birch)
# and their higher heating value; the black liquor production of the model countries
# is then within 10 % of Eurostat (R5140, net calorific value) in 2023
BLACK_LIQUOR_SOLIDS = 1.69  # t DS/ADt
BLACK_LIQUOR_HHV = 13.9  # GJ/t DS
# bark and wood waste per wood to the digester (0.098 softwood, 0.134 birch), in
# energy, with the heating value of bark taken as that of wood
BARK_PER_WOOD = 0.11
# recovery boiler with back-pressure turbine, per black liquor (HHV): the net useful
# heat is 9.9-10.1 GJ/t DS (71-73 %); the recovery boiler's share of the
# back-pressure power (91 % and 82 % of 932 and 900 kWh/ADt) is 12-13 %, and the
# process steam after the turbine is the rest, 58-59 %. The condensing power of the
# reference mills is not modeled: excess heat is blown off or used by other
# industries at the node
RECOVERY_BOILER_HEAT = 0.58
RECOVERY_BOILER_ELECTRICITY = 0.125
# net calorific value of black liquor (IPCC 2006, Vol. 2, Table 1.2), to apply the
# IPCC emission factor, given per net calorific value, to the black liquor in HHV
BLACK_LIQUOR_NCV = 11.8  # GJ/t DS
# lignin extraction (LignoBoost): 25 % of the about 0.39 t lignin per ADt in black
# liquor (TAPPI IBBC 2009, 'Lignin extraction from black liquor'); at a lignin HHV of
# 26.5 GJ/t (Valmet, next generation LignoBoost white paper) this is 11 % of the
# black liquor energy (1.69 t DS/ADt at 13.9 GJ/t). The lignin keeps the energy it
# takes out of the black liquor
LIGNIN_MAX_SHARE = 0.11  # of the black liquor energy
LIGNIN_HHV = 26.5  # GJ/t dry lignin (Valmet)
# investment of the 50 kt/a LignoBoost plant at Stora Enso Sunila: 32 M EUR in 2014
LIGNIN_CAPEX = 32e6  # EUR
LIGNIN_CAPEX_CAPACITY = 50e3  # t/a
LIGNIN_CAPEX_YEAR = 2014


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
        """Get the material and energy flows per tonne of product of the element's
        stage. The flows of pulp_production that depend on the node's mix of chemical
        and mechanical pulp (pulpwood, black liquor, bark) are set per node, see
        `add_nodal_flows`; their default values are the production-weighted means."""
        stage = class_attribute(element, "stage")
        entries: list[dict[str, Any]] = []
        if stage == "pulp":
            entries += [
                {carrier: self._entry(self._mean_per_pulp(flow), "GW/(tproduct/h)")}
                for carrier, flow in self._calculate_pulp_flows().items()
            ]
            description = (
                "A tonne of pulp takes pulpwood (yields of "
                f"{', '.join(f'{v:.0%}' for v in PULP_YIELD.values())} for chemical "
                "and mechanical pulp, by the node's mix) and the energy of chemical "
                "pulping. It outputs the black liquor of its chemical pulp "
                f"({BLACK_LIQUOR_SOLIDS} t of dry solids per t at {BLACK_LIQUOR_HHV} "
                f"GJ/t) and bark ({BARK_PER_WOOD:.0%} of the pulpwood) as solid "
                "biomass (Energiforsk 2025, reference mills for bleached kraft market "
                "pulp)."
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
        efficiency = self._industry.reference_boiler_efficiency
        return element.conversion_factor.set_data(
            default_value=entries,
            source=self._source(
                f"{description} The energy intensity is that of the Rehfeldt et al. "
                "(2017) sub-process; the fuel above 200 °C (gas-fired hoods and "
                "infrared dryers of the paper machine) is natural gas, which can be "
                "fossil, biomethane or synthetic methane; the heat below 200 °C is "
                "split into bands with the "
                "Rehfeldt temperature distribution and, for 100-200 °C, with Wolf "
                "(2017), and converted from final energy to useful heat with a "
                f"reference boiler efficiency of {efficiency:.1%}."
            ),
        )

    def add_nodal_flows(
        self, element: ConversionTechnology, attr: Attribute
    ) -> Attribute:
        """Set the pulpwood, black liquor and bark of pulp_production per node in the
        conversion factor `attr`; the other technologies are returned unchanged.

        All carriers are columns of the table: ZEN-garden reads a column per carrier
        and would apply a single column to every carrier."""
        if class_attribute(element, "stage") != "pulp":
            return attr
        nodes = self._nodes(element)
        flows = {
            carrier: self._per_pulp(flow, nodes)
            for carrier, flow in self._calculate_pulp_flows().items()
        }
        index = pd.Index(list(nodes), name="node")
        df = pd.DataFrame(
            {
                carrier: flows[carrier]
                if carrier in flows
                else pd.Series(values["default_value"], index=index)
                for entry in conversion_entries(attr)
                for carrier, values in entry.items()
            }
        ).rename_axis("node")
        return attr.set_data(
            df=df,
            source=self._source(
                "The pulpwood, black liquor and bark per tonne of pulp are given per "
                "node, from the node's mix of chemical and mechanical pulp."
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
                "not traded between the nodes. Pulpwood and pulp imports are at most "
                "today's, so the pulp from recovered paper is at least today's. "
                f"{self._describe_pulp_use()}"
            ),
        )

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

    def get_conversion_factor_recovery_boiler(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the black liquor input and electricity output per heat output of the
        recovery boiler."""
        unit = "GW/GW"
        return element.conversion_factor.set_data(
            default_value=[
                {"black_liquor": self._entry(1.0 / RECOVERY_BOILER_HEAT, unit)},
                {
                    "electricity": self._entry(
                        RECOVERY_BOILER_ELECTRICITY / RECOVERY_BOILER_HEAT, unit
                    )
                },
            ],
            source=self._source(
                "Recovery boiler with back-pressure turbine of the Energiforsk (2025) "
                "reference mills for bleached kraft market pulp: per black liquor "
                f"(HHV), {RECOVERY_BOILER_HEAT:.0%} process heat after the turbine "
                f"and {RECOVERY_BOILER_ELECTRICITY:.1%} back-pressure power. The "
                "condensing power of the reference mills is not modeled."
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

    # ---------- recovery boiler CCS ----------

    def get_retrofit_flow_coupling_factor_recovery_boiler_CCS(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """Get the captured CO2 per heat of the recovery boiler: the CO2 of the black
        liquor times the capture rate, per heat efficiency."""
        ipcc = cast(IPCCEmissionFactors, self.data["ipcc_emission_factors"])
        capture_rate = cast(DEA, self.data["dea"]).get_capture_rate_CCS()
        # tCO2 per MWh of black liquor (NCV) -> per MWh (HHV)
        co2 = ipcc.get_emission_factor("black_liquor") * BLACK_LIQUOR_NCV
        co2 /= BLACK_LIQUOR_HHV
        captured = co2 * capture_rate / RECOVERY_BOILER_HEAT
        return element.retrofit_flow_coupling_factor.set_data(
            default_value=round(captured, 12),
            unit="tCO2/MWh",
            base_technology=element.base_technology_name,
            source=self._source(
                f"The CO2 of black liquor, {co2:.3f} t per MWh (HHV): the IPCC 2006 "
                "emission factor of black liquor (sulphite lyes) at its IPCC net "
                f"calorific value of {BLACK_LIQUOR_NCV} GJ/t, per the higher heating "
                f"value of {BLACK_LIQUOR_HHV} GJ/t; times the DEA capture rate of "
                f"{capture_rate:.0%}, per the heat efficiency of the recovery boiler "
                f"of {RECOVERY_BOILER_HEAT:.0%}."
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
        nodes = self._nodes(element)
        black_liquor = self.calculate_recovery_boiler_heat(nodes) / RECOVERY_BOILER_HEAT
        limit = black_liquor * LIGNIN_MAX_SHARE
        return element.capacity_limit.set_data(
            default_value=0.0,
            unit="GW",
            df=limit.rename("capacity_limit").to_frame(),
            source=self._source(
                f"At most {LIGNIN_MAX_SHARE:.0%} of the energy of today's black "
                "liquor: 25 % of its about 0.39 t lignin per t of pulp (TAPPI IBBC "
                f"2009) at {LIGNIN_HHV} GJ/t (Valmet)."
            ),
        )

    def get_capex_lignin_extraction(self, element: ConversionTechnology) -> Attribute:
        """Get the investment cost of lignin extraction: the LignoBoost plant at
        Stora Enso Sunila."""
        ecb = cast(ECBInflation, self.data["ecb"])
        inflation = ecb.get_inflation_rate(
            base_year=LIGNIN_CAPEX_YEAR, target_year=self.settings.time.price_year
        )
        capacity = LIGNIN_CAPEX_CAPACITY * LIGNIN_HHV / Constants.HOURS_PER_YEAR / 3.6
        capex = LIGNIN_CAPEX * inflation / (capacity * 1000.0)  # EUR/kW
        return element.capex_specific_conversion.set_data(
            default_value=round(capex, 6),
            unit="Euro/kW",
            source=self._source(
                f"The investment of {LIGNIN_CAPEX / 1e6:.0f} M EUR "
                f"({LIGNIN_CAPEX_YEAR}) of the LignoBoost plant at Stora Enso Sunila, "
                f"{LIGNIN_CAPEX_CAPACITY / 1e3:.0f} kt lignin per year, inflated with "
                f"the ECB inflation rate; the capacity is in lignin at {LIGNIN_HHV} "
                "GJ/t. Operating costs are not modeled."
            ),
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
                    "paper follows their energy flows and the pulpwood price only, "
                    "within the pulpwood availability and the recycling limit. "
                    "Recovered paper has no price."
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

    # ---------- pulpwood, black liquor and bark ----------

    def calculate_wood_per_pulp(self, nodes: tuple[str, ...]) -> pd.Series:
        """Pulpwood (GW per t/h of pulp, LHV of dry wood) per node."""
        return self._per_pulp(self._calculate_pulp_flows()["pulpwood"], nodes)

    def calculate_recovery_boiler_heat(self, nodes: tuple[str, ...]) -> pd.Series:
        """Heat (GW) of today's black liquor in the recovery boilers per node."""
        black_liquor = self._calculate_pulp_flows()["black_liquor"]
        heat = self._industry.reindex_nodes(black_liquor, nodes) * RECOVERY_BOILER_HEAT
        gw = 1000.0 / Constants.HOURS_PER_YEAR / Constants.SECONDS_PER_HOUR
        return (heat * gw).rename_axis("node")  # kt/a times GJ/t -> GW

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
        """Energy demand (GW per t/h) per input carrier of `stage`; no fuel carrier
        where the stage needs no fuel above 200 °C. The fuel above 200 °C (hoods
        and infrared dryers of the paper machine) is natural gas."""
        energy = self.calculate_energy_intensity(stage)
        fuel_shares = PAPER_FUEL_SHARES if energy["fuel"] > 0 else PAPER_FUEL_SHARES[:0]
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

    @instance_cache
    def _calculate_pulp_flows(self) -> dict[str, pd.Series]:
        """Today's pulpwood input and black liquor and bark (solid biomass) outputs
        (kt/a of pulp times GJ/t) per country of the data, from the FAOSTAT
        production of chemical and mechanical pulp. Pulp from other fibres needs no
        pulpwood."""
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        wood = pd.Series(0.0, index=pulp.index)
        for item, pulp_yield in PULP_YIELD.items():
            wood_per_pulp = AIR_DRY_CONTENT / pulp_yield * WOOD_LHV_DRY  # GJ/t
            production = self._faostat.get_production(item, DATA_YEAR)
            wood = wood.add(production * wood_per_pulp, fill_value=0.0)
        chemical = self._faostat.get_production(CHEMICAL_PULP, DATA_YEAR)
        black_liquor = (chemical * BLACK_LIQUOR_SOLIDS * BLACK_LIQUOR_HHV).reindex(
            pulp.index, fill_value=0.0
        )
        return {
            "pulpwood": wood,
            "black_liquor": black_liquor,
            "solid_biomass": wood * BARK_PER_WOOD,
        }

    def _per_pulp(self, flow: pd.Series, nodes: tuple[str, ...]) -> pd.Series:
        """A flow (kt/a times GJ/t) per pulp production, in GW per t/h, per node;
        the mean of all countries of the data where a node produces no pulp."""
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        intensity = (flow / pulp.where(pulp > 0)).reindex(list(nodes))
        intensity = intensity.fillna(float(flow.sum() / pulp.sum()))  # GJ/t
        return (intensity / Constants.SECONDS_PER_HOUR).round(12).rename_axis("node")

    def _mean_per_pulp(self, flow: pd.Series) -> float:
        """A flow (kt/a times GJ/t) per pulp production of all countries of the
        data, in GW per t/h."""
        pulp = self._faostat.get_production(PULP, DATA_YEAR)
        return float(flow.sum() / pulp.sum() / Constants.SECONDS_PER_HOUR)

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
