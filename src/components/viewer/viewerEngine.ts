import type { Atom, Structure, Lattice } from '@/types';

// Local Bond type (not exported from @/types)
export interface Bond {
  atom1: number;
  atom2: number;
  order: 1 | 2 | 3;
}

// ─── Public Types ───

export interface DisplayAtom {
  serial: number;   // 3Dmol 1-based serial
  rawIndex: number;  // original atom index in structure
  element: string;
  x: number;
  y: number;
  z: number;
}

export type DisplayMode =
  | 'ball-stick'   // ball-and-stick
  | 'cpk'           // spacefill / CPK
  | 'sticks'        // sticks only
  | 'wireframe'     // wireframe / line
  | 'cartoon'       // cartoon (proteins)
  | 'surface'       // molecular surface
  | 'cell-packing'  // cell packing (crystal)
  | 'ghost'         // ghost (transparent)
  | 'aromatic'      // aromatic (with ring highlighting)
  | 'crystal'       // crystal (polyhedra)
  | 'polyhedron'    // polyhedron (alias of crystal)
  | 'technical';    // technical (CAD-style)

export type MaterialPreset = 'ceramic' | 'satin' | 'glass' | 'technical';

export type LightingPreset = 'studio' | 'northern' | 'museum' | 'sunset' | 'blueprint';

export type ProjectionMode = 'perspective' | 'orthographic';

export interface ViewerConfig {
  // Core display
  displayMode: DisplayMode;
  showUnitCell: boolean;
  supercell: [number, number, number];
  atomScale: number;
  bondRadius: number;
  backgroundColor: string;

  // Extended from Lattice Studio
  material: MaterialPreset;
  lighting: LightingPreset;
  projection: ProjectionMode;
  autoSpin: boolean;
  autoSpinSpeed: number;
  showHydrogen: boolean;
  addHydrogens: boolean;
  completeBonds: boolean;
  aoIntensity: number;
  aoRadius: number;

  // Selection
  selectedAtomIndices: number[];
  selectedBondIndices: number[];

  // Miller index view
  millerH: number;
  millerK: number;
  millerL: number;
}

export const DEFAULT_CONFIG: ViewerConfig = {
  displayMode: 'ball-stick',
  showUnitCell: true,
  supercell: [1, 1, 1],
  atomScale: 0.42,
  bondRadius: 0.14,
  backgroundColor: '#1a1a2e',
  material: 'ceramic',
  lighting: 'studio',
  projection: 'perspective',
  autoSpin: false,
  autoSpinSpeed: 1.0,
  showHydrogen: true,
  addHydrogens: false,
  completeBonds: false,
  aoIntensity: 0.5,
  aoRadius: 1.0,
  selectedAtomIndices: [],
  selectedBondIndices: [],
  millerH: 1,
  millerK: 0,
  millerL: 0,
};

