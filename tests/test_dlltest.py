from pathlib import Path

from tools.dllgen_tool import DLLGenTool
from tools.dlltest_tool import DLLTestTool


def test_dlltest():
    tool = DLLTestTool()

    orig_pe = Path("dllgen/NeoMon.dll")
    results = tool._execute(dll_path=str(orig_pe))

    assert results["ok"]
    assert results["exit_code"] == 0
    assert not results["crashed"]


def test_dlltest_with_ibase():
    ibase = "0x21AB0000"
    gentool = DLLGenTool()
    orig_pe = Path("dllgen/NeoMon.dll")
    gentool._execute(orig_pe=str(orig_pe), bases=[ibase])

    out_base = Path("generated_dlls")
    out_name = f"{orig_pe.stem}_base_{ibase}{orig_pe.suffix}"
    out_path = out_base / out_name
    assert out_path.is_file()

    tool = DLLTestTool()
    results = tool._execute(dll_path=str(out_path))

    assert results["ok"]
    assert results["exit_code"] == 0
    assert not results["crashed"]

    parsed = results["stdout"]
    parsed = parsed[: parsed.find("\n")]
    pat = "Found NeoMon.dll at "
    parsed = parsed[parsed.find(pat) + len(pat) :]
    assert int(parsed, 16) == int(ibase, 16)

    out_path.unlink()
    if not any(out_base.iterdir()):
        out_base.rmdir()
