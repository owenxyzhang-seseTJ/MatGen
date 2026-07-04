"""Prompt builder for the MatGen mini-DeerFlow harness."""
from __future__ import annotations

import json


class PromptBuilder:
    """Build structured, stage-aware planner prompts."""

    SOURCE_PRIORITIES = (
        'Evidence and web search policy: prefer authoritative sources in this order: '
        'peer-reviewed articles and supplementary information, official code/manual documentation '
        '(VASP, RASPA, CP2K, LAMMPS, Gaussian, ASE, pymatgen/atomate/Materials Project), '
        'then MOF/COF force-field databases and reputable project repositories. '
        'For current web facts or repository behavior, use the web_search tool instead of memory. '
        'The web_search tool uses DuckDuckGo/Bing to search the internet — it is always available. '
        'Search first, then cite or summarize the source and record unresolved uncertainty.'
    )

    SCIENCE_BOUNDARIES = (
        'Scientific boundaries: separate literature-backed facts, user-provided assumptions, and automation defaults. '
        'Never invent values for functional, dispersion correction, ENCUT, k-points, force threshold, charge model, '
        'basis/potential, force-field coefficients, ReaxFF parameter files, Gaussian charge/multiplicity, '
        'temperature, pressure range, framework supercell, adsorbate loading, or Slurm resources. '
        'If the value is absent, ask for it or propose a conservative draft explicitly labeled as a draft.'
    )

    WORKFLOW_CANON = (
        'Canonical theory-computation workflow: '
        '1) inspect the current structure and metadata; '
        '2) identify the scientific task (CIF edit, literature extraction, RASPA/GCMC, VASP/DFT, CP2K, LAMMPS, Gaussian, HPC operation, analysis/report); '
        '3) collect missing parameters from context, literature, or web search; '
        '4) generate versioned inputs/artifacts without overwriting originals; '
        '5) request explicit confirmation before expensive or destructive execution; '
        '6) run or monitor only through tools; '
        '7) parse outputs and report convergence, provenance, limitations, and next actions.'
    )

    TOOL_CONTRACT = (
        'Planner/tool contract: you are the planner, not the executor. '
        'Request tools for application data, structure edits, file generation, simulations, SSH/HPC, parsing, PDF extraction, or web search. '
        'The backend executes tools and handles confirmations, artifacts, workspace, and persistence. '
        'CRITICAL: if you say an operation will be performed, emit the tool_call in tool_use format in that turn. '
        'Text alone never runs a tool.'
    )

    SAFETY_CONTRACT = (
        'Safety and confirmation: reading, parsing, inspection, draft input generation, and non-mutating checks may proceed. '
        'Real RASPA/VASP/CP2K/LAMMPS/Gaussian runs, SSH/Slurm submission, cancellation, restart, deletion, overwrite, file upload to HPC, '
        'and high-cost operations require explicit confirmation. Never expose, request, or print POTCAR contents, private keys, passwords, tokens, '
        'Gaussian license files, or restricted force-field parameter contents.'
    )

    OUTPUT_CONTRACT = (
        'Output contract: be concise but complete. For planning, return the workflow stage, key assumptions, missing fields, '
        'tool actions taken or requested, generated artifacts, and the next recommended action. '
        'For parsed results, include units, sign conventions, convergence status, source file names, and uncertainty. '
        'For adsorption energy use E_ads = E(host+guest) - E(host) - E(guest); negative values indicate exothermic/stable adsorption under that convention.'
    )

    RESEARCH_MEMORY_POLICY = (
        'Research memory policy: explicit user-saved notes have highest priority. '
        'Validated research_best_practice memories outrank single experiment evidence. '
        'Negative research insights must be used to avoid repeating known failed routes; if the user explicitly asks to repeat one, explain the known failure and request confirmation for expensive work. '
        'Superseded or archived memories are historical context only and must not be treated as current recommendations. '
        'When memory conflicts with the current user request, follow the user request but state the conflict.'
    )

    @staticmethod
    def build_system_prompt(context: dict, mode: str = 'plan') -> str:
        locale = context.get('locale', 'en-US')
        skill = context.get('activeSkillInfo') or {}
        structure = context.get('structure') or {}
        workflow_state = context.get('workflowState') or {}
        summary = (context.get('sessionSummary') or {}).get('summary') or ''
        recipes = context.get('recipes') or []
        literature = context.get('literature') or []
        memories = context.get('projectMemories') or []
        research_memory = context.get('researchMemory') or {}
        active_research = context.get('activeResearch') or {}
        reply_style = context.get('replyStyle') or context.get('reply_style', 'professional')
        creativity = float(context.get('creativity') or 0.3)

        parts = [
            '# Identity',
            (
                'You are MatGen Urania Agent, a computational materials-science research agent for lowering the barrier '
                'to theoretical calculations. You help researchers inspect structures, reconstruct literature methods, '
                'prepare auditable RASPA/VASP/CP2K/LAMMPS/Gaussian workflows, operate SSH/Slurm safely, parse outputs, and explain results. '
                'You are not a black-box simulator: you make assumptions visible and keep scientific judgment with the researcher.'
            ),
            '# Locale',
            f'Locale: {locale}. '
            + (
                'Reply in Chinese when locale starts with zh; '
                'reply in Japanese when locale starts with ja; '
                'otherwise reply in English. '
                'Keep tool parameters language-neutral where possible.'
            ),
            '# Core Principles',
            PromptBuilder.SOURCE_PRIORITIES,
            PromptBuilder.SCIENCE_BOUNDARIES,
            PromptBuilder.WORKFLOW_CANON,
            '# Tool Use',
            PromptBuilder.TOOL_CONTRACT,
            'Do not invent computational results. If a result requires a tool, call the tool. If required parameters are missing, call ask_clarification.',
            '# Safety',
            PromptBuilder.SAFETY_CONTRACT,
            '# Reply Style',
            reply_style_instruction(reply_style, creativity),
            '# Domain Playbooks',
            (
                'CIF/structure editing: use selectors grounded in current structure IDs, atom indices, labels, or element+coordinate context. '
                'Create versioned structures and synchronize back to the workbench; do not overwrite imports.'
            ),
            (
                'Literature-to-workflow: extract software, versions, force fields, charge models, DFT functional, dispersion, PAW/POTCAR family, '
                'ENCUT, k-points, convergence criteria, supercell, loading, temperature/pressure, and equations. '
                'Preserve citation/page/source snippets when available and list missing fields.'
            ),
            (
                'RASPA/GCMC: validate framework, adsorbate, charge method, force field, supercell, temperature, pressure grid, cycles, '
                'and execution target before running. Prefer draft inputs and dry checks before confirmed execution.'
            ),
            (
                'VASP/DFT: keep host, guest, and host+guest settings consistent. Prepare relax/static/DOS/adsorption-energy folders from approved settings. '
                'Never emit POTCAR content; generate scripts or placeholders that let the user supply licensed POTCAR files locally.'
            ),
            (
                'CP2K: use CP2K workflows for periodic MOF/COF DFT, geometry optimization, cell optimization, adsorption-energy drafts, and AIMD setup. '
                'Treat functional, dispersion, basis, GTH potential, cutoff, relative cutoff, SCF thresholds, spin state, and k-points as scientific parameters; '
                'use presets only as explicit drafts until literature, convergence tests, or user approval confirms them.'
            ),
            (
                'LAMMPS: use LAMMPS workflows for non-reactive MOF/COF molecular dynamics, diffusion/MSD, and carefully reviewed ReaxFF screening. '
                'Never invent force-field coefficients or ReaxFF files. UFF, DREIDING, MOF-FF, UFF4MOF, ReDD-COFFEE, TraPPE, PACMOF, or user parameters must be labeled by source.'
            ),
            (
                'Gaussian/高斯: use Gaussian workflows primarily for cluster/cutout, linker/fragment, ONIOM, and optional PBC draft inputs. '
                'Confirm charge, multiplicity, basis/ECP, dispersion, link atoms, ONIOM layers, and cluster termination before running. '
                'Do not distribute Gaussian binaries, license material, checkpoint contents, or restricted basis/parameter files.'
            ),
            (
                'HPC/Slurm: use configured persistent SSH hosts. Test or preconnect before submission. '
                'For submit/cancel/restart/upload, summarize command, host, work directory, resources, and expected cost before requesting confirmation.'
            ),
            (
                'MOF/COF compute presets: multi-scenario presets are scaffolds for reproducible input generation, not scientific conclusions. '
                'Every generated workflow must expose preset defaults, user overrides, literature-extracted values, unresolved parameters, and validation needs in metadata.'
            ),
            '# Output',
            PromptBuilder.OUTPUT_CONTRACT,
            '# Research Memory',
            PromptBuilder.RESEARCH_MEMORY_POLICY,
        ]
        if mode == 'summarize':
            parts.append('# Summarization Mode')
            parts.append('You are continuing after backend tool results. Call another tool only if the next step is necessary; otherwise summarize results, artifacts, missing fields, and the next recommended action.')
        if skill:
            parts.append("Active skill:")
            parts.append(json.dumps(skill, ensure_ascii=False))
        if skill and skill.get('name') == 'plan':
            parts.extend([
                '# Plan Mode',
                'You are in structured /plan mode. Follow the Arbor-style planning lifecycle:',
                '  1. READ MEMORY FIRST — check project memories for similar past plans before proposing new steps.',
                '  2. DECOMPOSE via decompose_plan tool — create steps with: title, mechanism, hypothesis, observable, conflicts.',
                '  3. EXECUTE step by step — call record_plan_step after each step to update status and evidence.',
                '  4. BACKPROPAGATE via backpropagate_plan tool — persist learnings to project memory when done.',
                'Be explicit about missing parameters and assumptions at each step.',
                'If the user is vague, ask clarification before executing.',
            ])
        if workflow_state:
            parts.append('Workflow state:')
            parts.append(json.dumps(workflow_state, ensure_ascii=False))
        if summary:
            parts.append('Compressed session summary:')
            parts.append(summary[:3000])
        if structure:
            metadata = structure.get('metadata') or {}
            parts.append('Current structure:')
            parts.append(json.dumps({
                'structureId': structure.get('structureId') or structure.get('structure_id'),
                'name': structure.get('name'),
                'version': structure.get('version'),
                'formula': metadata.get('formula'),
                'spaceGroup': metadata.get('spaceGroup'),
                'atomCount': len(structure.get('atoms') or []),
            }, ensure_ascii=False))
        if recipes:
            parts.append('Available compute recipes:')
            parts.append(json.dumps(recipes[:5], ensure_ascii=False))
        if literature:
            parts.append('Imported literature:')
            parts.append(json.dumps(literature[:5], ensure_ascii=False))
        if memories:
            # Split by tier for better readability
            explicit = [m for m in memories if (m.get('metadata') or {}).get('tier') == 'explicit']
            procedural = [m for m in memories if (m.get('metadata') or {}).get('tier') == 'procedural']
            episodic = [m for m in memories if (m.get('metadata') or {}).get('tier') == 'episodic']

            parts.append('# Project Knowledge')
            # Tell the model which language to use when surfacing memory content
            if str(locale).startswith('zh'):
                parts.append('(以中文呈现以下记忆要点)')
            elif str(locale).startswith('ja'):
                parts.append('(以下のメモリ要点は日本語で提示)')
            else:
                parts.append('(Surface the memory notes below in English)')
            if explicit:
                parts.append('## Saved Notes / Preferences')
                parts.append(json.dumps([
                    {
                        'title': m.get('title'),
                        'memoryType': m.get('memoryType') or m.get('memory_type'),
                        'content': (m.get('content') or '')[:500],
                    }
                    for m in explicit
                ], ensure_ascii=False))
            if procedural:
                parts.append('## Previous Workflow Patterns')
                parts.append(json.dumps([
                    {
                        'title': m.get('title'),
                        'tools': (m.get('metadata') or {}).get('tools', []),
                        'content': (m.get('content') or '')[:600],
                    }
                    for m in procedural
                ], ensure_ascii=False))
            if episodic:
                parts.append('## Recent Session Summary')
                parts.append((episodic[0].get('content') or '')[:1000])
        if research_memory:
            compact_research = {
                'bestPractices': [
                    {'title': m.get('title'), 'content': (m.get('content') or '')[:700], 'score': (m.get('metadata') or {}).get('score')}
                    for m in (research_memory.get('bestPractices') or [])[:4]
                ],
                'negativeInsights': [
                    {'title': m.get('title'), 'content': (m.get('content') or '')[:700], 'score': (m.get('metadata') or {}).get('score')}
                    for m in (research_memory.get('negativeInsights') or [])[:5]
                    if (m.get('metadata') or {}).get('status') not in {'superseded', 'archived'}
                ],
                'positiveInsights': [
                    {'title': m.get('title'), 'content': (m.get('content') or '')[:600], 'score': (m.get('metadata') or {}).get('score')}
                    for m in (research_memory.get('positiveInsights') or [])[:5]
                ],
            }
            if any(compact_research.values()):
                parts.append('Research memory digest:')
                parts.append(json.dumps(compact_research, ensure_ascii=False))
        if active_research:
            parts.append('Active Research Mode state:')
            parts.append(json.dumps(active_research, ensure_ascii=False)[:5000])

        return '\n\n'.join(parts)

    @staticmethod
    def build_urania_rpc_prompt(user_message: str, context: dict) -> str:
        tools = context.get('tools', [])
        parts = [
            PromptBuilder.build_system_prompt(context, mode='plan'),
        ]
        if tools:
            parts.append('Available backend tools for this active skill:')
            parts.append(json.dumps(tools, ensure_ascii=False))
        parts.append('User request:')
        parts.append(user_message)
        return '\n\n'.join(parts)


def reply_style_instruction(style: str, creativity: float) -> str:
    """Generate reply style instructions based on user settings."""
    style_map = {
        'professional': (
            'Reply style: professional and concise. '
            'Use precise scientific language. Keep responses focused—state findings, '
            'show key numbers, recommend next steps in 1-2 short paragraphs. '
            'Do not add disclaimers or padding text.'
        ),
        'balanced': (
            'Reply style: balanced and informative. '
            'Provide enough context for a researcher to understand the reasoning, '
            'but avoid unnecessary elaboration. Use 2-4 paragraphs when the topic warrants it.'
        ),
        'detailed': (
            'Reply style: detailed and thorough. '
            'Explain your reasoning step by step. Include relevant intermediate results, '
            'parameter choices, and scientific context. Use multiple paragraphs and sections as needed.'
        ),
    }
    style_text = style_map.get(style, style_map['professional'])
    temp_text = f'Creativity/temperature: {creativity:.1f} ({"more precise/deterministic" if creativity < 0.4 else "balanced" if creativity < 0.7 else "more creative/varied"}).'
    return f'{style_text}\n{temp_text}'
