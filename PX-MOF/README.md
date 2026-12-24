# PX-MOF

**Generate several periodic metal–organic framework candidates from a metal and one or more linkers.** PX-MOF samples typed periodic graphs without requiring a net name, a parent CIF or unit-cell parameters. It exposes both a Python API and a command-line interface.

[中文使用说明](README.zh-CN.md) · [Examples](examples) · [Search algorithm](src/pxmof/search.py) · [Tests](tests)

## Install and try

Use Python 3.10+ in a virtual environment. Run these commands inside the directory containing this README and pyproject.toml.

```bash
python -m pip install .
px-mof --list
px-mof --metal Zn --ligand BDC --ligand BIPY -o runs/zn-mixed
px-mof examples/zinc.json -o runs/zn-bdc
```

Each run needs a fresh output path. The base install uses NumPy, SciPy, RDKit and ASE. No training data, external services, GPU or model weights are needed.

```python
from pxmof import generate

rows = generate({
    "metal": "Zn",
    "ligands": {"BDC": None, "pillar": {
        "smiles": "n1ccc(-c2ccncc2)cc1", "mode": "pyridyl"
    }},
    "max_nodes": 1, "dims": [2, 3], "seed": 42
}, "runs/from-python")
for row in rows:
    print(row["id"], row["node"], row["dimension"], row["packing"])
```

### What constitutes a candidate?

For Zn with terephthalate (BDC), the one-node example can produce a Zn₂ paddlewheel layer with several stacking choices, a Zn₄O 3D framework and a translated double network. Enumeration counts include packing variants and possible symmetry-equivalent cells. A small port mismatch measures geometric closure only. Check connectivity, chemistry, dispersion and stability independently before using an output as a structural assignment.

| Example | Search scope | Candidates in one CPU run |
|---|---|---:|
| [zinc](examples/zinc.json) | Zn + BDC, 2D and 3D | 5 |
| [mixed](examples/mixed.json) | Zn + BDC + 4,4′-bipyridine | 4 |
| [azolate](examples/azolate.json) | tetrahedral Zn + 2-methylimidazolate | 1 |
| [custom](examples/custom.json) | Cu + a SMILES dicarboxylic acid | 3 |
| [cobalt](examples/cobalt.json) | Co + BDC | 3 |

Reference run on Linux, Python 3.12, NumPy 2.3.5, SciPy 1.17.0, ASE 3.30.0 and RDKit 2026.09.3. Numerical ties and conformers can change across platforms. These counts test execution, not prediction accuracy.

## Input reference

| Key | Meaning |
|---|---|
| metal | One of Zn, Cu, Co in a formal +2 state |
| ligands | Map from unique local names to null (built-in), a neutral carboxylic acid SMILES, or a typed object. All listed ligands must occur. |
| nodes | Optional subset of the metal-specific list below. One node type is chosen per branch. |
| counts | Inclusive positive integer ranges per network cell, e.g. `{"node":[1,2],"BDC":[2,3]}`. Node counts refer to clusters, not metal atoms. |
| max_nodes | Default upper bound for node count, 2. Default ligand count range is 1–6 per species. |
| conformers | Up to this many converged conformers per ligand, default 1. Each combination uses a single conformer per species. |
| dims | Subset of [2,3], the rank of the coordination network before packing |
| packing | 2D accepts slip, double and flip. 3D accepts bulk and pair. All are tried by default. |
| samples, budget, seed | Graph draws per composition and rank (60), maximum shortlisted graphs (12), graph RNG seed (42) |
| max_gap | Upper bound for the largest virtual port separation in Å, default 0.30 |

Zn supports Zn_mono, Zn_chelate, Zn2, Zn2N2, Zn4O and Zn_tet. Cu supports Cu2 and Cu2N2. Co supports Co_mono, Co_chelate, Co2 and Co2N2. Suffix 2N2 denotes a paddlewheel with two axial N donors. The mono and chelate choices bind two carboxylates and two nitrogen donors per metal. Zn_tet pairs with the special built-in MeIm. Co shares initial geometric priors with Zn and requires separate validation.

Typed input takes `smiles`, `mode` (bridge, pyridyl, amine) and optional zero-based RDKit `donor_indices`. For bridge, select carbon atoms directly attached to the carboxyl carbon. For N donors, select the nitrogen atoms themselves. Use connected neutral molecules with at least two matched groups. The patterns for aromatic N and tertiary N are broad. Inspect selected sites for chemical suitability. A single ligand cannot mix donor classes in this interface.

## How it works

1. Embed neutral linkers with ETKDGv3 and optimize using MMFF94 or UFF. Transfer selected carboxyl groups to the metal fragment to avoid double counting. Each transferred acid contributes one negative formal charge to the ligand ledger. N donor arms are neutral.
2. Enumerate integer compositions satisfying formal charge and typed port conservation. A connected quotient graph must have at least as many independent cycles as the requested dimension.
3. Pair compatible ports, choose a spanning-tree gauge and assign integer lattice shifts to the chords. Fit harmonic centers and score their angular mismatch. The search is bounded and stochastic. Coordination sequences provide approximate redundancy filtering.
4. Assign ports and solve for rigid rotations using analytic gradients. For fixed rotations the translations and lattice satisfy a linear least-squares problem. The solver eliminates them with a cached pseudoinverse. Search axial rotations for two-port fragments where cell size permits.
5. Check periodic bond images, additional bonds and short contacts. The short-contact check uses 0.80 times the sum of van der Waals radii outside three graph bonds. It is a heuristic. Test a small set of translations and layer spacings, keeping the first passing variant for each packing mode. A pair requires a short-cycle linking witness in the initial straight-edge embedding. Verify interpenetration again on the final atomistic model.

## Output and interpretation

* `summary.csv` lists candidates by closure residual (rounded to 8 decimals), then initial angular loss. There is no learned likelihood or free energy.
* `input.json`, `versions.json` and `audit.json` record effective settings, versions and per-branch search outcomes. Empty audit means no compatible composition. The CLI returns 0 for candidates, 1 for an empty search and 2 for input errors.
* Each candidate contains a P1 CIF for viewing, an unwrapped extended XYZ for computation, and JSON metadata. Atom indices are zero-based. Bond rows [i,j,h,k,l] connect i to j shifted by [h,k,l] times the row-vector cell in the **extended XYZ**. Wrapping a CIF changes the image offsets. Graph edges and slot counts describe one copy. Atomic bonds cover all copies.

Results omit solvent, defects, mixed oxidation states, electrostatics, thermal disorder, force-field relaxation of the framework and experimental phase selection. No candidates within a budget does not rule out a material.

## Development

```bash
python -m pip install -e '.[test,diff]'
python -m pytest -q
```

The optional JAX layer in [diff.py](src/pxmof/diff.py) differentiates fixed assignments only. Tests exercise port gradients, CIF round trips, periodic image checks, charge conservation, reproducibility and the translation rank of atomic graphs. The package includes N16 and N409 building blocks from PORMAKE 0.2.3 under the [upstream MIT license](PORMAKE_LICENSE.md).
