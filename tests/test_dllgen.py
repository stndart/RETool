from pathlib import Path

from tools.dllgen_tool import DLLGenTool


def test_dllgen():
    ibases = [
        0x11000000,
        0x11020000,
        0x110A0000,
        0x120F0000,
    ]
    ibases = list(map(hex, ibases))

    tool = DLLGenTool()

    orig_pe = Path("dllgen/NeoMon.dll")
    res = tool._execute(orig_pe=str(orig_pe), bases=ibases)
    assert res["ok"]

    out_base = Path("generated_dlls")
    for ib in ibases:
        out_name = f"{orig_pe.stem}_base_{ib}{orig_pe.suffix}"
        out_path = out_base / out_name
        assert out_path.is_file()
        out_path.unlink()

    if not any(out_base.iterdir()):
        out_base.rmdir()
