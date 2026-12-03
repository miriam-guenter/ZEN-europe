"""Literature values of the pulp and paper mills, used by `PaperProductionData`.

Each value gives its unit and source. Per tonne of pulp means per air-dry tonne
(90 % dry matter), as FAOSTAT reports pulp."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PaperParameters:
    """Literature values of the pulp and paper mills."""

    # ---------- pulpwood ----------

    # dry wood per dry pulp is 1 / yield. Chemical pulp: about 43 % for fully
    # bleached and 50 % for unbleached kraft pulp (Environmental Paper Network, paper
    # calculator; FAO). Mechanical pulp: 90-98 %, lower for the semi-chemical pulp
    # that FAOSTAT reports with it
    chemical_pulp_yield: float = 0.47
    mechanical_pulp_yield: float = 0.9
    air_dry_content: float = 0.9
    # GJ/t of oven-dry wood (Forest Research, UK; NIBIO: 19.1 GJ/t for softwood)
    wood_lhv_dry: float = 19.0
    # bark and wood waste per wood to the digester, in energy, with the heating value
    # of bark taken as that of wood (Energiforsk 2025: 0.098 softwood, 0.134 birch)
    bark_per_wood: float = 0.11

    # ---------- energy of mechanical pulp ----------

    # GJ/t: the refiner electricity of (thermo)mechanical pulp, about 2,000 kWh/t for
    # printing grades (Kerekes and Sandberg 2025, doi:10.1515/npprj-2024-0073; the
    # lowest in Scandinavia is about 1,800 kWh/t for newsprint, Sandberg et al. 2021,
    # doi:10.1515/npprj-2021-0013). No process heat: the refiners turn the
    # electricity into steam, which the mill recovers (not modeled as an output)
    mechanical_pulp_electricity: float = 7.2

    # ---------- black liquor and recovery boiler ----------

    # Energiforsk (2025) reference mills for bleached kraft market pulp (Tables 2-1
    # and 2-2, Appendix D), softwood and birch weighted 76/24, the softwood share of
    # the CEPI wood consumption in 2023. With these values the black liquor of the
    # model countries is within 10 % of Eurostat (R5140, NCV) in 2023.
    # t of dry solids per t of chemical pulp (1.77 softwood, 1.47 birch)
    black_liquor_solids: float = 1.69
    # GJ/t of dry solids, higher heating value
    black_liquor_hhv: float = 13.9
    # GJ/t of dry solids, net calorific value (IPCC 2006, Vol. 2, Table 1.2), to apply
    # the IPCC emission factor, which is per net calorific value
    black_liquor_ncv: float = 11.8
    # recovery boiler with back-pressure turbine, per black liquor (HHV): net useful
    # heat 71-73 %, of which the back-pressure power is 12-13 % (the recovery boiler's
    # share of 932 and 900 kWh/t) and the process steam after the turbine the rest.
    # The condensing power of the reference mills is not modeled
    recovery_boiler_heat: float = 0.58
    recovery_boiler_electricity: float = 0.125

    # ---------- lignin extraction (LignoBoost) ----------

    # share of the black liquor energy: 25 % of the about 0.39 t lignin per t of pulp
    # (TAPPI IBBC 2009, 'Lignin extraction from black liquor') at the lignin heating
    # value, with 1.69 t of dry solids per t at 13.9 GJ/t
    lignin_max_share: float = 0.11
    # GJ/t of dry lignin (Valmet, next generation LignoBoost white paper)
    lignin_hhv: float = 26.5
    # investment of the 50 kt/a LignoBoost plant at Stora Enso Sunila, 2014
    lignin_capex: float = 32e6  # EUR
    lignin_capex_capacity: float = 50e3  # t lignin per year
    lignin_capex_year: int = 2014

    # ---------- recovered paper ----------

    # EUR/t: the Eurostat secondary material price indicator of paper and cardboard
    # (cei_srm040, the unit value of its trade in COMEXT). A tonne of recovered paper
    # makes a tonne of pulp, as in the fibre balance
    recovered_paper_price: float = 132.0
    recovered_paper_price_year: int = 2023

    # ---------- pulp trade between the nodes ----------

    # EUR per t and km of straight-line distance between the node centroids:
    # assumption, about a mix of short sea shipping and rail for market pulp; the
    # actual routes are longer than the straight line. Not taken from a source
    pulp_transport_cost: float = 0.03
    pulp_transport_cost_year: int = 2023


PARAMETERS = PaperParameters()
