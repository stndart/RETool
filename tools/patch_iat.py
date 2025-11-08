import shutil
from pathlib import Path
from typing import cast

import lief
import pefile
import polars as pl

from .addr_helpers import to_int_expr


def create_32bit_ordinal_import(ordinal_number: int) -> lief.PE.ImportEntry:
    """
    Create a 32-bit import by ordinal

    Args:
        ordinal_number: The ordinal number (0-65535)
    """
    # Validate ordinal range
    if ordinal_number < 0 or ordinal_number > 0xFFFF:
        raise ValueError("Ordinal number must be between 0 and 65535")

    # For 32-bit PE:
    # - Set bit 31 to 1 (0x80000000)
    # - Bits 30-16 must be 0
    # - Bits 15-0 contain the ordinal
    ORDINAL_MASK_32 = 0x80000000
    data_value = ORDINAL_MASK_32 | ordinal_number

    # Create the import entry
    entry = lief.PE.ImportEntry(data_value, lief.PE.PE_TYPE.PE32)

    return entry


def load_iat(old_iat_p: Path | str) -> list[pl.DataFrame]:
    iat2 = pl.read_csv(str(old_iat_p))
    iat_seg = (
        iat2.sort("Calladdr")
        .fill_null("")
        .with_columns(
            (pl.col("Module") != pl.col("Module").shift(1))
            .cum_sum()
            .alias("segment_id")
        )
        .fill_null(0)
        .filter(to_int_expr("Address") != 0)
        .filter(pl.col("Module") != "")
        .filter(~pl.col("Module").str.starts_with("section_"))
    ).drop("Address")
    segments = [
        group.drop("segment_id")
        for _, group in iat_seg.group_by("segment_id", maintain_order=True)
    ]

    lenseg = len(segments)
    num_mods = iat_seg.unique("Module").unique().shape[0]

    assert lenseg == num_mods
    return segments


def create_idt(dll_path: Path, segments: list[pl.DataFrame]):
    pe_lief = cast(lief.PE.Binary, lief.PE.parse(dll_path))
    print(hex(pe_lief.imagebase))
    pe_lief.remove_all_imports()
    pe_lief.optional_header.addressof_entrypoint = 0x13903

    for seg in segments:
        dll = seg["Module"][0]
        if dll is None or dll == "":
            continue

        mod = pe_lief.add_import(dll)
        for calladdr, ordinal, func, mname in seg.rows():
            if func.startswith("Ordinal#"):
                # ordinal = int(func.removeprefix("Ordinal#"))
                entry = create_32bit_ordinal_import(ordinal)
            else:
                entry = lief.PE.ImportEntry(func)
            mod.add_entry(entry)

    config = lief.PE.Builder.config_t()
    config.imports = True

    bb = lief.PE.Builder(pe_lief, config)
    bb.build()
    bb.write(str(dll_path))


def restore_iat(dll_path: Path, segments: list[pl.DataFrame]):
    pe = pefile.PE(dll_path)
    pe.full_load()

    for i, seg in enumerate(segments):
        first_thunk = int(seg["Calladdr"][0], 16)

        pe.DIRECTORY_ENTRY_IMPORT[i].struct.FirstThunk = (  # type: ignore
            first_thunk
        )

    temp = "tmp"
    pe.write(filename=temp)
    pe.close()
    shutil.move(temp, dll_path)
