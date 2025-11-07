from __future__ import annotations

import shutil
import subprocess
import tempfile
import traceback
from pathlib import Path
from typing import Type

from pydantic import BaseModel, Field
from superagi.tools.base_tool import BaseTool


class DLLTestInput(BaseModel):
    dll_path: str = Field(..., description="Path to DLL to test")
    test_exe: str = Field(
        ..., description="Path to test executable (test.exe) that loads the DLL"
    )
    timeout: int = Field(10, description="Timeout in seconds for test.exe")


class DLLTestTool(BaseTool):
    name: str = "DLL Test Runner (stub)"
    args_schema: Type[BaseModel] = DLLTestInput
    description: str = "Copy dll and test executable into a temporary folder, run the exe, collect stdout/stderr and return crash info. This is a stub and will run binaries on the host machine."

    def _execute(self, dll_path: str, test_exe: str, timeout: int = 10):  # pyright: ignore[reportIncompatibleMethodOverride]
        tdir = Path(tempfile.mkdtemp(prefix="dlltest_"))
        try:
            dllp = Path(dll_path)
            exep = Path(test_exe)
            if not dllp.exists():
                return {"ok": False, "error": f"DLL not found: {dll_path}"}
            if not exep.exists():
                return {"ok": False, "error": f"test exe not found: {test_exe}"}

            # Copy files into the temp dir
            dst_dll = tdir / dllp.name
            dst_exe = tdir / exep.name
            shutil.copy2(dllp, dst_dll)
            shutil.copy2(exep, dst_exe)

            # Ensure executable bit (unix)
            try:
                dst_exe.chmod(dst_exe.stat().st_mode | 0o111)
            except Exception:
                pass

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
                    "cwd": str(tdir),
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
                    "cwd": str(tdir),
                    "stdout": te.stdout,
                    "stderr": te.stderr,
                }
            except Exception as e:
                return {
                    "ok": False,
                    "error": "failed to run test exe",
                    "exception": repr(e),
                    "traceback": traceback.format_exc(),
                    "cwd": str(tdir),
                }

        finally:
            # NOTE: we intentionally do NOT delete the temp dir so users can inspect outputs. If you want automatic cleanup,
            # uncomment the shutil.rmtree call below.
            # shutil.rmtree(tdir, ignore_errors=True)
            pass
