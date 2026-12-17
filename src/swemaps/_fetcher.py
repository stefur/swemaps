import pooch

from ._version import __version__

registry = {
    "valdistrikt_2022.parquet": "09e42473be4dbc012f72fa242b53263705ef103b38e41f95ade40ea252dca6ad",
    "valdistrikt_2026.parquet": "ca0f83cb600fa1906b9fcdb68357a91a519de2eb736bfee4772aebb88986b376",
    "deso_2018.parquet": "7f47a37b63ac01ecdfd526ed88c29caa238d9ec5d97e88712a4207e3c45adbab",
    "deso_2025.parquet": "695dbbfd511935b4ff7be44a063bc90a8d97a0edf41aefa5975f60e88f561c25",
    "regso_2018.parquet": "d3a322544c50f8a816d2e636fb999b4e8ff83dfce0c8b80642335674824a28e4",
    "regso_2025.parquet": "0b5153c5c079aaaefdce0f5656e5ec13dcd936fcc1e272051b73d88c42cf7440",
}

_map_fetcher = pooch.create(
    path=pooch.os_cache("swemaps-data"),
    version=__version__,
    version_dev="main",
    base_url="https://raw.githubusercontent.com/stefur/swemaps-data/main/files/",
    registry=registry,
)
