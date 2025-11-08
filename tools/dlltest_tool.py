from __future__ import annotations

import shutil
import subprocess
import tempfile
import traceback
from pathlib import Path
from typing import Any, Type

from pydantic import BaseModel, Field
from superagi.tools.base_tool import BaseTool


test_exe = "dlltest/test.exe"


class DLLTestInput(BaseModel):
    dll_path: str = Field(..., description="Path to DLL to test")
    timeout: int = Field(10, description="Timeout in seconds for test.exe")


class DLLTestTool(BaseTool):
    name: str = "DLL Test Runner"
    args_schema: Type[BaseModel] = DLLTestInput
    description: str = "Copy dll and test executable into a temporary folder, run the exe, collect stdout/stderr and return crash info."

    def _execute(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        dll_path: str,
        timeout: int = 10,
    ) -> dict[str, Any]:
        tdir = Path(tempfile.mkdtemp(prefix="dlltest_"))
        try:
            dllp = Path(dll_path)
            exep = Path(test_exe)
            if not dllp.exists():
                return {"ok": False, "error": f"DLL not found: {dll_path}"}
            if not exep.exists():
                return {"ok": False, "error": f"test exe not found: {test_exe}"}

            # Copy files into the temp dir
            dst_dll = tdir / "NeoMon.dll"
            dst_exe = tdir / exep.name
            shutil.copy2(dllp, dst_dll)
            shutil.copy2(exep, dst_exe)

            # Run the test exe in the temp dir
            proc = None
            try:
                proc = subprocess.run(
                    [str(dst_exe)],
                    cwd=str(tdir),
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
                stdout = proc.stdout
                stderr = proc.stderr
                exit_code = proc.returncode
                crashed = exit_code != 0
                return {
                    "ok": True,
                    "cwd": str(tdir).replace("\\", "/"),
                    "exit_code": exit_code,
                    "crashed": crashed,
                    "stdout": stdout,
                    "stderr": stderr,
                }
            except subprocess.TimeoutExpired as te:
                return {
                    "ok": False,
                    "error": "timeout",
                    "timeout_seconds": timeout,
                    "cwd": str(tdir).replace("\\", "/"),
                    "stdout": te.stdout,
                    "stderr": te.stderr,
                }
            except Exception as e:
                return {
                    "ok": False,
                    "error": "failed to run test exe",
                    "exception": repr(e),
                    "traceback": traceback.format_exc(),
                    "cwd": str(tdir).replace("\\", "/"),
                }

        finally:
            # NOTE: we intentionally do NOT delete the temp dir so users can inspect outputs. If you want automatic cleanup,
            # uncomment the shutil.rmtree call below.
            # shutil.rmtree(tdir, ignore_errors=True)
            pass
