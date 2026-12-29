---
name: theory-computation-workflow
description: Plan, run or audit RASPA, VASP and CI-NEB workflows for porous materials, extract literature settings, diagnose jobs and interpret adsorption energies and barriers.
---

# Theory computation workflow

Start with the requested result and existing files. Choose the model, comparisons and checks that resolve the scientific question. Reuse compatible outputs, run independent tasks together when useful, and adapt the plan to convergence and evidence. A request to parse results can start with the files. A planning request can finish with a protocol.

## Choose the relevant evidence

- For a paper or SI, use [literature extraction](references/literature_extraction.md) and `scripts/extract_methods_from_text.py`. Check extracted values against the source and distinguish reported settings from proposed ones.
- For adsorption, use the [RASPA guide](references/raspa_workflow.md). Check framework activation, site types, guest parameters, charge balance, supercell, ensemble, equilibration and sampling. Parse with `scripts/parse_raspa_output.py`. Preserve guest orientation and site labels during transfer.
- For DFT, use the [VASP guide](references/vasp_workflow.md), `scripts/check_vasp_convergence.py` and `scripts/parse_vasp_energy.py`. Match host, guest and combined calculation settings. Use `scripts/calc_adsorption_energy.py` for Eads = E(host+guest) − E(host) − E(guest), negative for exothermic adsorption. Keep licensed POTCAR files local.
- For diffusion, check endpoint identity, periodic images, image continuity and saddle convergence using the [NEB guide](references/neb_workflow.md). `scripts/parse_neb_barrier.py` extracts the energy profile. The forward barrier is E_TS − E_IS.
- For a failed job, use [monitoring and repair](references/monitoring_repair.md) and `scripts/monitor_and_resubmit.py`. Check the scheduler before retrying. Preserve raw outputs and use a new attempt for a repair. Respect the host's authorization for submissions and scientific changes.

For a new project, `scripts/generate_project_skeleton.py` provides directories and logs. Use [role descriptions](references/agent_architecture.md) for optional handoffs and [report guidance](references/report_writing.md) for a report. Keep the run record in `workflow_log.md` or `metadata.yaml` with input provenance, units, parameter choices, changes, commands and convergence. Provide the scripts or results the user requested.
