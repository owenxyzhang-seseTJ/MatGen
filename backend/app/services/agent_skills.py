"""Domain skill selection for the MatGen agent harness.

This is a deliberately small DeerFlow-style skill layer: the planner still has
access to every backend tool, but the prompt only receives task-relevant
guidance and a compact tool subset.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class AgentSkill:
    name: str
    slash: str
    description: str
    tool_names: tuple[str, ...]
    instructions: str
    keywords: tuple[str, ...]


ALWAYS_AVAILABLE_TOOLS = {
    'ask_clarification',
    'read_cif',
    'get_scene_state',
    'dispatch_subagent',
}

COMPUTE_HPC_TOOLS = (
    'list_hpc_compute_presets',
    'prepare_cp2k_workflow',
    'prepare_lammps_workflow',
    'prepare_gaussian_workflow',
    'submit_hpc_compute_workflow',
    'fetch_hpc_compute_results',
    'parse_cp2k_output',
    'parse_lammps_output',
    'parse_gaussian_output',
)


SKILLS: dict[str, AgentSkill] = {
    'plan': AgentSkill(
        name='plan',
        slash='/plan',
        description='Arbor-style structured computation plan with step decomposition, hypotheses, evidence tracking, and memory backpropagation.',
        tool_names=(
            'decompose_plan',
            'get_plan',
            'list_project_plans',
            'record_plan_step',
            'backpropagate_plan',
            'read_cif',
            'configure_local_raspa3',
            'assign_pacmof_charges',
            'build_raspa3_isotherm_inputs',
            'run_raspa3_isotherm',
            'parse_raspa3_isotherm',
            'prepare_vasp_adsorption_workflow',
            'calc_adsorption_energy',
            'edit_cif_with_llm','generate_crystal','generate_amorphous','generate_slab','generate_molecule','generate_interface','pack_molecules',
            'export_edited_cif',
            'import_literature_pdf',
            'extract_compute_recipe',
            'apply_compute_recipe',
            'web_search',
            'search_memories',
            'save_memory',
            'list_memory_types',
            'consolidate_memories',
            'iterate_solution',
            'ask_clarification',
        ),
        instructions=(
            'Use this skill for structured computation planning following an Arbor-style lifecycle: '
            '1. CONTRACT - define the goal, metric, and constraints before decomposing. '
            '2. DECOMPOSE - call decompose_plan with a clear goal and structured steps. '
            'Each step needs: title, mechanism, hypothesis, observable, and conflicts. '
            '3. EXECUTE - run each step using the appropriate tool. After each step, '
            'call record_plan_step to update status and evidence. '
            '4. BACKPROPAGATE - after all steps complete, call backpropagate_plan '
            'to persist success/failure insights as procedural project memory. '
            'Always check project memories before proposing a new plan. '
            'If memory says a similar plan previously failed, the new plan must address '
            'the identified failure mode.'
        ),
        keywords=( 'plan', 'step', 'decompose', '执行', '执行计划', 'workflow', 'pipeline', '流程', '规划', 'funnel' ),
    ),
    'raspa-isotherm': AgentSkill(
        name='raspa-isotherm',
        slash='/raspa',
        description='RASPA3 adsorption isotherm workflow, including charge assignment, input generation, remote Slurm execution, and parsing.',
        tool_names=(
            'read_cif',
            'configure_local_raspa3',
            'assign_pacmof_charges',
            'build_raspa3_isotherm_inputs',
            'run_raspa3_isotherm',
            'parse_raspa3_isotherm',
            'fetch_raspa3_isotherm_results',
            'test_ssh_connection',
            'check_slurm_job',
            'fetch_slurm_output',
            'ask_clarification',
        ),
        instructions=(
            'Use this skill for GCMC/RASPA adsorption isotherms. '
            'Generate or validate inputs before any real run. '
            'Real local simulation and SSH/Slurm submission require confirmation. '
            'If local RASPA3 is missing, call configure_local_raspa3 with action=check, then action=install only after confirmation; source install uses https://github.com/iRASPA/RASPA3.git by default. '
            'If molecule, temperature, pressure range, charge method, or execution target is missing, ask a concise clarification.'
        ),
        keywords=('raspa', 'gcmc', 'isotherm', 'adsorption', '等温线', '吸附', 'pressure', 'bar', '77 k', '77k'),
    ),
    'vasp-adsorption-energy': AgentSkill(
        name='vasp-adsorption-energy',
        slash='/vasp',
        description='VASP host/guest/site input preparation, output parsing, convergence checks, and adsorption-energy bookkeeping.',
        tool_names=(
            'read_cif',
            'prepare_vasp_adsorption_workflow',
            'parse_vasp_energy',
            'check_vasp_convergence',
            'calc_adsorption_energy',
            'package_vasp_hpc_job',
            'test_ssh_connection',
            'submit_slurm_job',
            'check_slurm_job',
            'fetch_slurm_output',
            'ask_clarification',
        ),
        instructions=(
            'Use this skill for DFT/VASP adsorption energy. '
            'Never read or emit POTCAR content. Generate generate_potcar.sh only. '
            'Use Eads = E(host+guest) - E(host) - E(guest); negative means stable/exothermic. '
            'HPC upload/submission/cancel/restart must be confirmed.'
        ),
        keywords=('vasp', 'dft', 'adsorption energy', '吸附能', 'toten', 'incar', 'kpoints', 'potcar'),
    ),
    'cif-editing': AgentSkill(
        name='cif-editing',
        slash='/cif-edit',
        description='CIF repair, atom selection, versioned atom edits, and GenMat Viewer synchronization.',
        tool_names=(
            'read_cif',
            'get_scene_state',
            'select_atoms',
            'measure_distance',
            'check_host_guest_contact',
            'recommend_adsorption_candidates',
            'edit_cif_with_llm','generate_crystal','generate_amorphous','generate_slab','generate_molecule','generate_interface','pack_molecules',
            'update_atom_position',
            'replace_atom_element',
            'delete_atom',
            'add_atom',
            'export_edited_cif',
            'ask_clarification',
        ),
        instructions=(
            'Use this skill for structure viewing, atom selection, CIF repair, and atom-level edits. '
            'Edits must be versioned and must not overwrite the imported structure. '
            'Require an explicit atom selector; if several atoms match, ask for confirmation or clarification.'
        ),
        keywords=('cif', 'atom', 'element', 'replace', 'delete atom', 'move atom', '原子', '结构', 'viewer', '晶胞', '修正'),
    ),
    'literature-parameter-extraction': AgentSkill(
        name='literature-parameter-extraction',
        slash='/literature',
        description='PDF literature parsing and compute recipe extraction for RASPA/VASP reproduction.',
        tool_names=(
            'import_literature_pdf',
            'extract_compute_recipe',
            'apply_compute_recipe',
            'ask_clarification',
        ),
        instructions=(
            'Use this skill when the user wants to reproduce a paper or extract computational parameters. '
            'Extract parameters with citations/page snippets and save a compute_recipe. '
            'Do not run computations directly from a PDF; apply the recipe to draft a workflow and show missing fields.'
        ),
        keywords=('paper', 'pdf', 'literature', 'recipe', '文献', '论文', '复现', '参数', 'method', '方法'),
    ),
    'hpc-slurm': AgentSkill(
        name='hpc-slurm',
        slash='/hpc',
        description='SSH/Slurm connection testing, CP2K/LAMMPS/Gaussian workflow packaging, submission, monitoring, cancellation, and fetch.',
        tool_names=(
            'test_ssh_connection',
            'submit_slurm_job',
            'check_slurm_job',
            'fetch_slurm_output',
            'cancel_slurm_job',
            'run_raspa3_isotherm',
            'package_vasp_hpc_job',
            *COMPUTE_HPC_TOOLS,
            'ask_clarification',
        ),
        instructions=(
            'Use this skill for SSH/Slurm operations on configured persistent hosts. '
            'For CP2K, LAMMPS, and Gaussian workflows, list presets or prepare draft inputs before submission. '
            'Treat MOF/COF preset parameters as draft defaults, not validated scientific settings. '
            'Support jump hosts when configured. Submit, cancel, restart, or overwrite only after explicit confirmation.'
        ),
        keywords=('ssh', 'slurm', 'hpc', 'tongjihpc', '提交', '作业', 'sbatch', 'squeue', 'cp2k', 'lammps', 'gaussian', '高斯', 'mof', 'cof'),
    ),
    'research': AgentSkill(
        name='research',
        slash='/research',
        description='Arbor-inspired materials-computation research mode with Idea Tree, project memory, experiments, and reports.',
        tool_names=(
            'create_research_run',
            'run_research_cycle',
            'dispatch_research_node',
            'generate_research_report',
            'read_cif',
            'get_scene_state',
            'import_literature_pdf',
            'extract_compute_recipe',
            'apply_compute_recipe',
            'configure_local_raspa3',
            'build_raspa3_isotherm_inputs',
            'run_raspa3_isotherm',
            'parse_raspa3_isotherm',
            'prepare_vasp_adsorption_workflow',
            'calc_adsorption_energy',
            'test_ssh_connection',
            'check_slurm_job',
            'fetch_slurm_output',
            'web_search',
            'search_memories',
            'save_memory',
            'list_memory_types',
            'consolidate_memories',
            'iterate_solution',
            'ask_clarification',
        ),
        instructions=(
            'Use this skill for long-running materials-computation research tasks that need hypothesis trees, comparisons, or optimization. '
            'Before proposing new work, read project memories: explicit notes, best practices, positive insights, and negative insights. '
            'Use create_research_run for a new objective, run_research_cycle to generate Idea Tree hypotheses, dispatch_research_node to record validation evidence, and generate_research_report to finish. '
            'Create or continue a research run, maintain hypotheses as Idea Tree nodes, and write every key hypothesis/result back to project memory. '
            'Negative insights are warnings, not hard blocks; if the user insists, explain the known failure and request confirmation for expensive repetition.'
        ),
        keywords=('research', 'arbor', 'idea tree', 'hypothesis', 'optimize', '优化', '研究', '假设', '比较', '复现', '长期', '搜索最佳', 'best practice'),
    ),
    'general': AgentSkill(
        name='general',
        slash='/all',
        description='Full-mode MatGen agent with ALL tools: VASP DFT, RASPA3 GCMC, CP2K, LAMMPS, Gaussian, CIF editing, literature, and HPC/Slurm.',
        tool_names=(
            'read_cif',
            'get_scene_state',
            'select_atoms',
            'measure_distance',
            'check_host_guest_contact',
            'recommend_adsorption_candidates',
            'edit_cif_with_llm','generate_crystal','generate_amorphous','generate_slab','generate_molecule','generate_interface','pack_molecules',
            'update_atom_position',
            'replace_atom_element',
            'delete_atom',
            'add_atom',
            'export_edited_cif',
            'configure_local_raspa3',
            'assign_pacmof_charges',
            'build_raspa3_isotherm_inputs',
            'run_raspa3_isotherm',
            'parse_raspa3_isotherm',
            'fetch_raspa3_isotherm_results',
            'prepare_vasp_adsorption_workflow',
            'parse_vasp_energy',
            'check_vasp_convergence',
            'calc_adsorption_energy',
            'package_vasp_hpc_job',
            *COMPUTE_HPC_TOOLS,
            'test_ssh_connection',
            'submit_slurm_job',
            'check_slurm_job',
            'fetch_slurm_output',
            'cancel_slurm_job',
            'import_literature_pdf',
            'extract_compute_recipe',
            'apply_compute_recipe',
            'web_search',
            'search_memories',
            'save_memory',
            'list_memory_types',
            'consolidate_memories',
            'iterate_solution',
            'ask_clarification',
        ),
        instructions=(
            'You are a general computational materials science agent with ALL tools available.\n'
            'Supported workflows:\n'
            '  • Web search: search the internet for up-to-date information, literature, or data\n'
            '  • VASP DFT: relax, static, DOS, adsorption-energy calculations (host/guest/site)\n'
            '  • RASPA3: GCMC adsorption isotherms, PACMOF charge assignment, local/remote execution\n'
            '  • CP2K: MOF/COF periodic DFT, adsorption-energy drafts, AIMD, and HPC parsing\n'
            '  • LAMMPS: MOF/COF non-reactive MD, diffusion/MSD, ReaxFF draft setup, and HPC parsing\n'
            '  • Gaussian/高斯: cluster, linker, ONIOM, and optional PBC draft inputs for HPC\n'
            '  • Structure: CIF reading, editing, atom selection, distance measurement, export\n'
            '  • Literature: PDF parameter extraction, compute recipe application\n'
            '  • HPC: SSH/Slurm job submission, monitoring, cancellation\n\n'
            'Choose the appropriate workflow based on the user request. '
            'If the request is ambiguous, ask for clarification before proceeding.'
        ),
        keywords=('vasp', 'dft', 'raspa', 'gcmc', 'cp2k', 'lammps', 'gaussian', '高斯', 'mof', 'cof', '计算', '模拟', 'general', 'all'),
    ),
}


def select_skill(message: str, context: dict | None = None) -> AgentSkill:
    """Select a domain skill using slash activation first, then keyword scoring."""
    context = context or {}
    explicit = context.get('activeSkill') or context.get('active_skill')
    if explicit and explicit in SKILLS:
        return SKILLS[explicit]

    text = (message or '').strip().lower()
    if text.startswith('/arbor'):
        return SKILLS["research"]
    if text.startswith('/plan'):
        return SKILLS["plan"]
    for skill in SKILLS.values():
        if text.startswith(skill.slash):
            return skill

    best = SKILLS['general']
    best_score = 0
    for skill in SKILLS.values():
        score = sum(1 for keyword in skill.keywords if keyword.lower() in text)
        if score > best_score:
            best = skill
            best_score = score

    if best_score == 0 and (context.get('activeLiteratureId') or context.get('active_literature_id')):
        return SKILLS['literature-parameter-extraction']
    if best_score == 0 and (context.get('executionTarget') or context.get('execution_target')) == 'ssh_slurm':
        return SKILLS['hpc-slurm']
    return best


def strip_slash_command(message: str, skill: AgentSkill) -> str:
    text = message or ''
    if skill.name == 'research' and text.strip().lower().startswith('/arbor'):
        return text.strip()[len('/arbor'):].strip() or text
    if skill.name == 'plan' and text.strip().lower().startswith('/plan'):
        return text.strip()[len('/plan'):].strip() or text
    if text.strip().lower().startswith(skill.slash):
        return text.strip()[len(skill.slash):].strip() or text
    return text


def filter_tool_schemas(tool_schemas: Iterable[dict], skill: AgentSkill) -> list[dict]:
    allowed = set(skill.tool_names) | ALWAYS_AVAILABLE_TOOLS
    filtered = []
    for schema in tool_schemas:
        name = ((schema or {}).get('function') or {}).get('name')
        if name in allowed:
            filtered.append(schema)
    return filtered
