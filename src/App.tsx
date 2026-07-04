/**
 * MatGen — App Root
 *
 * Mounts the react-router RouterProvider and wires up global
 * initialization: Urania event subscription, keyboard shortcuts,
 * default project creation, and the initial Agent document tab.
 */
import React, { useEffect, useRef } from 'react';
import { RouterProvider } from 'react-router-dom';
import { router } from '@/routes';
import { useUraniaEvents } from '@/hooks/useUraniaEvents';
import { useKeyboardShortcuts } from '@/hooks/useKeyboardShortcuts';
import { useTheme } from '@/hooks/useTheme';
import { useUIStore } from '@/stores/uiStore';
import { useProjectStore } from '@/stores/projectStore';
import { useDocumentStore } from '@/stores/documentStore';
import { useRuntimeStore } from '@/stores/runtimeStore';
import { createProject, listProjectStructures, listProjects } from '@/services/api';

const App: React.FC = () => {
  useUraniaEvents();

  const { toggle: toggleTheme } = useTheme();
  const toggleLeftPanel = useUIStore((s) => s.toggleLeftPanel);
  const toggleRightPanel = useUIStore((s) => s.toggleRightPanel);
  const setActiveTab = useUIStore((s) => s.setActiveTab);
  const addProject = useProjectStore((s) => s.addProject);
  const setProjects = useProjectStore((s) => s.setProjects);
  const setStructures = useProjectStore((s) => s.setStructures);
  const setCurrentProject = useProjectStore((s) => s.setCurrentProject);
  const setCurrentStructure = useProjectStore((s) => s.setCurrentStructure);
  const openTab = useDocumentStore((s) => s.openTab);
  const didInitProjectRef = useRef(false);

  useKeyboardShortcuts([
    {
      id: 'toggle-left-panel',
      combo: 'mod+b',
      description: 'Toggle left panel',
      category: 'view',
      action: toggleLeftPanel,
      global: true,
    },
    {
      id: 'toggle-right-panel',
      combo: 'mod+j',
      description: 'Toggle right panel',
      category: 'view',
      action: toggleRightPanel,
      global: true,
    },
    {
      id: 'toggle-theme',
      combo: 'mod+shift+l',
      description: 'Cycle theme (light → dark → auto)',
      category: 'view',
      action: toggleTheme,
      global: true,
    },
    {
      id: 'nav-agent',
      combo: '1',
      description: 'Switch to Agent',
      category: 'navigation',
      action: () => setActiveTab('agent'),
    },
    {
      id: 'nav-workflow',
      combo: '2',
      description: 'Switch to Workflow',
      category: 'navigation',
      action: () => setActiveTab('workflow'),
    },
  ]);

  // ─── Runtime status polling (start on mount, stop on unmount) ───
  useEffect(() => {
    useRuntimeStore.getState().startPolling();
    return () => useRuntimeStore.getState().stopPolling();
  }, []);

  // Create a default project only when the backend has no projects yet.
  useEffect(() => {
    if (didInitProjectRef.current) return;
    didInitProjectRef.current = true;
    let cancelled = false;
    (async () => {
      try {
        const existing = await listProjects();
        if (cancelled) return;
        if (existing.length > 0) {
          setProjects(existing);
          const restored = (
            await Promise.all(
              existing.map((project) => listProjectStructures(project.projectId).catch(() => [])),
            )
          ).flat();
          if (cancelled) return;
          setStructures(restored);
          const visibleProjects = useProjectStore.getState().projects;
          const activeProject = visibleProjects[0] ?? existing[0];
          setCurrentProject(activeProject);
          setCurrentStructure(restored.find((structure) => structure.projectId === activeProject.projectId) ?? restored[0] ?? null);
          return;
        }
        const project = await createProject('Default Project');
        if (cancelled) return;
        addProject(project);
        setCurrentProject(project);
      } catch {
        // Backend may be unavailable during pure-browser dev; ignore.
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [addProject, setCurrentProject, setCurrentStructure, setProjects, setStructures]);

  // Open the persistent Agent tab on mount.
  useEffect(() => {
    openTab({ id: 'agent:main', type: 'agent', title: 'Agent', closable: false });
  }, [openTab]);

  return <RouterProvider router={router} future={{ v7_startTransition: true }} />;
};

export default App;
