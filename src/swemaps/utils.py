from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, get_args

from pooch import Pooch

from ._fetcher import _map_fetcher

if TYPE_CHECKING:
    import pyarrow as pa

BuiltinMap = Literal["lan", "kommun", "fa"]
ExtraMap = Literal[
    "valdistrikt_2022",
    "valdistrikt_2026",
    "regso_2018",
    "regso_2025",
    "deso_2018",
    "deso_2025",
]


class MapNotFound(Exception):
    """A requested map type is not found."""


def get_path(map_type: BuiltinMap) -> Path:
    """
    Get the path for a specific map.

    Parameters
    ----------
    map_type
        Which map type to get.

    Returns
    -------
    Path

    Examples
    --------
    Loading municipality map data from Dalarna county and plotting some random values with PyArrow:

    >>> import swemaps
    >>> import pyarrow.parquet as pq
    >>> import pyarrow.compute as pc

    >>> kommuner = pq.read_table(swemaps.get_path("kommun"))
    >>> kommuner.schema

        kommun_kod: string
        kommun: string
        geometry: extension<geoarrow.wkb<WkbType>>
        -- schema metadata --
        geo: '{"version":"1.1.0","primary_column":"geometry","columns":{"geometry' + 1631

    You can filter the PyArrow table.

    >>> kommuner = kommuner.filter(pc.starts_with(pc.field("kommun_kod"), "20"))

    To use with Plotly the included convenience function can help convert the PyArrow table to GeoJSON.

    >>> geojson = swemaps.table_to_geojson(kommuner)

    And with a dataset containing some values and municipalities (used as keys) we can get a nice map.

    >>> import plotly.express as px
    >>> fig = px.choropleth(
    df,
    geojson=geojson,
    color="Value",
    locations="Kommun",
    featureidkey="properties.kommun",
    projection="mercator",
    color_continuous_scale="Viridis",
    fitbounds="locations",
    basemap_visible=False,
    )
    """
    if map_type not in (valid_builtins := get_args(BuiltinMap)):
        valid_builtins_str = "\n- ".join(valid_builtins)
        raise MapNotFound(
            f"Invalid map type: '{map_type}'.\nExpected one of the following string literals:\n- {valid_builtins_str}"
        )

    with resources.as_file(
        resources.files("swemaps").joinpath(f"data/{map_type}.parquet")
    ) as path:
        return path


def fetch_map(
    name: ExtraMap,
    _map_fetcher: Pooch = _map_fetcher,
) -> Path:
    """
    Download a larger GeoParquet and get its cache path.

    Parameters
    ----------
    name
        The map data to get.

    Returns
    -------
    Path

    Examples
    --------
    >>> valdistrikt = swemaps.fetch_map("valdistrikt_2022")
    >>> valdistrikt
    PosixPath('/home/stefur/.cache/swemaps-data/valdistrikt_2022.parquet')

    """
    if name not in (valid_extras := get_args(ExtraMap)):
        valid_extras_str = "\n- ".join(valid_extras)
        raise MapNotFound(
            f"No map data called '{name}'.\nExpected one of the following string literals:\n- {valid_extras_str}"
        )

    path = _map_fetcher.fetch(f"{name}.parquet")
    return Path(path)


def table_to_geojson(table: pa.Table) -> dict[str, Any]:
    """
    Convert a pyarrow table to GeoJSON format using `geoarrow-pyarrow`.

    Parameters
    ----------
    table: pyarrow.Table
        A table containing geospatial data.
    """
    import json

    try:
        import geoarrow.pyarrow as ga
        import pyarrow as pa
    except ModuleNotFoundError:
        raise ModuleNotFoundError(
            "table_to_geojson needs the 'geojson' extra: pip install swemaps[geojson]"
        ) from None

    # Find the geometry column from the GeoParquet metadata
    metadata = table.schema.metadata or {}
    geometry_column = json.loads(metadata.get(b"geo", b"{}")).get(
        "primary_column", "geometry"
    )

    geom = table[geometry_column].combine_chunks()

    # Plain binary columns need to be marked as WKB first
    if not isinstance(geom.type, pa.ExtensionType):
        geom = ga.wkb().wrap_array(geom)

    # Every geometry becomes a MultiPolygon
    native = ga.as_geoarrow(
        geom, coord_type=ga.CoordType.INTERLEAVED, promote_multi=True
    )
    coordinates = native.storage.to_pylist()

    properties = table.drop_columns([geometry_column]).to_pylist()

    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "MultiPolygon", "coordinates": coords},
            }
            for props, coords in zip(properties, coordinates)
        ],
    }