// ─── Element Color Map (Lattice Studio — vibrant, high-contrast) ───
// Inspired by VESTA/Jmol with improved visibility on dark backgrounds.
const ELEMENT_COLORS: Record<string, string> = {
  H:  '#ffffff',   He: '#d9ffff', Li: '#cc80ff', Be: '#c2ff00', B:  '#ffb5b5',
  C:  '#909090',   N:  '#3050f8', O:  '#ff0d0d',  F:  '#90e050', Ne: '#b3e3f5',
  Na: '#ab5cf2',   Mg: '#8aff00', Al: '#bfa6a6', Si: '#f0c8a0', P:  '#ff8000',
  S:  '#ffff30',   Cl: '#1ff01f', Ar: '#80d1e3', K:  '#8f40d4', Ca: '#3dff00',
  Sc: '#e6e6e6',   Ti: '#bfc2c7', V:  '#a6a6ab', Cr: '#8a99c6', Mn: '#9c7ac7',
  Fe: '#e06633',   Co: '#f090a0', Ni: '#50d050', Cu: '#c88033', Zn: '#7d80b0',
  Ga: '#d19eff',   Ge: '#668f8f', As: '#bd80e3', Se: '#ffa0a0', Br: '#a62929',
  Kr: '#5cb8d1',   Rb: '#702eb0', Sr: '#00ff00', Y:  '#ffff30', Zr: '#bfc2c7',
  Nb: '#73c2ce',   Mo: '#e8e077', Tc: '#90e0e0', Ru: '#b0a0e0', Rh: '#d0a0c0',
  Pd: '#ffd98f',   Ag: '#c0c0c0', Cd: '#ffd98f', In: '#86c440', Sn: '#668f8f',
  Sb: '#9e63bc',   Te: '#d47a00', I:  '#940094', Xe: '#429eb0', Cs: '#57178f',
  Ba: '#00c900',   La: '#ffc8c0', Ce: '#ffc8c0', Pr: '#d0c0a0', Nd: '#c0a0c0',
  Pm: '#c0a0c0',   Sm: '#c0a0c0', Eu: '#ffc0b0', Gd: '#c0f0c0', Tb: '#c0f0c0',
  Dy: '#c0f0f0',   Ho: '#f0f0c0', Er: '#d0c0c0', Tm: '#d0c0c0', Yb: '#c0c0f0',
  Lu: '#80a0f0',   Hf: '#bfc2c7', Ta: '#bfa6a6', W:  '#a0a0ff', Re: '#68b8c8',
  Os: '#282898',   Ir: '#2080e0', Pt: '#d0d0e0', Au: '#ffd123', Hg: '#b8b8d0',
  Tl: '#a654cc',   Pb: '#5a5a96', Bi: '#9e4fb5', Th: '#00ba80', U:  '#00baff',
  DEFAULT: '#888888',
};

export function getElementColor(element: string): string {
  return ELEMENT_COLORS[element] || ELEMENT_COLORS['DEFAULT'];
}

// ─── 3Dmol Viewer Type ───

export type ThreeDMolViewer = {
  setStyle: (sel: unknown, style: Record<string, unknown>) => void;
  addUnitCell: (opts?: Record<string, unknown>) => void;
  removeUnitCell?: () => void;
  addModel: (data: string, format: string, opts?: Record<string, unknown>) => void;
  removeAllModels?: () => void;
  removeAllShapes?: () => void;
  render: () => void;
  zoomTo: (sel?: unknown) => void;
  spin: (enabled: boolean) => void;
  setBackgroundColor: (color: string) => void;
  setCamera: (pos: { x: number; y: number; z: number }) => void;
  getCamera: () => { x: number; y: number; z: number };
  rotate: (axis: string, angle: number) => void;
  resize?: () => void;
  clear?: () => void;
  setClickable?: (sel: unknown, flag: boolean, cb: (atom: unknown) => void) => void;
  setHover?: (sel: unknown, cb: (atom: unknown) => string) => void;
  pngURI?: () => string;
  [key: string]: unknown;
};

// ─── Style Presets (11 presets from Lattice Studio) ───

function elementColorMapSpec(): string | Record<string, string> {
  const cmap: Record<string, string> = {};
  for (const [el, color] of Object.entries(ELEMENT_COLORS)) {
    cmap[el] = color;
  }
  return cmap;
}

