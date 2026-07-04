/**
 * Project Store — Zustand
 *
 * Manages: current project, current structure, project list.
 */
import { create } from 'zustand';
import type { Project, Structure } from '@/types';

interface ProjectState {
  // Current context
  currentProject: Project | null;
  currentStructure: Structure | null;

  // All projects (for sidebar)
  projects: Project[];

  // Project structures
  structures: Structure[];

  isLoading: boolean;

  // Viewer atom interaction
  selectedAtomIndices: number[];
  highlightedAtomIndices: number[];
  hiddenAtomIndices: number[];

  // Bond editing overrides (key = "atom1-atom2")
  bondOverrides: Record<string, 1 | 2 | 3>;

  // ─── Actions ───
  setCurrentProject: (project: Project | null) => void;
  setCurrentStructure: (structure: Structure | null) => void;
  setProjects: (projects: Project[]) => void;
  addProject: (project: Project) => void;
  removeProject: (projectId: string) => void;
  setStructures: (structures: Structure[]) => void;
  addStructure: (structure: Structure) => void;
  removeStructure: (structureId: string) => void;
  setLoading: (loading: boolean) => void;
  setSelectedAtomIndices: (indices: number[]) => void;
  toggleSelectedAtomIndex: (index: number) => void;
  clearSelectedAtoms: () => void;
  setHighlightedAtomIndices: (indices: number[]) => void;
  clearHighlightedAtoms: () => void;
  hideSelectedAtoms: () => void;
  showAllAtoms: () => void;
  setBondOverride: (atom1: number, atom2: number, order: 1 | 2 | 3) => void;
  removeBondOverride: (atom1: number, atom2: number) => void;
  clearBondOverrides: () => void;
}

export const useProjectStore = create<ProjectState>((set) => ({
  currentProject: null,
  currentStructure: null,
  projects: [],
  structures: [],
  isLoading: false,
  selectedAtomIndices: [],
  highlightedAtomIndices: [],
  hiddenAtomIndices: [],
  bondOverrides: {},

  setCurrentProject: (project) => set((state) => {
    const currentStructure = project && state.currentStructure?.projectId === project.projectId
      ? state.currentStructure
      : (project ? state.structures.find((s) => s.projectId === project.projectId) ?? null : null);
    return {
      currentProject: project,
      currentStructure,
      selectedAtomIndices: [],
      hiddenAtomIndices: [],
      highlightedAtomIndices: [],
    };
  }),
  setCurrentStructure: (structure) => set({
    currentStructure: structure,
    selectedAtomIndices: [],
    hiddenAtomIndices: [],
    highlightedAtomIndices: [],
  }),
  setProjects: (projects) => set({ projects: normalizeProjects(projects) }),
  addProject: (project) => set((state) => ({ projects: normalizeProjects([project, ...state.projects]) })),
  removeProject: (projectId) => set((state) => {
    const projects = state.projects.filter((project) => project.projectId !== projectId);
    const structures = state.structures.filter((structure) => structure.projectId !== projectId);
    const currentProject = state.currentProject?.projectId === projectId ? (projects[0] ?? null) : state.currentProject;
    const currentStructure = state.currentStructure?.projectId === projectId
      ? (structures.find((structure) => structure.projectId === currentProject?.projectId) ?? structures[0] ?? null)
      : state.currentStructure;
    return { projects, structures, currentProject, currentStructure };
  }),
  setStructures: (structures) => set({ structures }),
  addStructure: (structure) => set((state) => ({
    structures: [structure, ...state.structures.filter((s) => s.structureId !== structure.structureId)],
  })),
  removeStructure: (structureId) => set((state) => {
    const structures = state.structures.filter((structure) => structure.structureId !== structureId);
    const currentStructure = state.currentStructure?.structureId === structureId
      ? (structures.find((structure) => structure.projectId === state.currentProject?.projectId) ?? null)
      : state.currentStructure;
    return { structures, currentStructure };
  }),
  setLoading: (loading) => set({ isLoading: loading }),
  setSelectedAtomIndices: (indices) => set({ selectedAtomIndices: uniqueSorted(indices) }),
  toggleSelectedAtomIndex: (index) => set((state) => {
    const exists = state.selectedAtomIndices.includes(index);
    return {
      selectedAtomIndices: exists
        ? state.selectedAtomIndices.filter((value) => value !== index)
        : uniqueSorted([...state.selectedAtomIndices, index]),
    };
  }),
  clearSelectedAtoms: () => set({ selectedAtomIndices: [] }),
  setHighlightedAtomIndices: (indices) => set({ highlightedAtomIndices: uniqueSorted(indices) }),
  clearHighlightedAtoms: () => set({ highlightedAtomIndices: [] }),
  hideSelectedAtoms: () => set((state) => ({
    hiddenAtomIndices: uniqueSorted([...state.hiddenAtomIndices, ...state.selectedAtomIndices]),
    selectedAtomIndices: [],
  })),
  showAllAtoms: () => set({ hiddenAtomIndices: [] }),
  setBondOverride: (atom1, atom2, order) => set((state) => {
    const key = `${Math.min(atom1, atom2)}-${Math.max(atom1, atom2)}`;
    return { bondOverrides: { ...state.bondOverrides, [key]: order } };
  }),
  removeBondOverride: (atom1, atom2) => set((state) => {
    const key = `${Math.min(atom1, atom2)}-${Math.max(atom1, atom2)}`;
    const next = { ...state.bondOverrides };
    delete next[key];
    return { bondOverrides: next };
  }),
  clearBondOverrides: () => set({ bondOverrides: {} }),
}));

function uniqueSorted(indices: number[]): number[] {
  return Array.from(new Set(indices.filter((value) => Number.isFinite(value)))).sort((a, b) => a - b);
}

function normalizeProjects(projects: Project[]): Project[] {
  const byId = new Map<string, Project>();
  for (const project of projects) {
    byId.set(project.projectId, project);
  }

  const unique = Array.from(byId.values()).sort((a, b) => (b.updatedAt ?? 0) - (a.updatedAt ?? 0));
  const result: Project[] = [];
  let hasGeneratedDefault = false;

  for (const project of unique) {
    const normalizedName = project.name.trim().toLowerCase();
    const isGeneratedDefault = normalizedName === 'default project' || normalizedName === 'default';
    if (isGeneratedDefault) {
      if (hasGeneratedDefault) continue;
      hasGeneratedDefault = true;
    }
    result.push(project);
  }

  return result;
}
