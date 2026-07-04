"""
Structure parser service — CIF / POSCAR / XYZ → canonical dict.

Adapted from original Urania _review_extract for V1 tool gateway.
"""
from __future__ import annotations

import logging
import math
import re
import shlex
import time
import uuid
from typing import Optional

logger = logging.getLogger(__name__)


_ELEMENTS = {
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al", "Si",
    "P", "S", "Cl", "Ar", "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co",
    "Ni", "Cu", "Zn", "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y",
    "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn", "Sb",
    "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu",
    "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu", "Hf", "Ta", "W", "Re",
    "Os", "Ir", "Pt", "Au", "Hg", "Tl", "Pb", "Bi", "Th", "U",
}


def _split_cif_row(line: str) -> list[str]:
    """Split one simple CIF row while preserving quoted values."""
    try:
        return shlex.split(line, posix=False)
    except ValueError:
        return line.split()


def _parse_cif_float(value: str | int | float | None, default: float = 0.0) -> float:
    """Parse CIF numeric tokens such as 12.3(4), .25, or -1.2E-3."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    token = str(value).strip().strip("'\"")
    token = token.replace("−", "-")
    token = re.sub(r"\([0-9]+\)$", "", token)
    match = re.search(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?", token)
    if not match:
        return default
    try:
        return float(match.group(0))
    except ValueError:
        return default


def _infer_element_from_label(label: str, fallback: str = "X") -> str:
    """Infer a chemical element from a CIF atom label like C12, O_A, or Fe1."""
    cleaned = re.sub(r"^[^A-Za-z]+", "", str(label or ""))
    match = re.match(r"([A-Za-z]{1,2})", cleaned)
    if not match:
        return fallback
    raw = match.group(1)
    candidates = [raw[:2].capitalize(), raw[:1].capitalize()]
    for candidate in candidates:
        if candidate in _ELEMENTS:
            return candidate
    return candidates[-1] if candidates[-1] else fallback


def _lattice_vectors_from_cell(a: float, b: float, c: float, alpha: float, beta: float, gamma: float) -> list[list[float]]:
    """Build lattice vectors from cell parameters."""
    alpha_r = math.radians(alpha)
    beta_r = math.radians(beta)
    gamma_r = math.radians(gamma)
    cos_a = math.cos(alpha_r)
    cos_b = math.cos(beta_r)
    cos_g = math.cos(gamma_r)
    sin_g = math.sin(gamma_r) or 1e-12
    ax, ay, az = a, 0.0, 0.0
    bx, by, bz = b * cos_g, b * sin_g, 0.0
    cx = c * cos_b
    cy = c * (cos_a - cos_b * cos_g) / sin_g
    cz2 = c * c - cx * cx - cy * cy
    cz = math.sqrt(max(cz2, 0.0))
    return [[ax, ay, az], [bx, by, bz], [cx, cy, cz]]


def _fractional_to_cartesian(frac: list[float], vectors: list[list[float]]) -> list[float]:
    return [
        frac[0] * vectors[0][0] + frac[1] * vectors[1][0] + frac[2] * vectors[2][0],
        frac[0] * vectors[0][1] + frac[1] * vectors[1][1] + frac[2] * vectors[2][1],
        frac[0] * vectors[0][2] + frac[1] * vectors[1][2] + frac[2] * vectors[2][2],
    ]


def repair_common_cif_text(raw_cif: str) -> str | None:
    """Repair common non-standard CIF issues without needing an LLM.

    This intentionally stays conservative. It handles the cases that most often
    break lightweight parsers: missing data_ block, atom loops missing
    _atom_site_type_symbol, and numeric uncertainty parentheses.
    """
    if not raw_cif or "_atom_site_" not in raw_cif:
        return None

    changed = False
    source = raw_cif.replace("\r\n", "\n").replace("\r", "\n")
    lines = source.split("\n")
    if not any(line.strip().lower().startswith("data_") for line in lines[:20]):
        lines.insert(0, "data_repaired")
        changed = True

    repaired: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().lower() != "loop_":
            repaired.append(re.sub(r"(?<=\d)\(([0-9]+)\)(?=\s|$)", "", line))
            i += 1
            continue

        loop_start = line
        i += 1
        headers: list[str] = []
        while i < len(lines) and lines[i].strip().startswith("_"):
            headers.append(lines[i])
            i += 1

        rows: list[str] = []
        while i < len(lines):
            stripped = lines[i].strip()
            if stripped.lower() == "loop_" or stripped.lower().startswith("data_") or stripped.lower().startswith("save_"):
                break
            if stripped.startswith("_") and rows:
                break
            rows.append(lines[i])
            i += 1

        header_keys = [h.strip().split()[0].lower() for h in headers]
        is_atom_loop = any(key.startswith("_atom_site_") for key in header_keys)
        has_label = "_atom_site_label" in header_keys
        has_fract = all(key in header_keys for key in ("_atom_site_fract_x", "_atom_site_fract_y", "_atom_site_fract_z"))
        has_type = "_atom_site_type_symbol" in header_keys

        repaired.append(loop_start)
        if is_atom_loop and has_label and has_fract and not has_type:
            label_index = header_keys.index("_atom_site_label")
            for index, header in enumerate(headers):
                repaired.append(header)
                if index == label_index:
                    repaired.append("_atom_site_type_symbol")
            for row in rows:
                parts = _split_cif_row(row.strip())
                if len(parts) >= len(headers):
                    element = _infer_element_from_label(parts[label_index])
                    parts.insert(label_index + 1, element)
                    repaired.append(" ".join(re.sub(r"(?<=\d)\(([0-9]+)\)$", "", part) for part in parts))
                    changed = True
                else:
                    repaired.append(row)
        else:
            repaired.extend(headers)
            repaired.extend(re.sub(r"(?<=\d)\(([0-9]+)\)(?=\s|$)", "", row) for row in rows)

    result = "\n".join(repaired).strip() + "\n"
    return result if changed or result != raw_cif else None


def _count_atom_site_rows(text: str) -> int:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    count = 0
    i = 0
    while i < len(lines):
        if lines[i].lower() != "loop_":
            i += 1
            continue
        i += 1
        headers: list[str] = []
        while i < len(lines) and lines[i].startswith("_"):
            headers.append(lines[i].split()[0].lower())
            i += 1
        is_atom_loop = any(header.startswith("_atom_site_") for header in headers)
        while i < len(lines):
            row = lines[i].strip()
            if row.lower() == "loop_" or row.lower().startswith("data_") or row.lower().startswith("save_"):
                break
            if row.startswith("_") and count:
                break
            if is_atom_loop and row and not row.startswith("_"):
                count += 1
            i += 1
    return count


def _has_explicit_symmetry_operations(text: str) -> bool:
    lowered = text.lower()
    return any(
        key in lowered
        for key in (
            "_symmetry_equiv_pos_as_xyz",
            "_space_group_symop_operation_xyz",
            "_space_group_symop.operation_xyz",
        )
    )


# ─── LLM-assisted CIF repair ───

async def repair_cif_with_llm(
    raw_cif: str,
    model_router=None,  # ModelRouter instance, optional
) -> str | None:
    """Ask an LLM to fix/standardize a malformed CIF file.

    Returns the repaired CIF text, or None if no LLM is available.
    """
    if model_router is None:
        return None

    # Check that there's at least one configured model
    try:
        models = model_router.all_models
        if not models:
            return None
        model_name = models[0].name  # Use first available model
    except Exception:
        return None

    prompt = (
        "You are a crystallography expert. Fix the following CIF file so it can be "
        "parsed by pymatgen or any standard CIF parser. Rules:\n"
        "1. Keep ALL atom site data — do not remove or merge atoms\n"
        "2. Fix malformed _atom_site loop headers (ensure at minimum: "
        "_atom_site_label, _atom_site_type_symbol, _atom_site_fract_x, "
        "_atom_site_fract_y, _atom_site_fract_z)\n"
        "3. Fix cell parameters if obviously wrong (negative lengths, etc.)\n"
        "4. Standardize quoting and whitespace\n"
        "5. Preserve data_ block name and all symmetry/space group info\n"
        "6. Output ONLY the corrected CIF, no explanation\n\n"
        f"=== RAW CIF ===\n{raw_cif}\n=== END CIF ==="
    )

    try:
        resp = await model_router.chat(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=8192,
        )
        content = resp.get("content", "").strip()
        if not content or len(content) < 50:
            logger.warning("LLM returned empty/too-short CIF repair result")
            return None
        # Extract CIF content if wrapped in markdown code blocks
        if "```" in content:
            m = re.search(r"```(?:cif)?\s*\n(.*?)```", content, re.DOTALL)
            if m:
                content = m.group(1).strip()
        logger.info("LLM CIF repair succeeded (%d → %d chars)", len(raw_cif), len(content))
        return content
    except Exception as exc:
        logger.warning("LLM CIF repair failed: %s", exc)
        return None


def _empty_lattice() -> dict:
    return {
        "a": 0, "b": 0, "c": 0,
        "alpha": 90, "beta": 90, "gamma": 90,
        "vectors": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    }


def _empty_atom(index: int, element: str, x: float, y: float, z: float) -> dict:
    return {
        "index": index,
        "element": element,
        "cartesian": [x, y, z],
        "fractional": [0, 0, 0],
        "charge": 0,
        "mass": 0,
        "fixed": [False, False, False],
        "tag": "framework",
    }


# Covalent radii (in Å) from Cordero et al. (2008), Dalton Trans.
# Used for automatic bond detection when pymatgen is unavailable.
_COVALENT_RADII: dict[str, float] = {
    "H": 0.31, "He": 0.28, "Li": 1.28, "Be": 0.96, "B": 0.84, "C": 0.76,
    "N": 0.71, "O": 0.66, "F": 0.57, "Ne": 0.58, "Na": 1.66, "Mg": 1.41,
    "Al": 1.21, "Si": 1.11, "P": 1.07, "S": 1.05, "Cl": 1.02, "Ar": 1.06,
    "K": 2.03, "Ca": 1.76, "Sc": 1.70, "Ti": 1.60, "V": 1.53, "Cr": 1.39,
    "Mn": 1.39, "Fe": 1.32, "Co": 1.26, "Ni": 1.24, "Cu": 1.32, "Zn": 1.22,
    "Ga": 1.22, "Ge": 1.20, "As": 1.19, "Se": 1.20, "Br": 1.20, "Kr": 1.16,
    "Rb": 2.20, "Sr": 1.95, "Y": 1.90, "Zr": 1.75, "Nb": 1.64, "Mo": 1.54,
    "Tc": 1.47, "Ru": 1.46, "Rh": 1.42, "Pd": 1.39, "Ag": 1.45, "Cd": 1.44,
    "In": 1.42, "Sn": 1.39, "Sb": 1.39, "Te": 1.38, "I": 1.39, "Xe": 1.40,
    "Cs": 2.44, "Ba": 2.15, "La": 2.07, "Ce": 2.04, "Pr": 2.03, "Nd": 2.01,
    "Sm": 1.98, "Eu": 1.98, "Gd": 1.96, "Tb": 1.94, "Dy": 1.92, "Ho": 1.92,
    "Er": 1.89, "Tm": 1.90, "Yb": 1.87, "Lu": 1.87, "Hf": 1.75, "Ta": 1.70,
    "W": 1.62, "Re": 1.51, "Os": 1.44, "Ir": 1.41, "Pt": 1.36, "Au": 1.36,
    "Hg": 1.32, "Tl": 1.45, "Pb": 1.46, "Bi": 1.48, "Th": 1.75, "U": 1.70,
}


def _compute_bonds(atoms: list[dict], tolerance: float = 0.45) -> list[dict]:
    """Auto-detect bonds based on covalent radii + distance threshold.

    Returns list of {"atom1": i, "atom2": j, "order": 1} dicts.

    For very large structures (>5000 atoms), bond detection is skipped
    to avoid O(n^2) performance issues.
    """
    n = len(atoms)
    bonds: list[dict] = []

    # Skip bond computation for very large structures to avoid freezing
    MAX_ATOMS_FOR_BONDS = 5000
    if n > MAX_ATOMS_FOR_BONDS:
        logger.info(
            "Skipping bond detection for %d atoms (limit: %d)",
            n, MAX_ATOMS_FOR_BONDS,
        )
        return bonds

    for i in range(n):
        for j in range(i + 1, n):
            el_i = atoms[i]["element"]
            el_j = atoms[j]["element"]
            r_cov = _COVALENT_RADII.get(el_i, 1.5) + _COVALENT_RADII.get(el_j, 1.5)
            threshold = r_cov + tolerance

            xi, yi, zi = atoms[i]["cartesian"]
            xj, yj, zj = atoms[j]["cartesian"]
            dist = math.sqrt((xi - xj) ** 2 + (yi - yj) ** 2 + (zi - zj) ** 2)

            if dist <= threshold:
                bonds.append({"atom1": i, "atom2": j, "order": 1})

    return bonds


def _make_canonical(
    name: str,
    atoms: list[dict],
    pbc: tuple[bool, bool, bool],
    lattice: Optional[dict] = None,
    source_format: str = "xyz",
    source_text: str = "",
    space_group: Optional[str] = None,
    bonds: Optional[list[dict]] = None,
) -> dict:
    vol = 0.0
    if lattice:
        a, b, c = lattice["a"], lattice["b"], lattice["c"]
        alpha, beta, gamma = lattice["alpha"], lattice["beta"], lattice["gamma"]
        vol = (
            a * b * c * math.sqrt(
                1
                - math.cos(math.radians(alpha)) ** 2
                - math.cos(math.radians(beta)) ** 2
                - math.cos(math.radians(gamma)) ** 2
                + 2
                * math.cos(math.radians(alpha))
                * math.cos(math.radians(beta))
                * math.cos(math.radians(gamma))
            )
        )

    elements = list(set(a["element"] for a in atoms))
    counts: dict[str, int] = {}
    for atom in atoms:
        el = atom["element"]
        counts[el] = counts.get(el, 0) + 1

    def _sort_key(el: str) -> tuple[int, str]:
        if el == "C":
            return (0, "")
        if el == "H":
            return (1, "")
        return (2, el)

    formula_parts = []
    for el in sorted(counts, key=_sort_key):
        n = counts[el]
        formula_parts.append(f"{el}{n}" if n > 1 else el)
    formula = "".join(formula_parts)

    if bonds is None and len(atoms) > 0:
        bonds = _compute_bonds(atoms)

    return {
        "schemaVersion": "1.0",
        "structureId": str(uuid.uuid4()),
        "projectId": "default",
        "name": name,
        "version": 1,
        "sourceText": source_text,
        "pbc": list(pbc),
        "lattice": lattice or _empty_lattice(),
        "atoms": atoms,
        "bonds": bonds or [],
        "metadata": {
            "sourceFormat": source_format,
            "sourceText": source_text,
            "sourceFileName": name,
            "spaceGroup": space_group,
            "formula": formula,
            "density": 0,
            "volume": round(vol, 3) if vol > 0 else 0,
            "importTime": int(time.time() * 1000),
        },
    }


def detect_format(text: str, filename: str = "") -> str:
    name = filename.lower()
    if name.endswith(".cif"):
        return "cif"
    if name.endswith(".xyz"):
        return "xyz"
    if name.endswith(".mol") or name.endswith(".sdf"):
        return "sdf"
    if "poscar" in name or "contcar" in name:
        return "poscar"

    stripped = text.strip()
    head = stripped[:1000].lower()
    if (
        stripped.startswith("data_")
        or "_symmetry_space_group" in head
        or "_cell_length_a" in head
        or "_atom_site_fract_x" in head
    ):
        return "cif"
    first_line = stripped.split("\n")[0].strip()
    if first_line.lower().startswith(("poscar", "contcar")):
        return "poscar"
    try:
        int(first_line)
        return "xyz"
    except ValueError:
        pass
    return "unknown"


def parse_structure(text: str, filename: str = "") -> dict:
    fmt = detect_format(text, filename or "structure.xyz")
    try:
        import pymatgen
        parsed = _parse_with_pymatgen(text, fmt, filename)
        if fmt == "cif" and not _has_explicit_symmetry_operations(text):
            row_count = _count_atom_site_rows(text)
            if row_count and len(parsed.get("atoms") or []) != row_count:
                logger.warning(
                    "pymatgen parsed %d atoms from %d CIF atom rows without explicit symmetry; falling back to basic parser",
                    len(parsed.get("atoms") or []),
                    row_count,
                )
                return _parse_basic(text, fmt, filename)
        return parsed
    except ImportError:
        logger.warning("pymatgen not available — using basic parser")
        return _parse_basic(text, fmt, filename)
    except Exception as exc:
        logger.warning("pymatgen parser failed (%s) — using basic parser", exc)
        return _parse_basic(text, fmt, filename)


def _parse_with_pymatgen(text: str, fmt: str, filename: str) -> dict:
    from pymatgen.core import Structure
    from pymatgen.io.cif import CifParser
    from io import StringIO

    name = filename or "structure"

    parsers = {"cif": lambda: CifParser(StringIO(text)).get_structures(primitive=False)[0],
               "poscar": lambda: Structure.from_str(text, fmt="poscar"),
               "xyz": lambda: Structure.from_str(text, fmt="xyz")}
    try:
        structure = parsers.get(fmt, parsers["xyz"])()
    except Exception:
        structure = Structure.from_str(text, fmt="xyz")

    lattice_dict = _empty_lattice()
    pbc = (False, False, False)
    space_group = None

    if hasattr(structure, "lattice") and structure.lattice is not None:
        lat = structure.lattice
        lattice_dict = {
            "a": round(lat.a, 6), "b": round(lat.b, 6), "c": round(lat.c, 6),
            "alpha": round(lat.alpha, 3), "beta": round(lat.beta, 3), "gamma": round(lat.gamma, 3),
            "vectors": [
                [round(v, 6) for v in lat.matrix[0].tolist()],
                [round(v, 6) for v in lat.matrix[1].tolist()],
                [round(v, 6) for v in lat.matrix[2].tolist()],
            ],
        }
        pbc = (True, True, True)
        try:
            sg = structure.get_space_group_info()
            space_group = f"{sg[0]} ({sg[1]})" if sg else None
        except Exception:
            pass

    atoms = []
    for i, site in enumerate(structure.sites):
        coords = [round(c, 6) for c in site.coords.tolist()]
        frac = [round(f, 6) for f in site.frac_coords.tolist()]
        elem = str(site.specie.symbol) if hasattr(site.specie, "symbol") else str(site.specie)
        atoms.append({
            "index": i, "element": elem,
            "cartesian": coords, "fractional": frac,
            "charge": 0, "mass": 0,
            "fixed": [False, False, False], "tag": "framework",
        })

    return _make_canonical(
        name=name, atoms=atoms, pbc=pbc,
        lattice=lattice_dict if any(pbc) else None,
        source_format=fmt, source_text=text, space_group=space_group,
    )


def _parse_basic(text: str, fmt: str, filename: str) -> dict:
    name = filename or "structure"
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]

    if fmt == "xyz":
        try:
            natoms = int(lines[0])
        except (ValueError, IndexError):
            natoms = 0
        atom_lines = lines[2 : 2 + natoms] if len(lines) > 2 else lines[1:]
        atoms = []
        for i, line in enumerate(atom_lines):
            parts = line.split()
            if len(parts) < 4:
                continue
            elem = parts[0]
            try:
                x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
            except ValueError:
                continue
            atoms.append(_empty_atom(i, elem, x, y, z))
        return _make_canonical(name=name, atoms=atoms, pbc=(False, False, False), source_format=fmt, source_text=text)

    if fmt == "cif":
        cell_vars: dict[str, float] = {"a": 1.0, "b": 1.0, "c": 1.0, "alpha": 90.0, "beta": 90.0, "gamma": 90.0}
        for key, var in [("_cell_length_a", "a"), ("_cell_length_b", "b"), ("_cell_length_c", "c"),
                         ("_cell_angle_alpha", "alpha"), ("_cell_angle_beta", "beta"), ("_cell_angle_gamma", "gamma")]:
            m = re.search(rf"{key}\s+([^\s#]+)", text, re.IGNORECASE)
            if m:
                cell_vars[var] = _parse_cif_float(m.group(1), cell_vars[var])

        vectors = _lattice_vectors_from_cell(
            cell_vars["a"], cell_vars["b"], cell_vars["c"],
            cell_vars["alpha"], cell_vars["beta"], cell_vars["gamma"],
        )
        atoms: list[dict] = []

        i = 0
        while i < len(lines):
            if lines[i].lower() != "loop_":
                i += 1
                continue
            i += 1
            headers: list[str] = []
            while i < len(lines) and lines[i].startswith("_"):
                headers.append(lines[i].split()[0].lower())
                i += 1
            rows: list[str] = []
            while i < len(lines):
                row = lines[i].strip()
                if row.lower() == "loop_" or row.lower().startswith("data_") or row.lower().startswith("save_"):
                    break
                if row.startswith("_") and rows:
                    break
                rows.append(lines[i])
                i += 1

            if not any(header.startswith("_atom_site_") for header in headers):
                continue

            def idx(*keys: str) -> int | None:
                for key in keys:
                    lowered = key.lower()
                    if lowered in headers:
                        return headers.index(lowered)
                return None

            label_i = idx("_atom_site_label")
            type_i = idx("_atom_site_type_symbol")
            fx_i = idx("_atom_site_fract_x")
            fy_i = idx("_atom_site_fract_y")
            fz_i = idx("_atom_site_fract_z")
            cx_i = idx("_atom_site_cartn_x", "_atom_site_cart_x")
            cy_i = idx("_atom_site_cartn_y", "_atom_site_cart_y")
            cz_i = idx("_atom_site_cartn_z", "_atom_site_cart_z")

            for row in rows:
                parts = _split_cif_row(row)
                if len(parts) < max([value for value in [label_i, type_i, fx_i, fy_i, fz_i, cx_i, cy_i, cz_i] if value is not None] or [0]) + 1:
                    continue
                label = parts[label_i] if label_i is not None else f"A{len(atoms) + 1}"
                element = parts[type_i].strip("'\"") if type_i is not None else _infer_element_from_label(label)
                element = _infer_element_from_label(element, fallback=_infer_element_from_label(label))

                if fx_i is not None and fy_i is not None and fz_i is not None:
                    frac = [
                        _parse_cif_float(parts[fx_i]),
                        _parse_cif_float(parts[fy_i]),
                        _parse_cif_float(parts[fz_i]),
                    ]
                    cart = _fractional_to_cartesian(frac, vectors)
                elif cx_i is not None and cy_i is not None and cz_i is not None:
                    cart = [
                        _parse_cif_float(parts[cx_i]),
                        _parse_cif_float(parts[cy_i]),
                        _parse_cif_float(parts[cz_i]),
                    ]
                    frac = [0.0, 0.0, 0.0]
                else:
                    continue

                atoms.append({
                    "index": len(atoms),
                    "element": element,
                    "cartesian": [round(v, 6) for v in cart],
                    "fractional": [round(v, 6) for v in frac],
                    "charge": 0,
                    "mass": 0,
                    "fixed": [False, False, False],
                    "tag": "framework",
                    "label": label,
                })

        lattice = {
            "a": cell_vars["a"], "b": cell_vars["b"], "c": cell_vars["c"],
            "alpha": cell_vars["alpha"], "beta": cell_vars["beta"], "gamma": cell_vars["gamma"],
            "vectors": [[round(v, 6) for v in row] for row in vectors],
        }
        return _make_canonical(name=name, atoms=atoms, pbc=(True, True, True), lattice=lattice, source_format=fmt, source_text=text)

    logger.warning("Cannot parse format '%s' without pymatgen", fmt)
    return _make_canonical(name=name, atoms=[], pbc=(False, False, False), source_format=fmt, source_text=text)