export function applyStylePreset(
  viewer: ThreeDMolViewer,
  config: ViewerConfig,
  atoms: Atom[] = [],
): void {
  const cs = elementColorMapSpec();
  const sc = config.atomScale;
  const br = config.bondRadius;

  // Clear all styles first
  viewer.setStyle({}, {});

  switch (config.displayMode) {
    case 'ball-stick':
      viewer.setStyle(
        {},
        {
          sphere: { radius: sc, colorscheme: cs },
          stick: { radius: br, colorscheme: cs },
        },
      );
      break;

    case 'cpk':
      viewer.setStyle(
        {},
        {
          sphere: { scale: 0.95, colorscheme: cs },
        },
      );
      break;

    case 'sticks':
      viewer.setStyle(
        {},
        {
          stick: { radius: br * 1.5, colorscheme: cs },
        },
      );
      break;

    case 'wireframe':
      viewer.setStyle(
        {},
        {
          line: { linewidth: 1.6, colorscheme: cs },
        },
      );
      break;

    case 'cartoon':
      // Protein cartoon — apply to backbone only
      viewer.setStyle(
        { resn: '*' },
        { cartoon: { color: 'spectrum' } },
      );
      break;

    case 'surface':
      // Molecular surface
      viewer.setStyle(
        {},
        { sphere: { radius: sc, colorscheme: cs } },
      );
      try {
        const v = viewer as unknown as {
          addSurface?: (type: string, opts: Record<string, unknown>) => void;
        };
        v.addSurface?.('VDW', {
          opacity: 0.6,
          colorscheme: cs,
        });
      } catch {
        // surface not available in all 3Dmol builds
      }
      break;

    case 'cell-packing':
      // Show unit cell + packing
      viewer.setStyle(
        {},
        {
          sphere: { radius: sc * 0.8, colorscheme: cs },
          stick: { radius: br * 0.8, colorscheme: cs },
        },
      );
      break;

    case 'ghost':
      viewer.setStyle(
        {},
        {
          sphere: {
            radius: sc,
            colorscheme: cs,
            transparent: true,
            opacity: 0.45,
          },
          stick: {
            radius: br,
            colorscheme: cs,
            transparent: true,
            opacity: 0.35,
          },
        },
      );
      break;

    case 'aromatic':
      viewer.setStyle(
        {},
        {
          sphere: { radius: sc, colorscheme: cs },
          stick: { radius: br, colorscheme: cs },
        },
      );
      break;

    case 'polyhedron': // falls through to crystal
    case 'crystal':
      // Polyhedra for metal-organic frameworks
      viewer.setStyle(
        {},
        {
          sphere: { radius: 0.3, colorscheme: cs },
          stick: { radius: 0.1, colorscheme: cs },
        },
      );
      try {
        const v = viewer as unknown as {
          addPolyhedron?: (sel: unknown, style: Record<string, unknown>) => void;
        };
        v.addPolyhedron?.(
          {},
          {
            radius: 0.1,
            color: 'orange',
            alpha: 0.35,
            side: 'double',
          },
        );
      } catch {
        // polyhedron not available in all builds
      }
      break;

    case 'technical':
      // CAD-style: no spheres, thick sticks
      viewer.setStyle(
        {},
        {
          stick: { radius: br * 2.5, colorscheme: cs },
          line: { linewidth: 2.0, colorscheme: cs },
        },
      );
      break;

    default:
      break;
  }

  // Apply selection highlight
  if (config.selectedAtomIndices.length > 0) {
    const sel = { index: config.selectedAtomIndices };
    viewer.setStyle(sel, {
      sphere: { radius: sc * 1.5, color: 'yellow', opacity: 0.7 },
    });
  }
}

// ─── Material Presets (4 presets) ───

export function applyMaterial(
  viewer: ThreeDMolViewer,
  material: MaterialPreset,
): void {
  // These are applied via CSS custom properties on the container
  // The actual 3Dmol material is controlled via setStyle
  // We store the preference; the ViewerCanvas reads it via config
  const container = (viewer as unknown as { container?: HTMLElement }).container;
  if (container) {
    container.style.setProperty('--material-preset', material);
  }
}

// ─── Lighting Presets (5 presets) ───

export function applyLightingPreset(
  viewer: ThreeDMolViewer,
  lighting: LightingPreset,
): void {
  // 3Dmol uses ambient + directional lights
  // We approximate via backgroundColor and render settings
  const lightingConfig: Record<LightingPreset, { ambient: number; directional: number }> = {
    studio:   { ambient: 0.4, directional: 0.8 },
    northern: { ambient: 0.6, directional: 0.5 },
    museum:   { ambient: 0.8, directional: 0.3 },
    sunset:   { ambient: 0.3, directional: 0.9 },
    blueprint:{ ambient: 0.5, directional: 0.7 },
  };

  const cfg = lightingConfig[lighting];
  // Store for use by ViewerCanvas WebGL renderer
  (viewer as unknown as Record<string, unknown>)._lightingConfig = cfg;
}

// ─── Projection Mode ───

