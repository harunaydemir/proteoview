"""Testler için sentetik PDB üretici."""

import math

THREE_LETTER = {
    "A": "ALA",
    "R": "ARG",
    "N": "ASN",
    "D": "ASP",
    "C": "CYS",
    "Q": "GLN",
    "E": "GLU",
    "G": "GLY",
    "H": "HIS",
    "I": "ILE",
    "L": "LEU",
    "K": "LYS",
    "M": "MET",
    "F": "PHE",
    "P": "PRO",
    "S": "SER",
    "T": "THR",
    "W": "TRP",
    "Y": "TYR",
    "V": "VAL",
}


def _ca_line(serial: int, resname: str, chain: str, resseq: int, xyz: tuple[float, ...]) -> str:
    x, y, z = xyz
    return (
        f"ATOM  {serial:5d}  CA  {resname:>3} {chain}{resseq:4d}    "
        f"{x:8.3f}{y:8.3f}{z:8.3f}{1.0:6.2f}{20.0:6.2f}           C"
    )


def make_pdb(chains: dict[str, str]) -> str:
    """Her zincir için yalnızca Cα atomlu, sarmal benzeri sentetik PDB metni üretir.

    `chains`: {zincir_kimliği: tek_harfli_dizi}, ör. {"A": "ACDEF", "B": "GHIKL"}.
    Ardışık Cα atomları yaklaşık 3.8 Å aralıklıdır.
    """
    lines: list[str] = []
    serial = 1
    for chain_id, sequence in chains.items():
        for i, letter in enumerate(sequence):
            angle = math.radians(100 * i)
            xyz = (2.3 * math.cos(angle), 2.3 * math.sin(angle), 1.5 * i)
            lines.append(_ca_line(serial, THREE_LETTER[letter], chain_id, i + 1, xyz))
            serial += 1
        lines.append("TER")
    lines.append("END")
    return "\n".join(lines) + "\n"
