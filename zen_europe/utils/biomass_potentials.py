"""Biomass potentials of the scenarios S1-S4 and of the waste oils and imported pellets.

    potential = T x f_sus x f_use      per country, year, ENSPRESO code and group
              + imports                Concawe import potentials x scenario factor

T is the technical potential: the ENSPRESO ENS_High potential with the documented competing use
added back, divided by the documented harvest ratio for straw and prunings. Used cooking oil (UCO,
Concawe) and animal fats (EFPRA) are not in ENSPRESO and get their own technical potential. The
factors f_sus (sustainable share) and f_use (share left for energy) are EU-uniform and set per
scenario in the workbook ``biomass_scenarios.xlsx`` (data/raw_data/02-carrier/biomass), where every
value has its source.

Scenarios in the result:

- ``default``: only what ENSPRESO does not cover (UCO, animal fats, imports), at the technical
  potential and with the default import rule. The other feedstocks take their default from
  ENSPRESO (ENS_Med) and Mopo directly.
- every scenario on sheet 'Factors' (S1-S4): all codes.
- ``TECH``: the technical potential, without imports.

This module only needs pandas, so the thesis scripts can use it outside the model as well.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

YEARS: list[int] = [2020, 2030, 2040, 2050]
FACTOR_YEARS: list[int] = [2020, 2030, 2050]  # given in the workbook; 2040 is interpolated
DEFAULT, TECH = "default", "TECH"
UCO, ANIMAL_FATS, IMPORTS = "uco", "animal_fats", "imports"  # groups outside ENSPRESO
EU27: list[str] = [
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
]
# regions that totals of the sources refer to (see distribute)
REGIONS: dict[str, list[str]] = {"EU27": EU27, "EU27+UK": EU27 + ["UK"]}
KEY = ["NUTS0", "Year"]
COLUMNS = ["Scenario", "NUTS0", "Year", "Energy Commodity", "group", "carrier", "technical", "Value"]


def interpolate(values: dict[int, float]) -> pd.Series:
    """Values of FACTOR_YEARS -> series over YEARS (linear in between)."""
    series = pd.Series({y: float(values[y]) for y in FACTOR_YEARS}).reindex(YEARS)
    return series.interpolate(method="index")


# ---------------------------------------------------------------------- inputs
class BiomassScenarioInputs:
    """Content of the workbook biomass_scenarios.xlsx, as long tables."""

    def __init__(self, path: Path | str):
        def sheet(name: str) -> pd.DataFrame:
            return pd.read_excel(path, sheet_name=name, header=3)

        factors = sheet("Factors").dropna(subset=["group"])
        self.labels: dict[str, str] = dict(zip(factors["group"], factors["Category"]))
        self.scenarios: list[str] = [
            str(c).removesuffix(" source") for c in factors.columns if str(c).endswith(" source")
        ]
        #: Scenario, group, Year, factor (= f_sus x f_use)
        self.factors = self._factors(factors)

        #: energy_commodity, group, carrier, cu_ref_<year>, r_ref_<year>
        self.groups = sheet("Groups").dropna(subset=["energy_commodity"])
        self.groups["energy_commodity"] = self.groups["energy_commodity"].astype(str)
        missing = set(self.groups["group"]) - set(factors["group"])
        if missing:
            raise ValueError(f"Groups without factors on sheet 'Factors': {sorted(missing)}")
        #: energy_commodity, NUTS0, Year, group, share (codes that contain several groups)
        self.split = sheet("Code split").dropna(subset=["energy_commodity"])
        self.split["energy_commodity"] = self.split["energy_commodity"].astype(str)
        self.constants: dict = sheet("Constants").dropna(subset=["id"]).set_index("id")["value"].to_dict()
        #: kt UCO per country, columns 'kt 2030', 'kt 2050'
        self.uco_kt = sheet("UCO").dropna(subset=["NUTS0"]).set_index("NUTS0")[["kt 2030", "kt 2050"]].astype(float)
        #: one row per import stream (code, ZEN carrier, Mtoe <year>, distribution key, region)
        self.imports = sheet("Imports").dropna(subset=["stream"]).set_index("stream")
        #: Scenario, stream, basis, Year, factor
        self.import_rules = self._import_rules(sheet("Import scenarios").dropna(subset=["scenario"]))

    def _factors(self, factors: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for scenario in self.scenarios:
            for group, g in factors.groupby("group", sort=False):
                if sorted(g["factor"]) != ["f_sus", "f_use"]:
                    raise ValueError(f"Sheet 'Factors': group '{group}' needs one f_sus and one f_use row.")
                product = pd.Series(1.0, index=YEARS)
                for _, row in g.iterrows():
                    values = {y: pd.to_numeric(row[f"{scenario} {y}"], errors="coerce") for y in FACTOR_YEARS}
                    if any(pd.isna(v) or v < 0 for v in values.values()):
                        raise ValueError(f"Sheet 'Factors': {group}/{row['factor']}/{scenario} needs numbers >= 0.")
                    product *= interpolate(values)
                rows += [(scenario, group, y, f) for y, f in product.items()]
        return pd.DataFrame(rows, columns=["Scenario", "group", "Year", "factor"])

    def _import_rules(self, rules: pd.DataFrame) -> pd.DataFrame:
        rules.columns = [str(c) for c in rules.columns]
        out = []
        for _, row in rules.iterrows():
            if row["stream"] not in self.imports.index:
                raise ValueError(f"Sheet 'Import scenarios': unknown stream '{row['stream']}'.")
            basis = str(row["basis"]).strip().removesuffix(".0")
            if basis not in ("year", "2020"):
                raise ValueError(f"Sheet 'Import scenarios': basis must be 'year' or '2020', not '{basis}'.")
            factor = interpolate({y: row[str(y)] for y in FACTOR_YEARS})
            out += [(str(row["scenario"]), row["stream"], basis, y, f) for y, f in factor.items()]
        out = pd.DataFrame(out, columns=["Scenario", "stream", "basis", "Year", "factor"])
        for scenario in [DEFAULT, *self.scenarios]:
            missing = set(self.imports.index) - set(out.loc[out["Scenario"] == scenario, "stream"])
            if missing:
                raise ValueError(f"Sheet 'Import scenarios': no rule for '{scenario}' / {sorted(missing)}.")
        return out


# ---------------------------------------------------------------------- building blocks
def _grid(countries: list[str]) -> pd.MultiIndex:
    return pd.MultiIndex.from_product([countries, YEARS], names=KEY)


def distribute(total: pd.Series, key: pd.Series, region: str) -> pd.Series:
    """Distribute a regional total (per Year) to countries in proportion to `key` (per NUTS0, Year).

    The total refers to the countries of `region`; countries outside the region get the same
    intensity (total / key of the region) on top.
    """
    in_region = key.index.get_level_values("NUTS0").isin(REGIONS[region])
    key_region = key[in_region].groupby(level="Year").sum()
    intensity = (total / key_region).reindex(key.index.get_level_values("Year")).values
    return (key * intensity).fillna(0.0)


def technical_potential(enspreso: pd.DataFrame, mopo: pd.DataFrame, inp: BiomassScenarioInputs) -> pd.DataFrame:
    """Technical potential T [PJ/a] per country, year, code and group (sheet 'Groups').

    :param enspreso: ENSPRESO NUTS0 potentials (Year, Scenario, NUTS0, Energy Commodity, Value).
    :param mopo: Mopo potentials in the same layout (biowaste, code 5112).
    :return: columns NUTS0, Year, Energy Commodity, group, carrier, technical.
    """
    countries = sorted(enspreso["NUTS0"].dropna().unique())
    data = pd.concat([enspreso, mopo], ignore_index=True)
    data["Energy Commodity"] = data["Energy Commodity"].astype(str)
    data["Value"] = pd.to_numeric(data["Value"], errors="coerce").fillna(0.0)
    high = (data[(data["Scenario"] == "ENS_High") & data["Year"].isin(YEARS) & data["NUTS0"].isin(countries)]
            .groupby([*KEY, "Energy Commodity"])["Value"].sum().rename("ens_high"))

    groups = inp.groups.rename(columns={"energy_commodity": "Energy Commodity"})
    ens_groups = groups[~groups["group"].isin([UCO, ANIMAL_FATS])]
    t = ens_groups[["Energy Commodity", "group", "carrier"]].merge(
        _grid(countries).to_frame(index=False), how="cross")
    t = t.join(high, on=[*KEY, "Energy Commodity"]).fillna({"ens_high": 0.0})
    # share of the group in codes that contain several groups (MINBIOAGRW1); 1 otherwise
    split = inp.split.rename(columns={"energy_commodity": "Energy Commodity"})
    t = t.merge(split[["Energy Commodity", "group", *KEY, "share"]], how="left",
                on=["Energy Commodity", "group", *KEY])
    is_split = t["Energy Commodity"].isin(split["Energy Commodity"])
    t["share"] = t["share"].fillna(0.0).where(is_split, 1.0)
    # documented ENS_High competing use and harvest ratio, per year
    for prefix, default in (("cu_ref", 0.0), ("r_ref", 1.0)):
        ref = ens_groups.melt(id_vars=["Energy Commodity", "group"],
                              value_vars=[f"{prefix}_{y}" for y in YEARS], var_name="Year", value_name=prefix)
        ref["Year"] = ref["Year"].str[-4:].astype(int)
        ref[prefix] = pd.to_numeric(ref[prefix], errors="coerce").fillna(default)
        t = t.merge(ref, on=["Energy Commodity", "group", "Year"], how="left")
    t["technical"] = t["ens_high"] * t["share"] / (1 - t["cu_ref"]) / t["r_ref"]
    t = t[["NUTS0", "Year", "Energy Commodity", "group", "carrier", "technical"]]

    def group_T(name: str) -> pd.Series:
        return t[t["group"] == name].groupby(KEY)["technical"].sum().reindex(_grid(countries), fill_value=0.0)

    extra = []
    for _, row in groups[groups["group"].isin([UCO, ANIMAL_FATS])].iterrows():
        if row["group"] == UCO:
            values = _uco(inp, group_T(inp.constants["uco_proxy_key"]))
        else:
            pj = float(inp.constants["animal_fats_kt"]) * float(inp.constants["lhv_uco"]) / 1000
            total = pd.Series(pj, index=YEARS)
            values = distribute(total, group_T(inp.constants["animal_fats_key"]), inp.constants["animal_fats_region"])
        extra.append(values.rename("technical").reset_index().assign(
            **{"Energy Commodity": row["Energy Commodity"], "group": row["group"], "carrier": row["carrier"]}))
    return pd.concat([t, *extra], ignore_index=True)


def _uco(inp: BiomassScenarioInputs, proxy: pd.Series) -> pd.Series:
    """Concawe UCO collection potential (kt x LHV). Countries without Concawe data get the UCO per
    PJ of the proxy group's technical potential of the countries with data."""
    kt = inp.uco_kt
    by_year = pd.DataFrame({2020: kt["kt 2030"], 2030: kt["kt 2030"], 2050: kt["kt 2050"]})
    by_year[2040] = (by_year[2030] + by_year[2050]) / 2
    pj = by_year[YEARS].stack().rename_axis(KEY) * float(inp.constants["lhv_uco"]) / 1000
    pj = pj.reindex(proxy.index)
    covered = proxy.index.get_level_values("NUTS0").isin(kt.index)
    intensity = pj[covered].groupby(level="Year").sum() / proxy[covered].groupby(level="Year").sum()
    estimate = proxy * intensity.reindex(proxy.index.get_level_values("Year")).values
    return pj.where(covered, estimate).fillna(0.0)