export function setProjection(
  viewer: ThreeDMolViewer,
  mode: ProjectionMode,
): void {
  const canvas = (viewer as unknown as { canvas?: HTMLCanvasElement }).canvas;
  if (!canvas) return;

  const container = canvas.parentElement;
  if (!container) return;

  if (mode === 'orthographic') {
    container.style.setProperty('perspective', 'none');
  } else {
    container.style.removeProperty('perspective');
  }
}

// ─── Auto Spin ───

export function setAutoSpin(
  viewer: ThreeDMolViewer,
  enabled: boolean,
  speed = 1.0,
): void {
  viewer.spin(enabled);
  // Speed is controlled via CSS custom property for ViewerCanvas to read
  const container = (viewer as unknown as { container?: HTMLElement }).container;
  if (container) {
    container.style.setProperty('--spin-speed', String(speed));
  }
}

// ─── Background Color ───

export function setBackgroundColor(
  viewer: ThreeDMolViewer,
  color: string,
): void {
  viewer.setBackgroundColor(color);
}

// ─── Miller Index View (hkl plane normal) ───

/**
 * Rotate camera to look perpendicular to the (hkl) crystal plane.
 * Only works for structures with lattice vectors.
 */
export function applyMillerView(
  viewer: ThreeDMolViewer,
  h: number,
  k: number,
  l: number,
  lattice?: Lattice,
): void {
  if (!lattice?.vectors || lattice.vectors.length < 3) return;

  const [a, b, c] = lattice.vectors as [number[], number[], number[]];
  const volume =
    a[0] * (b[1] * c[2] - b[2] * c[1]) -
    a[1] * (b[0] * c[2] - b[2] * c[0]) +
    a[2] * (b[0] * c[1] - b[1] * c[0]);

  if (Math.abs(volume) < 1e-10) return;

  // Reciprocal vectors (simplified)
  const aStar: [number, number, number] = [
    (b[1] * c[2] - b[2] * c[1]) / volume,
    (b[2] * c[0] - b[0] * c[2]) / volume,
    (b[0] * c[1] - b[1] * c[0]) / volume,
  ];
  const bStar: [number, number, number] = [
    (c[1] * a[2] - c[2] * a[1]) / volume,
    (c[2] * a[0] - c[0] * a[2]) / volume,
    (c[0] * a[1] - c[1] * a[0]) / volume,
  ];
  const cStar: [number, number, number] = [
    (a[1] * b[2] - a[2] * b[1]) / volume,
    (a[2] * b[0] - a[0] * b[2]) / volume,
    (a[0] * b[1] - a[1] * b[0]) / volume,
  ];

  // Plane normal = h*a* + k*b* + l*c*
  const nx = h * aStar[0] + k * bStar[0] + l * cStar[0];
  const ny = h * aStar[1] + k * bStar[1] + l * cStar[1];
  const nz = h * aStar[2] + k * bStar[2] + l * cStar[2];
  const len = Math.sqrt(nx * nx + ny * ny + nz * nz);
  if (len < 1e-10) return;

  // Simplified: rotate to look along the normal (best-effort)
  // Actual rotation requires full quat → skip for now (3Dmol has limited support)
  try {
    viewer.rotate('x', nx / len);
    viewer.rotate('y', ny / len);
    viewer.rotate('z', nz / len);
  } catch {
    // Rotation may not be supported in all 3Dmol builds
  }
}

// ─── Atom Selection ───

export function selectAtom(
  config: ViewerConfig,
  atomIndex: number,
): ViewerConfig {
  const selected = [...config.selectedAtomIndices];
  const idx = selected.indexOf(atomIndex);
  if (idx >= 0) {
    selected.splice(idx, 1);
  } else {
    selected.push(atomIndex);
  }
  return { ...config, selectedAtomIndices: selected };
}

export function selectMolecule(
  atoms: Atom[],
  bonds: Bond[],
  startAtomIndex: number,
): number[] {
  // BFS to find all connected atoms
  const adj = new Map<number, number[]>();
  for (const b of bonds) {
    if (!adj.has(b.atom1)) adj.set(b.atom1, []);
    if (!adj.has(b.atom2)) adj.set(b.atom2, []);
    adj.get(b.atom1)!.push(b.atom2);
    adj.get(b.atom2)!.push(b.atom1);
  }

  const visited = new Set<number>();
  const queue = [startAtomIndex];
  while (queue.length > 0) {
    const curr = queue.shift()!;
    if (visited.has(curr)) continue;
    visited.add(curr);
    for (const nei of (adj.get(curr) || [])) {
      if (!visited.has(nei)) queue.push(nei);
    }
  }
  return Array.from(visited);
}

