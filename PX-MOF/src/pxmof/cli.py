"""Command line entry point for PX-MOF."""

import argparse
import json
from pathlib import Path

from .chemistry import catalog
from .solver import generate


def main():
    p = argparse.ArgumentParser(
        description="Generate periodic MOF hypotheses from metal and ligands"
    )
    p.add_argument("input", type=Path, nargs="?", help="JSON configuration")
    p.add_argument("--metal", choices=["Zn", "Cu", "Co"])
    p.add_argument(
        "--ligand",
        action="append",
        help="repeat for mixed ligands; use --list for names",
    )
    p.add_argument("--list", action="store_true", help="list built-in linkers")
    p.add_argument("-o", "--out", type=Path, default=Path("runs/candidates"))
    args = p.parse_args()
    if args.list:
        print(*sorted(catalog()), "MeIm (Zn only)")
        return 0
    if args.input and (args.metal or args.ligand):
        p.error("choose either a JSON input or metal and ligand names")
    if not args.input and not (args.metal and args.ligand):
        p.error("supply a JSON file or --metal and --ligand")
    try:
        config = (
            json.loads(args.input.read_text(encoding="utf8"))
            if args.input
            else dict(metal=args.metal, ligands=dict.fromkeys(args.ligand))
        )
        rows = generate(config, args.out)
    except (OSError, ValueError, TypeError, KeyError) as err:
        p.error(str(err))
    print(f"{len(rows)} candidates in {args.out}")
    if not rows:
        print(
            "No feasible candidate under this search budget. Check input.json and audit.json."
        )
        return 1
    return 0