def imports(technical: pd.DataFrame, inp: BiomassScenarioInputs, scenario: str) -> pd.DataFrame:
    """Import potentials of a scenario [PJ/a]: Concawe value x factor, distributed to countries."""
    countries = sorted(technical["NUTS0"].unique())
    rules = inp.import_rules[inp.import_rules["Scenario"] == scenario]
    pj_per_mtoe = float(inp.constants["pj_per_mtoe"])
    parts = []
    for stream, row in inp.imports.iterrows():
        rule = rules[rules["stream"] == stream].set_index("Year")
        mtoe = pd.Series({y: float(row[f"Mtoe {y}"]) for y in YEARS})
        if rule["basis"].iloc[0] == "2020":
            mtoe[:] = mtoe[2020]
        total = rule["factor"] * mtoe * pj_per_mtoe
        key = (technical[technical["group"] == row["distribution key"]].groupby(KEY)["technical"].sum()
               .reindex(_grid(countries), fill_value=0.0))
        values = distribute(total, key, row["region"])
        parts.append(values.rename("Value").reset_index().assign(
            **{"Energy Commodity": str(row["code"]), "carrier": row["ZEN carrier"]}))
    out = pd.concat(parts, ignore_index=True)
    out = out.groupby([*KEY, "Energy Commodity", "carrier"], as_index=False)["Value"].sum()
    return out.assign(group=IMPORTS, technical=float("nan"), Scenario=scenario)


