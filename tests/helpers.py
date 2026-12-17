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


# --- Gerçekçi omurga (N, CA, C) üretici: bilinen φ/ψ açılarıyla ---------------------------

Vec = tuple[float, float, float]

BOND_N_CA = 1.458
BOND_CA_C = 1.525
BOND_C_N = 1.329
ANGLE_N_CA_C = 111.2
ANGLE_CA_C_N = 116.2
ANGLE_C_N_CA = 121.7


def _sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec, b: Vec) -> Vec:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _unit(a: Vec) -> Vec:
    length = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    return (a[0] / length, a[1] / length, a[2] / length)


def _place(a: Vec, b: Vec, c: Vec, length: float, angle_deg: float, torsion_deg: float) -> Vec:
    """a-b-c atomlarından sonra, verilen bağ uzunluğu, açısı ve torsiyonla d atomunu yerleştirir."""
    bc = _unit(_sub(c, b))
    normal = _unit(_cross(_sub(b, a), bc))
    m = _cross(normal, bc)
    theta = math.radians(angle_deg)
    torsion = math.radians(torsion_deg)
    d_bc = -length * math.cos(theta)
    d_m = length * math.sin(theta) * math.cos(torsion)
    d_n = length * math.sin(theta) * math.sin(torsion)
    return (
        c[0] + bc[0] * d_bc + m[0] * d_m + normal[0] * d_n,
        c[1] + bc[1] * d_bc + m[1] * d_m + normal[1] * d_n,
        c[2] + bc[2] * d_bc + m[2] * d_m + normal[2] * d_n,
    )


def backbone_coordinates(phi_psi: list[tuple[float, float]]) -> list[tuple[Vec, Vec, Vec]]:
    """Her kalıntı için (N, CA, C) koordinatları. phi_psi[i] = (φ_i, ψ_i) derece cinsinden.

    İlk kalıntının φ'si ve son kalıntının ψ'si tanımsızdır (yok sayılır).
    """
    angle = math.radians(ANGLE_N_CA_C)
    n0: Vec = (0.0, 0.0, 0.0)
    ca0: Vec = (BOND_N_CA, 0.0, 0.0)
    c0: Vec = (BOND_N_CA - BOND_CA_C * math.cos(angle), BOND_CA_C * math.sin(angle), 0.0)
    residues = [(n0, ca0, c0)]
    for i in range(1, len(phi_psi)):
        n_prev, ca_prev, c_prev = residues[-1]
        psi_prev = phi_psi[i - 1][1]
        phi = phi_psi[i][0]
        n = _place(n_prev, ca_prev, c_prev, BOND_C_N, ANGLE_CA_C_N, psi_prev)
        ca = _place(ca_prev, c_prev, n, BOND_N_CA, ANGLE_C_N_CA, 180.0)
        c = _place(c_prev, n, ca, BOND_CA_C, ANGLE_N_CA_C, phi)
        residues.append((n, ca, c))
    return residues


def _atom_line(serial: int, name: str, resname: str, chain: str, resseq: int, xyz: Vec) -> str:
    x, y, z = xyz
    element = name.strip()[0]
    return (
        f"ATOM  {serial:5d} {name} {resname:>3} {chain}{resseq:4d}    "
        f"{x:8.3f}{y:8.3f}{z:8.3f}{1.0:6.2f}{20.0:6.2f}          {element:>2}"
    )


def make_backbone_pdb(
    phi_psi: list[tuple[float, float]], sequence: str | None = None, chain: str = "A"
) -> str:
    """N, CA, C atomlu, bilinen φ/ψ açılarına sahip tek zincirli sentetik PDB metni."""
    letters = sequence or "A" * len(phi_psi)
    lines: list[str] = []
    serial = 1
    for index, (n, ca, c) in enumerate(backbone_coordinates(phi_psi)):
        resname = THREE_LETTER[letters[index]]
        for name, xyz in ((" N  ", n), (" CA ", ca), (" C  ", c)):
            lines.append(_atom_line(serial, name, resname, chain, index + 1, xyz))
            serial += 1
    lines.append("TER")
    lines.append("END")
    return "\n".join(lines) + "\n"


# --- Karşılaştırma testleri için ortak veri ----------------------------------------------

DEMO_ANGLES: list[tuple[float, float]] = (
    [(0.0, 0.0)]
    + [(-57.0, -47.0)] * 5
    + [(-120.0, 130.0)] * 5
    + [(-60.0, -30.0)] * 4
    + [(0.0, 0.0)]
)
DEMO_SEQUENCE = "ACDEFGHIKLMNPQRS"  # 16 kalıntı, hepsi farklı


def rotate_translate_pdb(text: str, angle_deg: float, shift: Vec) -> str:
    """PDB metnindeki tüm atomları z ve x eksenleri etrafında döndürüp öteler (katı dönüşüm)."""
    a = math.radians(angle_deg)
    b = math.radians(25.0)
    out: list[str] = []
    for line in text.splitlines():
        if line.startswith(("ATOM  ", "HETATM")):
            x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
            x, y = math.cos(a) * x - math.sin(a) * y, math.sin(a) * x + math.cos(a) * y
            y, z = math.cos(b) * y - math.sin(b) * z, math.sin(b) * y + math.cos(b) * z
            x, y, z = x + shift[0], y + shift[1], z + shift[2]
            line = f"{line[:30]}{x:8.3f}{y:8.3f}{z:8.3f}{line[54:]}"
        out.append(line)
    return "\n".join(out) + "\n"
