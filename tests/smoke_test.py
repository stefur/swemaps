"""
Check some basics to ensure functionality.
"""

import pyarrow.parquet as pq
from pyarrow import Table

import swemaps

kommuner: Table = pq.read_table(swemaps.get_path("kommun"))

if not isinstance(kommuner, Table):
    raise TypeError("Smoke test failed")
else:
    print("Smoke test passed")
