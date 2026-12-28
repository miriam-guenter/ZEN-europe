"""Unit tests for dataset_collection module exports and singleton construction."""

from __future__ import annotations

import ast
import importlib
import inspect
from pathlib import Path
from typing import Any, cast

from zen_creator import Dataset, DatasetCollection

import zen_europe.datasets.dataset_collections as collections_module


def _dataset_collection_classes() -> list[type[DatasetCollection]]:
    """Return all dataset collection classes exported by the module."""
    classes: list[type[DatasetCollection]] = []
    for name in collections_module.__all__:
        collection_cls = getattr(collections_module, name)
        if isinstance(collection_cls, type) and issubclass(
            collection_cls, DatasetCollection
        ):
            classes.append(collection_cls)
    return classes


def _construct_collection(
    collection_cls: type[DatasetCollection], source_path: Path
) -> DatasetCollection:
    """Construct a dataset collection with the expected constructor signature."""
    collection_factory = cast(type[Any], collection_cls)
    return cast(DatasetCollection, collection_factory(source_path))


def _source_classes_instantiated_outside_get_data(path: Path) -> list[str]:
    """Names of the datasets and collections that the collection module at `path`
    constructs outside its `_get_data()` method."""
    module = importlib.import_module(
        f"{collections_module.__name__}.{path.with_suffix('').name}"
    )
    found = []
    for func in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
        if not isinstance(func, ast.FunctionDef) or func.name == "_get_data":
            continue
        for call in ast.walk(func):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                continue
            target = getattr(module, call.func.id, None)
            if inspect.isclass(target) and issubclass(
                target, (Dataset, DatasetCollection)
            ):
                found.append(f"{path.name}:{call.lineno} {func.name}: {call.func.id}")
    return found


def test_collections_construct_their_sources_in_get_data() -> None:
    """A collection reads every dataset through `_get_data()`, so that its
    citation ends up in the metadata and in sources.md."""
    root = Path(collections_module.__file__).parent
    violations = [
        violation
        for path in sorted(root.glob("[!_]*.py"))
        for violation in _source_classes_instantiated_outside_get_data(path)
    ]
    assert not violations, violations


def test_all_exported_dataset_collections_are_collection_classes() -> None:
    """All module exports must be DatasetCollection subclasses."""
    collection_classes = _dataset_collection_classes()
    assert collection_classes
    for collection_cls in collection_classes:
        assert issubclass(collection_cls, DatasetCollection)


# def test_all_exported_dataset_collections_construct_as_singletons(
#     tmp_path: Path,
# ) -> None:
#     """All exported dataset collections should construct and behave as singletons."""
#     for collection_cls in _dataset_collection_classes():
#         first = _construct_collection(collection_cls, tmp_path)
#         second = _construct_collection(collection_cls, tmp_path)

#         assert isinstance(first, collection_cls)
#         assert first is second
#         assert collection_cls.name


def test_biomass_potentials_cover_scenarios_and_codes() -> None:
    """BiomassPotentials holds every scenario that the biomass scenarios and
    feedstocks read and every code of the feedstocks, and its 2020 potential of
    S1 is today's use."""
    import zen_europe.elements.carriers.biomass_feedstocks as feedstocks
    from zen_europe.datasets.dataset_collections.biomass_potentials import (
        BiomassPotentials,
    )
    from zen_europe.datasets.datasets.carrier.biomass_factors import BiomassFactors
    from zen_europe.elements.carriers.biomass_feedstocks.biomass_feedstock import (
        BiomassFeedstock,
    )
    from zen_europe.utils.biomass_sustainability import BIOMASS_SCENARIOS

    raw_data = Path(__file__).parents[2] / "data" / "raw_data"
    data = BiomassPotentials(raw_data)._potential_table()

    scenarios = set(data["Scenario"])
    assert {s.potentials for s in BIOMASS_SCENARIOS} <= scenarios
    classes = [
        c
        for c in vars(feedstocks).values()
        if inspect.isclass(c) and issubclass(c, BiomassFeedstock) and c._biomass_types
    ]
    assert len(classes) >= 14
    for feedstock in classes:
        assert feedstock._default_scenario in scenarios
        assert set(feedstock._biomass_types) <= set(data["Energy Commodity"])
    assert (data["Value"] >= 0).all()
    s1_2020 = data[(data["Scenario"] == "S1") & (data["Year"] == 2020)]["Value"]
    today = BiomassFactors(raw_data).data["current_use"]["Value"]
    assert abs(s1_2020.sum() - today.sum()) < 1e-6 * today.sum()
