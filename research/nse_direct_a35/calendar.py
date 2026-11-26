"""Additive calendar audit for NEW research only; old clocks stay unchanged."""
import pandas as pd
from research.nse_provenance_stage25.pipeline import clock as archived_clock

EXTRA_SESSIONS=pd.to_datetime(["2020-02-01","2023-11-12"])
EVIDENCE={"2020-02-01":"https://nsearchives.nseindia.com/content/circulars/CMTR43290.pdf",
          "2023-11-12":"https://nsearchives.nseindia.com/content/circulars/CMTR59124.pdf"}


def clock():
    return archived_clock().union(pd.DatetimeIndex(EXTRA_SESSIONS)).sort_values().rename("session")
