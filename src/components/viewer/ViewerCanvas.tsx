/**
 * MatGen — ViewerCanvas
 *
 * Owns the 3Dmol viewer lifecycle: creates the WebGL viewer inside a
 * container div, pushes atoms when the structure changes, restyles
 * when config changes, highlights selections, and tears everything
 * down on unmount. Rendering work is dispatched to the
 * `useStructureRender` hook.
 */
import React, { useEffect, useRef, useState } from 'react';
import type { $3Dmol } from '3dmol';
import type { Structure } from '@/types';
import {
  type DisplayAtom,
  type ThreeDMolViewer,
  type ViewerConfig,
  buildDisplayAtoms,
  drawUnitCell,
  enableAtomHover,
  getViewerBackgroundColor,
  load3Dmol,
  loadAtomsIntoViewer,
  playStructureLoadAnimation,
  resetView,
  setBaseStyle,
  setupLighting,
} from './viewerEngine';

export interface ViewerCanvasProps {
  config: ViewerConfig;
  structure: Structure | null;
  selectedIndices?: number[];
  onAtomClick?: (atomIndex: number) => void;
  onReady?: (viewer: ThreeDMolViewer) => void;
}

const ViewerCanvas: React.FC<ViewerCanvasProps> = ({
  config,
  structure,
  selectedIndices = [],
  onAtomClick,
  onReady,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const viewerRef = useRef<ThreeDMolViewer | null>(null);
  const displayAtomsRef = useRef<DisplayAtom[]>([]);
  const onAtomClickRef = useRef(onAtomClick);
  const onReadyRef = useRef(onReady);
  // D4: track structure load animation
  const prevStructureIdRef = useRef<string | null>(null);
  // Track whether viewer has been created (async init)
  const [viewerReady, setViewerReady] = useState(false);

  // Keep latest callbacks without re-running the create-viewer effect.
  useEffect(() => {
    onAtomClickRef.current = onAtomClick;
  }, [onAtomClick]);
  useEffect(() => {
    onReadyRef.current = onReady;
  }, [onReady]);

  // ─── Create / destroy viewer once per container ───
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let cancelled = false;
    let resizeObserver: ResizeObserver | null = null;
    let localViewer: ThreeDMolViewer | null = null;

    (async () => {
      try {
        const $3Dmol = await load3Dmol();
        if (cancelled || !container) return;

        // Ensure a clean slate (React strict mode may mount twice).
        container.innerHTML = '';
        const viewer = $3Dmol.createViewer(container, {
          backgroundColor: getViewerBackgroundColor(),
        antialias: true,
        antialiasAlpha: 0.1,
      }) as ThreeDMolViewer;
        localViewer = viewer;
        viewerRef.current = viewer;

        // Force initial resize so 3Dmol computes correct canvas dimensions.
        // Without this, mouse interaction (rotate/zoom) may not bind correctly.
        try { viewer.resize?.(); } catch { /* ignore */ }

        setViewerReady(true);

        // Click → atom index callback. Map 3Dmol atom serial back to rawIndex.
        try {
          viewer.setClickable?.({}, true, (atom: unknown) => {
            const a = atom as Record<string, unknown>;
            // 3Dmol provides: serial (1-based), elem, x, y, z, etc.
            // Try our custom rawIndex first, fall back to serial-1.
            const raw = typeof a.rawIndex === 'number' ? a.rawIndex :
                        typeof a.serial === 'number' ? a.serial - 1 : -1;
            if (Number.isFinite(raw) && raw >= 0) {
              onAtomClickRef.current?.(raw);
            }
          });
        } catch {
          // setClickable is best-effort across 3Dmol versions.
        }

        onReadyRef.current?.(viewer);

        // D3: enable atom hover highlight
        try {
          enableAtomHover(viewer);
        } catch {
          /* ignore — hover is cosmetic */
        }

        // Observe container resize → keep WebGL canvas in sync.
        resizeObserver = new ResizeObserver(() => {
          try {
            viewer.resize?.();
            viewer.render();
          } catch {
            /* ignore transient resize errors */
          }
        });
        resizeObserver.observe(container);
      } catch (err) {
        // eslint-disable-next-line no-console
        console.error('[MatGen ViewerCanvas] failed to init 3Dmol:', err);
      }
    })();

    return () => {
      cancelled = true;
      setViewerReady(false);
      if (resizeObserver) {
        resizeObserver.disconnect();
        resizeObserver = null;
      }
      if (localViewer) {
        try {
          localViewer.clear?.();
        } catch {
          /* ignore */
        }
      }
      if (container) container.innerHTML = '';
      viewerRef.current = null;
      displayAtomsRef.current = [];
    };
  }, []);

  // ─── Structure changed: rebuild atoms + base style + unit cell + lighting ───
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    if (!structure) {
      try {
        viewer.removeAllModels?.();
        viewer.removeAllShapes?.();
        viewer.render();
      } catch {
        /* ignore */
      }
      displayAtomsRef.current = [];
      return;
    }

    const atoms = buildDisplayAtoms(structure, config.supercell);
    displayAtomsRef.current = atoms;
    loadAtomsIntoViewer(viewer, atoms);

    try {
      viewer.removeAllShapes?.();
    } catch {
      /* ignore */
    }

    setBaseStyle(viewer, config);
    if (config.showUnitCell) {
      drawUnitCell(viewer, structure.lattice, config.supercell);
    }
    setupLighting(viewer);
    resetView(viewer, structure);
    viewer.render();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [structure?.structureId, structure?.version, config.supercell.join(','), viewerReady]);

  // D4: Structure load animation – fires when a new structure is loaded
  useEffect(() => {
    const viewer = viewerRef.current;
    const el = containerRef.current;
    if (!structure?.structureId || !viewer || !el) return;
    if (prevStructureIdRef.current === structure.structureId) return;
    prevStructureIdRef.current = structure.structureId;

    // Phase 1: CSS fade-in burst
    el.classList.remove('matgen-structure-appear');
    // Force reflow so removing + re-adding triggers restart
    void el.offsetWidth;
    el.classList.add('matgen-structure-appear');
    const onAnimEnd = () => {
      el?.classList.remove('matgen-structure-appear');
    };
    el.addEventListener('animationend', onAnimEnd, { once: true });

    // Phase 2: gentle slow-rotation (3 s)
    try {
      playStructureLoadAnimation(viewer, el, 3000);
    } catch { /* cosmetic — ignore */ }

    return () => {
      el?.classList.remove('matgen-structure-appear');
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [structure?.structureId]);

  // ─── Config changed: restyle (without rebuilding atoms) ───
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !structure) return;

    try {
      viewer.removeAllShapes?.();
    } catch {
      /* ignore */
    }

    setBaseStyle(viewer, config);
    if (config.showUnitCell) {
      drawUnitCell(viewer, structure.lattice, config.supercell);
    }
    try {
      viewer.setBackgroundColor?.(config.backgroundColor);
    } catch {
      /* ignore */
    }
    viewer.render();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    config.displayMode,
    config.atomScale,
    config.bondRadius,
    config.showUnitCell,
    config.backgroundColor,
  ]);

  // ─── Selection changed: re-apply selection highlight (on top of base style) ───
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    // Re-apply base style to clear any prior selection overrides, then add selection.
    setBaseStyle(viewer, config);
    if (structure && config.showUnitCell) {
      drawUnitCell(viewer, structure.lattice, config.supercell);
    }
    if (selectedIndices.length) {
      const selectedSerials = resolveSelectedSerials(displayAtomsRef.current, selectedIndices);
      for (const serial of selectedSerials) {
        viewer.setStyle(
          { serial },
          {
            sphere: { radius: Math.max(0.5, config.atomScale * 1.5), color: 'magenta' },
            stick: { radius: Math.max(0.12, config.bondRadius * 1.2), color: 'magenta' },
          },
        );
      }
    }
    viewer.render();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedIndices, config.displayMode, config.atomScale, config.bondRadius]);

  return (
    <div
      ref={containerRef}
      style={{
        position: 'absolute',
        inset: 0,
        width: '100%',
        height: '100%',
        background: 'var(--viewer-bg)',
      }}
    />
  );
};

/**
 * Map raw atom indices → 3Dmol serials. When a supercell is active the
 * same raw index appears multiple times; we highlight all copies so
 * the user sees the selection propagate across periodic images.
 */
function resolveSelectedSerials(atoms: DisplayAtom[], rawIndices: number[]): number[] {
  if (!rawIndices.length) return [];
  const wanted = new Set(rawIndices);
  const out: number[] = [];
  for (const a of atoms) {
    if (wanted.has(a.rawIndex)) out.push(a.serial);
  }
  return out;
}

export default ViewerCanvas;