def scenario_potentials(technical: pd.DataFrame, inp: BiomassScenarioInputs, scenario: str) -> pd.DataFrame:
    """Potentials of one scenario [PJ/a]: T x f_sus x f_use (+ imports)."""
    if scenario == TECH:
        return technical.assign(Value=technical["technical"], Scenario=TECH)[COLUMNS]
    if scenario == DEFAULT:
        domestic = technical[technical["group"].isin([UCO, ANIMAL_FATS])]
        domestic = domestic.assign(Value=domestic["technical"])
    else:
        factors = inp.factors[inp.factors["Scenario"] == scenario][["group", "Year", "factor"]]
        domestic = technical.merge(factors, on=["group", "Year"], how="left")
        domestic["Value"] = domestic["technical"] * domestic["factor"]
    domestic = domestic.assign(Scenario=scenario)
    return pd.concat([domestic[COLUMNS], imports(technical, inp, scenario)[COLUMNS]], ignore_index=True)


def compute_biomass_potentials(
    enspreso: pd.DataFrame, mopo: pd.DataFrame, inputs: BiomassScenarioInputs | Path | str
) -> pd.DataFrame:
    """All scenarios (default, those on sheet 'Factors', TECH) as one long table with the columns
    Scenario, NUTS0, Year, Energy Commodity, group, carrier, technical, Value [PJ/a]."""
    inp = inputs if isinstance(inputs, BiomassScenarioInputs) else BiomassScenarioInputs(inputs)
    technical = technical_potential(enspreso, mopo, inp)
    scenarios = [DEFAULT, *inp.scenarios, TECH]
    return pd.concat([scenario_potentials(technical, inp, s) for s in scenarios], ignore_index=True)
