from pathlib import Path

from tools.bindiff_tool import BinCompareTool
from tools.dllgen_tool import DLLGenTool


def test_bindiff():
    ib1, ib2 = "0x11000000", "0x10800000"
    ibs = [ib1, ib2]

    gentool = DLLGenTool()
    orig_pe = Path("dllgen/NeoMon.dll")
    gentool._execute(orig_pe=str(orig_pe), bases=ibs)

    out_base = Path("generated_dlls")
    out_names = [
        out_base / f"{orig_pe.stem}_base_{ibase}{orig_pe.suffix}" for ibase in ibs
    ]
    out_names = list(map(str, out_names))

    tool = BinCompareTool()
    tool._execute(out_names, [0, 3], "compare.csv")

    with open("compare.csv", "r") as fin:
        assert fin.readline().strip() == "start,bytes1,bytes2,length"
        assert len(fin.readlines()) > 4297

    Path("compare.csv").unlink()

    for op in out_names:
        Path(op).unlink()

    if not any(out_base.iterdir()):
        out_base.rmdir()
