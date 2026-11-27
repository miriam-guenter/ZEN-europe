from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.utils.utils import convert_country_names

# FAOSTAT elements of a forest product, see `get_apparent_consumption`
_PRODUCTION = "Production"
_IMPORT = "Import quantity"
_EXPORT = "Export quantity"


class FAOSTATForestry(Dataset[pd.DataFrame]):
    """Production and trade of forest products per country: paper, wood pulp by
    type and recovered paper.

    The raw file is the FAOSTAT bulk download "Forestry_E_Europe", filtered to the
    model countries, the pulp, paper and recovered paper items, the quantity
    elements and the years 2015-2024."""

    name = "faostat_forestry"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="FAOSTAT: Forestry production and trade",
            author=["Food and Agriculture Organization of the United Nations"],
            publication="FAOSTAT",
            publication_year=2026,
            url="https://www.fao.org/faostat/en/#data/FO",
        )

    def _set_path(self) -> Path:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return (
            self.source_path
            / "02-carrier"
            / "industry"
            / "FAOSTAT_Forestry_E_Europe.csv"
        )

    def _set_data(self) -> pd.DataFrame:
        data = pd.read_csv(self.path, encoding="latin1")
        data["node"] = convert_country_names(data["Area"])
        assert data["node"].notna().all(), "Unknown FAOSTAT area."
        year_columns = [
            c for c in data.columns if c.startswith("Y") and c[1:].isdigit()
        ]
        data = data.set_index(["Item", "Element", "node"])[year_columns]
        data.columns = [int(c[1:]) for c in year_columns]
        return data  # t (pulp, paper), m3 (wood)

    def get_quantity(self, item: str, element: str, year: int) -> pd.Series:
        """
        Get a quantity of a forest product.

        Args:
            item (str): The FAOSTAT item, e.g. "Pulp for paper".
            element (str): "Production", "Import quantity" or "Export quantity".
            year (int): The year of the data.

        Returns:
            pd.Series: The quantity in kt per node; 0 where FAOSTAT reports none.
        """
        data = self.data.xs((item, element), level=("Item", "Element"))[year]
        return (data.fillna(0.0) / 1000.0).rename(item).rename_axis("node")

    def get_production(self, item: str, year: int) -> pd.Series:
        """Production (kt/a) of a forest product per node."""
        return self.get_quantity(item, _PRODUCTION, year)

    def get_apparent_consumption(self, item: str, year: int) -> pd.Series:
        """Apparent consumption (kt/a) of a forest product per node: production plus
        imports minus exports. It can be negative where stocks are drawn down or the
        trade statistics do not match the production."""
        return (
            self.get_quantity(item, _PRODUCTION, year)
            .add(self.get_quantity(item, _IMPORT, year), fill_value=0.0)
            .sub(self.get_quantity(item, _EXPORT, year), fill_value=0.0)
        )
