"""Read a CSV; a first line starting with "MADE UP" (the mark of the test files) is skipped."""
import pandas as pd


def read_input(path, **kw):
    with open(path) as f:
        first = f.readline()
    return pd.read_csv(path, skiprows=1 if first.startswith("MADE UP") else 0, **kw)