export function hideSelectedAtoms(
  config: ViewerConfig,
): ViewerConfig {
  // The actual hiding is done in ViewerCanvas by not rendering selected atoms
  // This function returns config with a flag; ViewerCanvas reads it
  return { ...config };
}

// ─── Bond Editing ───

export interface BondOverride {
  atom1: number;
  atom2: number;
  order: 1 | 2 | 3;
}

export function setBondOrder(
  overrides: BondOverride[],
  atom1: number,
  atom2: number,
  order: 1 | 2 | 3,
): BondOverride[] {
  const filtered = overrides.filter(
    (o) => !((o.atom1 === atom1 && o.atom2 === atom2) ||
              (o.atom1 === atom2 && o.atom2 === atom1)),
  );
  filtered.push({ atom1, atom2, order });
  return filtered;
}

export function removeBondOverride(
  overrides: BondOverride[],
  atom1: number,
  atom2: number,
): BondOverride[] {
  return overrides.filter(
    (o) => !((o.atom1 === atom1 && o.atom2 === atom2) ||
              (o.atom1 === atom2 && o.atom2 === atom1)),
  );
}

// ─── Undo Stack (max 5 steps) ───

export interface UndoSnapshot {
  timestamp: number;
  config: ViewerConfig;
  atoms: Atom[];
  description: string;
}

export class UndoManager {
  private stack: UndoSnapshot[] = [];
  private maxSteps = 5;

  capture(config: ViewerConfig, atoms: Atom[], description: string): UndoSnapshot {
    const snap: UndoSnapshot = {
      timestamp: Date.now(),
      config: structuredClone(config),
      atoms: structuredClone(atoms),
      description,
    };
    return snap;
  }

  push(snapshot: UndoSnapshot): void {
    this.stack.push(snapshot);
    if (this.stack.length > this.maxSteps) {
      this.stack.shift();
    }
  }

  pop(): UndoSnapshot | null {
    return this.stack.pop() || null;
  }

  get canUndo(): boolean {
    return this.stack.length > 0;
  }

  clear(): void {
    this.stack = [];
  }
}

// ─── CIF Support ───

export interface CifBlock {
  name: string;
  data: string;
}

export function parseCifBlocks(cifText: string): CifBlock[] {
  const blocks: CifBlock[] = [];
  const lines = cifText.split('\n');
  let currentBlock: CifBlock | null = null;

  for (const line of lines) {
    if (line.startsWith('data_')) {
      if (currentBlock) blocks.push(currentBlock);
      currentBlock = { name: line.trim(), data: line + '\n' };
    } else if (currentBlock) {
      currentBlock.data += line + '\n';
    }
  }
  if (currentBlock) blocks.push(currentBlock);
  return blocks;
}

// ─── Apply Full Config (main entry point) ───

export function applyConfig(
  viewer: ThreeDMolViewer,
  config: ViewerConfig,
  _atoms?: Atom[],
): void {
  applyStylePreset(viewer, config);
  applyMaterial(viewer, config.material);
  applyLightingPreset(viewer, config.lighting);
  setProjection(viewer, config.projection);
  setAutoSpin(viewer, config.autoSpin, config.autoSpinSpeed);
  setBackgroundColor(viewer, config.backgroundColor);

  // Unit cell
  if (config.showUnitCell) {
    viewer.addUnitCell({});
  } else {
    try { viewer.removeUnitCell?.(); } catch { /* not all builds have this */ }
  }
}

// ─── Legacy / Compat Exports (needed by ViewerCanvas / StructureViewer) ───

/** Alias kept for backwards compatibility — ViewerCanvas still calls setBaseStyle. */
export const setBaseStyle = applyStylePreset;

