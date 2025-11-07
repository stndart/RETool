from __future__ import annotations

import traceback
from pathlib import Path
from typing import Optional, Type

import pefile
from pydantic import BaseModel, Field
from superagi.tools.base_tool import BaseTool


class DLLGenInput(BaseModel):
    orig_pe: str = Field(..., description="Path to original DLL/PE file")
    bases: list[str] = Field(
        ...,
        description="List of image base values (hex strings like '0x140000000' or decimal strings)",
    )
    out_dir: Optional[str] = Field(
        None,
        description="Output directory for generated DLLs; defaults to ./generated_dlls",
    )


class DLLGenTool(BaseTool):
    name: str = "DLL ImageBase Generator"
    args_schema: Type[BaseModel] = DLLGenInput
    description: str = (
        "Create multiple DLLs by changing the ImageBase field (uses pefile)."
    )

    def _execute(self, orig_pe: str, bases: list[str], out_dir: Optional[str] = None):  # pyright: ignore[reportIncompatibleMethodOverride]
        p = Path(orig_pe)
        if not p.exists():
            return {"ok": False, "error": f"orig_pe not found: {orig_pe}"}

        out_base = Path(out_dir or "generated_dlls")
        out_base.mkdir(parents=True, exist_ok=True)

        written = []
        errors = []
        try:
            pe = pefile.PE(str(p))
        except Exception as e:
            return {
                "ok": False,
                "error": "Failed to parse PE file",
                "exception": repr(e),
            }

        for b in bases:
            try:
                ib = int(b, 0)
            except Exception:
                try:
                    ib = int(b, 16)
                except Exception:
                    errors.append({"base": b, "error": "cannot parse base value"})
                    continue

            try:
                pe.OPTIONAL_HEADER.ImageBase = ib  # type: ignore
                out_name = f"{p.stem}_base_{hex(ib)}{p.suffix}"
                out_path = out_base / out_name
                # pefile write overwrites the file if exists
                pe.write(str(out_path))
                written.append(str(out_path))
            except Exception as e:
                errors.append(
                    {
                        "base": b,
                        "error": f"failed to write file with base {b}",
                        "exception": repr(e),
                        "traceback": traceback.format_exc(),
                    }
                )

        try:
            pe.close()
        except Exception:
            pass

        return {
            "ok": True,
            "written": written,
            "errors": errors,
            "out_dir": str(out_base),
        }
