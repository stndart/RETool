from __future__ import annotations

import shutil
import subprocess
import tempfile
import traceback
from pathlib import Path
from typing import Optional, Type

import pefile
from pydantic import BaseModel, Field
from superagi.tools.base_tool import BaseTool

from .patch_iat import load_iat, create_idt, restore_iat


dumper_exe = "dllgen/dumper.exe"
iat_table = "dllgen/iat.csv"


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

    def _execute(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        orig_pe: str,
        bases: list[str],
        out_dir: Optional[str] = None,
    ):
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
                pe.write(str(out_path))

                tdir = Path(tempfile.mkdtemp(prefix="dllgen_"))
                dumper_path = Path(dumper_exe)

                dst_dll = tdir / "NeoMon.dll"
                dst_dump = tdir / "NeoMon_dump.dll"
                dst_exe = tdir / dumper_path.name
                shutil.copy2(out_path, dst_dll)
                shutil.copy2(dumper_path, dst_exe)

                subprocess.run([str(dst_exe)], cwd=tdir)
                shutil.copy2(dst_dump, out_path)
                shutil.rmtree(tdir, ignore_errors=True)

                iat_segments = load_iat(iat_table)
                create_idt(out_path, iat_segments)
                restore_iat(out_path, iat_segments)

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