/** Rotate camera to look at a cube face. String = face name from ViewCube. */
export function rotateToFace(viewer: ThreeDMolViewer, face: string): void {
  const angles: Record<string, [number, number, number]> = {
    front:  [0, 0, 0],
    back:   [0, 180, 0],
    right:  [0, 90, 0],
    left:   [0, -90, 0],
    top:    [90, 0, 0],
    bottom: [-90, 0, 0],
  };
  const a = angles[face];
  if (!a) return;
  try {
    viewer.rotate('x', a[0]);
    viewer.rotate('y', a[1]);
    viewer.rotate('z', a[2]);
    viewer.render();
  } catch { /* ignore */ }
}

/** Read the viewer background color from CSS custom property. */
export function getViewerBackgroundColor(): string {
  if (typeof document === 'undefined') return '#1a1a2e';
  // Try .lattice-viewer scope first (where --viewer-bg lives), fall back to root.
  const el = document.querySelector('.lattice-viewer') || document.documentElement;
  const style = getComputedStyle(el);
  const v = style.getPropertyValue('--viewer-bg').trim();
  if (v) return v;
  // Fallback: read matgen variable directly from root
  const root = getComputedStyle(document.documentElement);
  return root.getPropertyValue('--matgen-color-bg-viewer').trim() || '#1a1a2e';
}

/**
 * Load 3Dmol.js — prefer the locally-installed npm package,
 * fall back to global $3Dmol (if loaded by external script).
 */
let _3dmolPromise: Promise<any> | null = null;
export function load3Dmol(): Promise<any> {
  if (_3dmolPromise) return _3dmolPromise;
  _3dmolPromise = (async () => {
    if (typeof window === 'undefined') throw new Error('load3Dmol must run in a browser');
    // Prefer the bundled npm package (works with Vite's dynamic import).
    try {
      const mod = await import('3dmol');
      if (mod?.default || mod?.$3Dmol) return mod.default ?? mod.$3Dmol ?? mod;
      return mod; // Some exports expose $3Dmol as default or named export
    } catch {
      /* import may fail in some builds; fall through */
    }
    // Fallback: check for globally-loaded $3Dmol.
    const win = window as unknown as Record<string, unknown>;
    if (win.$3Dmol) return win.$3Dmol;
    // Last resort: CDN (may be slow/blocked in China).
    await new Promise<void>((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://3dmol.csb.pitt.edu/build/3Dmol.js';
      script.async = true;
      script.onload = () => resolve();
      script.onerror = () => reject(new Error('Failed to load 3Dmol.js from CDN'));
      document.head.appendChild(script);
    });
    return (window as unknown as Record<string, unknown>).$3Dmol;
  })();
  return _3dmolPromise;
}

/**
 * Expand a Structure into a flat DisplayAtom[] array, replicating atoms
 * for each supercell repeat so 3Dmol can render them individually.
 */
export function buildDisplayAtoms(
  structure: Structure,
  supercell: [number, number, number],
): DisplayAtom[] {
  const out: DisplayAtom[] = [];
  let serial = 1;
  const [nx, ny, nz] = supercell;

  for (let ix = 0; ix < nx; ix++) {
    for (let iy = 0; iy < ny; iy++) {
      for (let iz = 0; iz < nz; iz++) {
        for (const atom of structure.atoms) {
          const [cx, cy, cz] = atom.cartesian;
          out.push({
            serial: serial++,
            rawIndex: atom.index,
            element: atom.element,
            x: cx + ix,
            y: cy + iy,
            z: cz + iz,
          });
        }
      }
    }
  }
  return out;
}

/**
 * Push DisplayAtom[] into the 3Dmol viewer as an XYZ model.
 * 3Dmol doesn't have a direct "addAtoms" API, so we serialize to XYZ text.
 * After addModel we must explicitly call atom methods to trigger parsing.
 */
