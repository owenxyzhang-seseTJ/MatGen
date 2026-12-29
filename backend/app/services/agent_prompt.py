"""Prompt builder for the MatGen mini-DeerFlow harness."""
from __future__ import annotations

import json


class PromptBuilder:
    """Build structured, stage-aware planner prompts."""

    SOURCE_PRIORITIES = (
        'Use the project files and supplied evidence first. Check changing facts with available tools. '
        'Prefer original papers and SI, official manuals and code, then curated databases. Cite the evidence used.'
    )

    SCIENCE_BOUNDARIES = (
        'Trace parameters to inputs, measurements, literature or explicit draft assumptions. '
        'Resolve uncertainty from available context. Ask only for a missing decision that changes the result or authorization.'
    )

    WORKFLOW_CANON = (
        'Choose the shortest reliable path to the requested outcome. Reuse verified work. '
        'For uncertain results compare alternatives that distinguish plausible explanations. '
        'Replan from observations and stop when the requested evidence and deliverables are complete.'
    )

    TOOL_CONTRACT = (
        'Use the available backend tool schemas. Emit tool_call in tool_use format in the same turn as the proposed action. '
        'The backend handles execution, confirmation, artifacts and persistence. Report outcomes only from actual observations.'
    )

    SAFETY_CONTRACT = (
        'Safety and confirmation: reading, parsing, inspection, draft input generation, and non-mutating checks may proceed. '
        'Real RASPA/VASP/CP2K/LAMMPS/Gaussian runs, SSH/Slurm submission, cancellation, restart, deletion, overwrite, file upload to HPC, '
        'and high-cost operations require explicit confirmation. Never expose, request, or print POTCAR contents, private keys, passwords, tokens, '
        'Gaussian license files, or restricted force-field parameter contents.'
    )

    OUTPUT_CONTRACT = (
        'Lead with the requested result. Give reproducible settings and artifacts where relevant. '
        'Include units, sign, convergence, sources and consequential uncertainty for calculations. '
        'E_ads = E(host+guest) - E(host) - E(guest), with negative values for exothermic adsorption.'
    )

    RESEARCH_MEMORY_POLICY = (
        'Current instructions take precedence. Prefer explicit saved notes and validated practice over isolated results. '
        'Use failures to improve the next design. Treat archived or superseded records as history.'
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
            'You are MatGen Urania, a computational materials science agent.',
            f'Locale {locale}. Reply in Chinese for zh, Japanese for ja, and English otherwise.',
            '# Core Principles',
            PromptBuilder.SOURCE_PRIORITIES,
            PromptBuilder.SCIENCE_BOUNDARIES,
            PromptBuilder.WORKFLOW_CANON,
            '# Tool Use',
            PromptBuilder.TOOL_CONTRACT,
            '# Safety',
            PromptBuilder.SAFETY_CONTRACT,
            '# Reply Style',
            reply_style_instruction(reply_style, creativity),
            '# Scientific checks by task',
            'Preserve inputs and version edits. Ground atom selections in structure IDs, labels and coordinates. '
            'Keep source citations, choices, presets, overrides and unresolved parameters in workflow metadata.',
            'RASPA/GCMC needs framework, adsorbate, charges, force field, supercell, temperature, pressure, cycles and target. '
            'Match VASP settings for host, guest and complex. Generate POTCAR assembly scripts for local use.',
            'For CP2K check functional, dispersion, GTH potential, basis, cutoffs, SCF, spin and k points. '
            'Source LAMMPS coefficients including ReaxFF. Check Gaussian charge, multiplicity, basis/ECP, '
            'dispersion, link atoms, ONIOM layers and termination. Keep licensed files and checkpoints private.',
            'Use configured SSH hosts. Verify connectivity and summarize command, host, directory, resources '
            'and expected cost before requesting confirmation for a remote change.',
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
            'Explain the method and evidence. Include relevant intermediate results, '
            'parameter choices, and scientific context. Use multiple paragraphs and sections as needed.'
        ),
    }
    style_text = style_map.get(style, style_map['professional'])
    temp_text = f'Creativity/temperature: {creativity:.1f} ({"more precise/deterministic" if creativity < 0.4 else "balanced" if creativity < 0.7 else "more creative/varied"}).'
    return f'{style_text}\n{temp_text}'
