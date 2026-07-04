---
name: theory-computation-workflow
description: automate and audit raspa and vasp theoretical-computation workflows for adsorption, diffusion, and porous-material calculations. use when the user asks to build or review workflows, generate bash/python scripts, prepare raspa or vasp jobs, parse literature methods into reusable protocols, monitor jobs, diagnose common failures, repair and resubmit calculations, parse outputs, compute adsorption energies or neb barriers, or write workflow-oriented course reports or group guidelines.
---

# Theory Computation Workflow

## Core principle

Use this skill to turn porous-material theoretical-computation tasks into auditable semi-automated workflows. Do not let the AI agent silently choose scientific settings. Separate **scientific decisions** from **automation actions**:

- Human decides: model, physical question, functional/force field, convergence criteria, adsorption sites, diffusion path, final mechanism.
- Agent automates: directory structure, templates, scripts, checks, parsing, status summaries, restart suggestions, plots, report drafts.

Default scope: RASPA for MC/GCMC adsorption configuration search and VASP for periodic DFT geometry optimization, adsorption energies, and CI-NEB diffusion barriers.

## Workflow decision tree

1. If the user provides a paper, SI text, or methods paragraph, extract a computational protocol first. Use `references/literature_extraction.md`.
2. If the user wants a new project workflow, build a folder-and-agent plan using `references/agent_architecture.md`.
3. If the task involves RASPA input or output, use `references/raspa_workflow.md` and scripts named `parse_raspa_output.py`.
4. If the task involves VASP adsorption energies, use `references/vasp_workflow.md` and scripts named `parse_vasp_energy.py`, `calc_adsorption_energy.py`, and `check_vasp_convergence.py`.
5. If the task involves diffusion barriers, use `references/neb_workflow.md` and script `parse_neb_barrier.py`.
6. If the task involves job monitoring, repair, or resubmission, use `references/monitoring_repair.md` and script `monitor_and_resubmit.py`.
7. If the task is for a course report or group documentation, use `references/report_writing.md`.

## Standard agent architecture

Use one main agent and specialized subagents. The main agent coordinates; subagents perform bounded, auditable tasks.

- **Main workflow agent**: translate the research goal into an execution plan; decide which subagents are needed; maintain a run log.
- **Literature-method agent**: read papers/SI/methods text and extract software, models, force fields, DFT settings, equations, convergence criteria, and workflow logic.
- **RASPA agent**: create simulation.input templates, force-field checklist, framework/guest directories, and parse adsorption or MC outputs.
- **VASP input agent**: generate INCAR/KPOINTS/POSCAR directory layouts from approved templates; never invent POTCAR availability.
- **Job monitor agent**: inspect scheduler status and output files; classify jobs as pending/running/converged/failed/needs-review.
- **Repair agent**: suggest minimal repairs for known recoverable failures; require human approval before changing scientific parameters.
- **Parser agent**: extract energies, convergence flags, adsorption energies, NEB barriers, and write CSV/JSON summaries.
- **Report agent**: generate methods text, tables, figures, and course-report sections from logged workflows.

## Safety and audit rules

- Never overwrite raw calculation outputs. Write derived files under `analysis/`, `parsed/`, or timestamped directories.
- Never delete calculation directories automatically.
- Never change scientific settings such as functional, `IVDW`, `ENCUT`, `KPOINTS`, force field, charges, or NEB path without explicitly reporting the change.
- For HPC resubmission, produce the command or use `--dry-run` by default unless the user explicitly asks to submit.
- Treat AI-generated scripts as drafts until tested on a small directory.
- Record every generated workflow in `workflow_log.md` or `metadata.yaml`.

## Canonical RASPA to VASP workflow

Use this sequence for porous-material adsorption and diffusion studies:

1. **Literature extraction**: extract reported force field, charge model, MC cycles, supercell, DFT functional, cutoff, k-points, and energy definitions.
2. **RASPA search**: use canonical MC or GCMC to locate plausible adsorption sites with framework LJ parameters, framework charges, guest force field, Ewald electrostatics, equilibration cycles, and production cycles.
3. **Structure transfer**: convert selected RASPA adsorption configurations into VASP-ready structures; preserve guest orientation and adsorption-site labels.
4. **VASP optimization**: optimize host, guest, and host+guest using consistent settings.
5. **Adsorption energy**: compute `Eads = E(host+guest) - E(host) - E(guest)` and state sign convention.
6. **Diffusion barrier**: if separation is kinetic, generate CI-NEB path between optimized adsorption sites and compute `Ea = E_TS - E_IS`.
7. **Monitoring and repair**: classify errors; apply only reversible technical repairs automatically; ask before scientific changes.
8. **Reporting**: write methods, tables, and a mechanism-oriented interpretation.

## Output patterns

When the user asks for a workflow, provide:

1. folder tree;
2. agent roles;
3. step-by-step workflow;
4. scripts to run;
5. parameter checklist;
6. validation checklist;
7. expected outputs.

When the user asks for a script, provide executable code plus usage examples and explain required folder layout.

When the user asks for a course report section, write in academic style and emphasize that AI assists workflow automation rather than replacing physical models or researcher judgment.

## Bundled scripts

- `scripts/generate_project_skeleton.py`: create a RASPA/VASP workflow folder skeleton with logs and templates.
- `scripts/parse_vasp_energy.py`: extract final TOTEN and convergence hints from OUTCAR/OSZICAR.
- `scripts/calc_adsorption_energy.py`: compute adsorption energies from host, guest, and host_guest energies.
- `scripts/check_vasp_convergence.py`: batch check VASP job status.
- `scripts/parse_neb_barrier.py`: parse NEB image energies and compute barrier.
- `scripts/parse_raspa_output.py`: extract common RASPA loading/energy values from text outputs.
- `scripts/extract_methods_from_text.py`: heuristic extractor for computational-method paragraphs.
- `scripts/monitor_and_resubmit.py`: monitor VASP folders and prepare dry-run resubmission commands.

Always inspect script help with `python <script> --help` before using on user data.
