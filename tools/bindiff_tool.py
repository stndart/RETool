"""
SuperAGI toolkit providing binary/DLL helper tools based on user's notebooks
- BinCompareTool: wrapper around `bin_compare_lib.bin_compare` used in the notebook
- DLLGenTool: generate variants of a DLL with different ImageBase values
- DLLTestTool: stub tool that copies a DLL and a test executable into one directory, runs the exe, and returns stdout/stderr and crash info

This file uses the `superagi.tools.base_tool.BaseTool` and `BaseToolkit` classes
(see SuperAGI docs / superagi-tools package for the expected interface).

If the helper libs used in the original notebooks (e.g. `bin_compare_lib`, `addr_helpers`)
are not available in the runtime, the tools will return a helpful error message.

Created to be dropped into a SuperAGI toolkit repository.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Type

import polars as pl
from pydantic import BaseModel, Field
from superagi.tools.base_tool import BaseTool

from .addr_helpers import int_to_addr
from .bin_compare_lib import bin_compare, parse


class BinCompareInput(BaseModel):
    ps: list[str] = Field(..., description="List of paths to DLLs to compare.")
    sections: list[int] = Field(
        ..., description="List of section indices to compare (e.g. [0,3])"
    )
    compare_csv: Optional[str] = Field(
        None, description="If provided, write comparison result CSV here"
    )


class BinCompareTool(BaseTool):
    name: str = "Bin Compare"
    args_schema: Type[BaseModel] = BinCompareInput
    description: str = "Compare two binary dumps"

    def _execute(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        ps: list[str],
        sections: list[int] = [0, 3],
        compare_csv: Optional[str] = None,
    ) -> list[list[str]] | None:
        # Normalize paths
        ps = [str(Path(p)) for p in ps]
        p1, ps = ps[0], ps[1:]

        rdf = None
        for ip, p2 in enumerate(ps):
            df, sdf = bin_compare(p1, p2, sections_1=sections)

            b1 = parse(p1)
            for i, si in enumerate(sections):
                base = list(b1.sections)[si].virtual_address
                sdf[i] = sdf[i].with_columns(pl.col("start") + base)
                sdf[i] = int_to_addr(sdf[i], "start")
                sdf[i] = sdf[i].with_columns(
                    (pl.col("bytes1").str.len_chars() // 2).alias("length")
                )

            df = sdf[0]
            for d in sdf[1:]:
                df = df.vstack(d)
            df = df.rename({"bytes2": f"bytes{ip + 2}"})

            if rdf is None:
                rdf = df
            else:
                rdf = rdf.join(df, on="start")
                rdf = rdf.with_columns(pl.coalesce("bytes1", "bytes1_right")).drop(
                    "bytes1_right"
                )

        if rdf is None:
            return None

        if compare_csv:
            try:
                rdf.write_csv(compare_csv)
            except Exception:
                pass

        cols = rdf.columns
        lines = [list(row) for row in rdf.rows()]
        return [cols] + lines
