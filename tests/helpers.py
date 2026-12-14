"""Testler iÃƒÂ§in sentetik PDB ÃƒÂ¼reticisi ve ortak yardÃ„Â±mcÃ„Â± fonksiyonlar."""

from __future__ import annotations

import math

THREE_LETTER_CODES: dict[str, str] = {
    "A": "ALA",
    "C": "CYS",
    "D": "ASP",
    "E": "GLU",
    "F": "PHE",
    "G": "GLY",
    "H": "HIS",
    "I": "ILE",
    "K": "LYS",
    "L": "LEU",
    "M": "MET",
    "N": "ASN",
    "P": "PRO",
    "Q": "GLN",
    "R": "ARG",
    "S": "SER",
    "T": "THR",
    "V": "VAL",
    "W": "TRP",
    "Y": "TYR",
}


def build_synthetic_pdb(
    sequence: str = "ACDEFGHIKLMNPQRSTVWY",
    chain_id: str = "A",
    title: str = "SYNTHETIC TEST PROTEIN",
    method: str = "X-RAY DIFFRACTION",
    resolution: float | None = 1.85,
    include_water: bool = True,
    omit_ca_indices: set[int] | None = None,
) -> str:
    """Verilen amino asit dizisi iÃƒÂ§in geÃƒÂ§erli biÃƒÂ§imde sentetik PDB metni ÃƒÂ¼retir.

    Her kalÃ„Â±ntÃ„Â± iÃƒÂ§in gerÃƒÂ§ekÃƒÂ§i omurga atomlarÃ„Â± (N, CA, C, O) yaklaÃ…Å¸Ã„Â±k 3.8 Ãƒâ€¦ aralÃ„Â±kla
    sarmal benzeri bir yÃƒÂ¶rÃƒÂ¼ngeye yerleÃ…Å¸tirilir.
    """
    omit_set = omit_ca_indices or set()
    lines: list[str] = [
        "HEADER    TEST PROTEIN                            01-JAN-26   9TST",
        f"TITLE     {title}",
        f"EXPDTA    {method}",
    ]
    if resolution is not None:
        lines.append(f"REMARK   2 RESOLUTION.    {resolution:5.2f} ANGSTROMS.")

    atom_serial = 1
    for idx, aa_one in enumerate(sequence, start=1):
        res_name = THREE_LETTER_CODES.get(aa_one.upper(), "ALA")
        angle = idx * 1.75
        ca_x = 5.0 * math.cos(angle)
        ca_y = 5.0 * math.sin(angle)
        ca_z = idx * 1.5

        backbone_atoms = [
            ("N", ca_x - 1.2, ca_y - 0.5, ca_z - 0.4, "N"),
            ("CA", ca_x, ca_y, ca_z, "C"),
            ("C", ca_x + 1.2, ca_y + 0.4, ca_z + 0.3, "C"),
            ("O", ca_x + 1.5, ca_y + 1.4, ca_z + 0.5, "O"),
        ]

        for atom_name, x, y, z, element in backbone_atoms:
            if atom_name == "CA" and idx in omit_set:
                continue
            lines.append(
                f"ATOM  {atom_serial:5d}  {atom_name:<3s} {res_name:>3s} {chain_id:1s}"
                f"{idx:4d}    {x:8.3f}{y:8.3f}{z:8.3f}  1.00 20.00           {element:>2s}"
            )
            atom_serial += 1

    lines.append(
    last_res = THREE_LETTER_CODES.get(sequence[-1], "ALA")
    lines.append(f"TER   {atom_serial:5d}      {last_res:>3s} {chain_id:1s}{len(sequence):4d}")
    )
    atom_serial += 1

    if include_water:
        lines.append(
            f"HETATM{atom_serial:5d}  O   HOH {chain_id:1s}{len(sequence) + 1:4d}    "
            f"  12.000  12.000  12.000  1.00 30.00            O"
        )

    lines.append("END")
    return "\n".join(lines) + "\n"
