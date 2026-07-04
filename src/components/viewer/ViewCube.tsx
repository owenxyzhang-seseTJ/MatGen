/**
 * MatGen — ViewCube
 *
 * 3D View Cube navigation control inspired by PyMOL / Material Studio.
 * Renders a CSS 3D cube with labeled faces; clicking a face rotates
 * the 3Dmol viewer camera to that orientation.
 *
 * Uses brand colors from CSS variables (--matgen-color-primary).
 * Includes 250ms ease-out transition on hover/click.
 */
import React, { useCallback, useMemo, useState } from 'react';
import { useT } from '@/i18n';
import type { ThreeDMolViewer } from './viewerEngine';
import { rotateToFace } from './viewerEngine';

export type ViewCubeFace = 'front' | 'back' | 'left' | 'right' | 'top' | 'bottom';

export interface ViewCubeProps {
  /** 3Dmol viewer instance; null when not yet initialized. */
  viewer: ThreeDMolViewer | null;
}

type FaceConfig = {
  label: string;
  face: ViewCubeFace;
  style: React.CSSProperties;
};

const FACE_SIZE = 60;
const HALF = FACE_SIZE / 2;
const TRANSLATE = HALF;

const ViewCube: React.FC<ViewCubeProps> = ({ viewer }) => {
  const t = useT();
  const [hoveredFace, setHoveredFace] = useState<ViewCubeFace | null>(null);

  const handleFaceClick = useCallback(
    (face: ViewCubeFace) => {
      if (!viewer) return;
      rotateToFace(viewer, face);
    },
    [viewer],
  );

  const faces: FaceConfig[] = useMemo(
    () => [
      // Front (z+)
      {
        label: t('viewer.viewCube.front'),
        face: 'front',
        style: {
          transform: `translateZ(${TRANSLATE}px)`,
          border: '1px solid var(--border)',
        },
      },
      // Back (z-)
      {
        label: t('viewer.viewCube.back'),
        face: 'back',
        style: {
          transform: `translateZ(-${TRANSLATE}px) rotateY(180deg)`,
          border: '1px solid var(--border)',
        },
      },
      // Right (x+)
      {
        label: t('viewer.viewCube.right'),
        face: 'right',
        style: {
          transform: `rotateY(90deg) translateZ(${TRANSLATE}px)`,
          border: '1px solid var(--border)',
        },
      },
      // Left (x-)
      {
        label: t('viewer.viewCube.left'),
        face: 'left',
        style: {
          transform: `rotateY(-90deg) translateZ(${TRANSLATE}px)`,
          border: '1px solid var(--border)',
        },
      },
      // Top (y+)
      {
        label: t('viewer.viewCube.top'),
        face: 'top',
        style: {
          transform: `rotateX(90deg) translateZ(${TRANSLATE}px)`,
          border: '1px solid var(--border)',
        },
      },
      // Bottom (y-)
      {
        label: t('viewer.viewCube.bottom'),
        face: 'bottom',
        style: {
          transform: `rotateX(-90deg) translateZ(${TRANSLATE}px)`,
          border: '1px solid var(--border)',
        },
      },
    ],
    [t],
  );

  return (
    <div
      style={{
        position: 'absolute',
        top: 12,
        right: 12,
        width: FACE_SIZE,
        height: FACE_SIZE,
        perspective: 200,
        zIndex: 10,
        pointerEvents: 'auto',
      }}
      title={t('viewer.viewCube.title')}
    >
      <div
        style={{
          width: FACE_SIZE,
          height: FACE_SIZE,
          position: 'relative',
          transformStyle: 'preserve-3d',
          transform: 'rotateX(-15deg) rotateY(15deg)',
          transition: 'transform 250ms ease-out',
        }}
      >
        {faces.map(({ label, face, style }) => (
          <div
            key={face}
            onClick={() => handleFaceClick(face)}
            onMouseEnter={() => setHoveredFace(face)}
            onMouseLeave={() => setHoveredFace(null)}
            style={{
              position: 'absolute',
              width: FACE_SIZE,
              height: FACE_SIZE,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: 12,
              fontWeight: 600,
              color: 'var(--text)',
              background: hoveredFace === face
                ? 'var(--accent)'
                : 'var(--surface-2)',
              opacity: 0.9,
              cursor: 'pointer',
              userSelect: 'none',
              borderRadius: 2,
              transition: 'background 250ms ease-out, opacity 250ms ease-out',
              ...style,
            }}
          >
            {label}
          </div>
        ))}
      </div>
    </div>
  );
};

export default ViewCube;