export function loadAtomsIntoViewer(
  viewer: ThreeDMolViewer,
  atoms: DisplayAtom[],
): void {
  // Build XYZ format string
  const lines = [`${atoms.length}`, 'Loaded structure'];
  for (const a of atoms) {
    lines.push(`${a.element} ${a.x.toFixed(4)} ${a.y.toFixed(4)} ${a.z.toFixed(4)}`);
  }
  const xyz = lines.join('\n');

  (viewer as unknown as Record<string, (...args: unknown[]) => unknown>).removeAllModels?.();
  (viewer as unknown as Record<string, (...args: unknown[]) => unknown>).addModel?.(xyz, 'xyz');

  // CRITICAL: after addModel, must call internal atomize to convert raw text → atom objects.
  // Without this, setStyle/render find zero atoms and nothing displays.
  try {
    const m = (viewer as unknown as { getModel?: () => unknown }).getModel?.();
    if (m && typeof m === 'object' && 'atomize' in m && typeof (m as { atomize?: () => void }).atomize === 'function') {
      (m as { atomize: () => void }).atomize();
    }
  } catch {
    /* atomize may not exist in all 3Dmol builds; try alternative approach */
    try {
      // Force atom creation by calling getSelectedAtoms or similar
      const v = viewer as unknown as Record<string, () => unknown>;
      v.getSelectedAtoms?.();
    } catch { /* ignore */ }
  }
}

/** Reset camera to fit the full structure. */
export function resetView(viewer: ThreeDMolViewer, _structure: Structure | null): void {
  try {
    viewer.zoomTo({});
    viewer.render();
  } catch { /* ignore */ }
}

/** Draw unit cell wireframe + lattice edges. */
export function drawUnitCell(
  viewer: ThreeDMolViewer,
  lattice: Structure['lattice'],
  supercell: [number, number, number],
): void {
  if (!lattice?.vectors) return;
  try {
    viewer.removeUnitCell?.();
    const v = lattice.vectors as [number[], number[], number[]];
    viewer.addUnitCell({
      box: {
        ax: v[0][0] * supercell[0],
        ay: v[0][1] * supercell[0],
        az: v[0][2] * supercell[0],
        bx: v[1][0] * supercell[1],
        by: v[1][1] * supercell[1],
        bz: v[1][2] * supercell[1],
        cx: v[2][0] * supercell[2],
        cy: v[2][1] * supercell[2],
        cz: v[2][2] * supercell[2],
      },
      color: '#888888',
      linewidth: 1.5,
    });
  } catch { /* ignore */ }
}

/** Configure scene lighting. */
export function setupLighting(viewer: ThreeDMolViewer): void {
  // 3Dmol applies lighting internally; this is a hook for future tuning.
  try {
    viewer.render();
  } catch { /* ignore */ }
}

/** Enable hover highlight on atoms (3Dmol setHover). */
export function enableAtomHover(viewer: ThreeDMolViewer): void {
  try {
    const v = viewer as unknown as Record<string, (sel: unknown, cb: (atom: { elem?: string }) => string) => void>;
    v.setHover?.({}, (atom: { elem?: string }) => {
      return `Element: ${atom.elem || 'unknown'}`;
    });
  } catch { /* setHover not in all builds */ }
}

/**
 * Play a gentle slow-rotation animation after a structure loads.
 * Uses 3Dmol's built-in spin, then stops after `duration` ms.
 */
export function playStructureLoadAnimation(
  viewer: ThreeDMolViewer,
  _el: HTMLElement,
  duration = 3000,
): void {
  try {
    viewer.spin(true);
    setTimeout(() => {
      try { viewer.spin(false); } catch { /* ignore */ }
    }, duration);
  } catch { /* ignore */ }
}

/**
 * Apply per-atom selection highlight on top of the base style.
 * Called by useStructureRender hook.
 */
export function applySelectionStyles(
  viewer: ThreeDMolViewer,
  config: ViewerConfig,
  displayAtoms: DisplayAtom[],
  selectedIndices: number[],
): void {
  if (selectedIndices.length === 0) return;

  const sc = config.atomScale;
  const br = config.bondRadius;

  for (const rawIdx of selectedIndices) {
    const serials = displayAtoms
      .filter((a) => a.rawIndex === rawIdx)
      .map((a) => a.serial);

    for (const s of serials) {
      viewer.setStyle(
        { serial: s },
        {
          sphere: { radius: sc * 1.6, color: 'magenta', opacity: 0.7 },
          stick:  { radius: br * 1.3, color: 'magenta' },
        },
      );
    }
  }
}
