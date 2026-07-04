/**
 * MatGen — AgentWelcome
 *
 * Empty-state welcome shown when the agent message list is empty.
 * Renders the MatGen brand title, a subtitle, and a grid of quick-start
 * prompt cards. Clicking a prompt either sends it directly or fills the
 * sender input (controlled by `onPromptClick`).
 *
 * All colors reference --matgen-* CSS variables. No hardcoded hex.
 * Uses new spacing and radius tokens. Includes hover animations.
 */
import React from 'react';
import { useT } from '@/i18n';

export interface AgentWelcomeProps {
  /** Called when a user clicks a quick-start prompt. Receives the prompt text. */
  onPromptClick?: (text: string) => void;
}

const AgentWelcome: React.FC<AgentWelcomeProps> = ({ onPromptClick }) => {
  const t = useT();

  const prompts: Array<{ key: string; label: string; description: string; text: string }> = [
    {
      key: 'import-cif',
      label: t('agent.welcome.import.label'),
      description: t('agent.welcome.import.description'),
      text: t('agent.welcome.import.label'),
    },
    {
      key: 'raspa-dryrun',
      label: t('agent.welcome.raspa.label'),
      description: t('agent.welcome.raspa.description'),
      text: t('agent.welcome.raspa.label'),
    },
    {
      key: 'vasp-adsorption',
      label: t('agent.welcome.vasp.label'),
      description: t('agent.welcome.vasp.description'),
      text: t('agent.welcome.vasp.label'),
    },
    {
      key: 'viewer-explore',
      label: t('agent.welcome.viewer.label'),
      description: t('agent.welcome.viewer.description'),
      text: t('agent.welcome.viewer.label'),
    },
    {
      key: 'literature-import',
      label: t('agent.welcome.literature.label'),
      description: t('agent.welcome.literature.description'),
      text: '/literature',
    },
    {
      key: 'research-start',
      label: t('agent.welcome.research.label'),
      description: t('agent.welcome.research.description'),
      text: '/research',
    },
    {
      key: 'plan-create',
      label: t('agent.welcome.plan.label'),
      description: t('agent.welcome.plan.description'),
      text: '/plan',
    },
  ];

  return (
    <div className="mg-welcome matgen-agent-welcome">
      <h2>
        MatGen
      </h2>
      <p>{t('agent.welcome.subtitleText')}</p>

      <div className="mg-quick-grid">
        {prompts.map((prompt) => (
          <button
            key={prompt.key}
            type="button"
            className="mg-quick-card"
            title={prompt.description}
            onClick={() => onPromptClick?.(prompt.text)}
          >
            {prompt.label}
          </button>
        ))}
      </div>
    </div>
  );
};

export default AgentWelcome;
