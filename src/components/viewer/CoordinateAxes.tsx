/**
 * MatGen — CoordinateAxes
 *
 * Renders a coordinate axes indicator in the 3D viewer corner,
 * similar to PyMOL/VMD. The axes rotate with the scene to show
 * the current view orientation.
 *
 * Uses SVG overlay with CSS 3D transforms to mirror the camera rotation.
 */

import React, { useEffect, useRef, useState } from 'react';
import type { ThreeDMolViewer } from './viewerEngine';

export interface CoordinateAxesProps {
  /** 3Dmol viewer instance to track camera rotation */
  viewer: ThreeDMolViewer | null;
  /** Size of the axes indicator in pixels */
  size?: number;
}

interface AxisInfo {
  label: string;
  color: string;
  x2: number;
  y2: number;
}

const AXES: AxisInfo[] = [
  { label: 'X', color: '#EF4444', x2: 50, y2: 0 },   // Red, pointing right
  { label: 'Y', color: '#22C55E', x2: 0, y2: 50 },   // Green, pointing down
  { label: 'Z', color: '#3B82F6', x2: 35, y2: 35 },  // Blue, pointing diagonal
];

const SVG_SIZE = 80;
const ORIGIN = 10;
const LABEL_OFFSET = 14;

/**
 * Extract rotation from 3Dmol viewer and convert to CSS 3D transform.
 * This is a best-effort approach that tracks the viewer for camera changes.
 */
function useCameraRotation(viewer: ThreeDMolViewer | null): string {
  const [transform, setTransform] = useState('');

  useEffect(() => {
    if (!viewer) {
      setTransform('');
      return;
    }

    let cancelled = false;
    let rafId: number | null = null;

    const updateRotation = () => {
      if (cancelled || !viewer) return;

      try {
        // 3Dmol stores the underlying Three.js camera.
        // We try to access it via the internal `_camera` or `camera` property.
        const anyViewer = viewer as unknown as {
          _camera?: { rotation: { x: number; y: number; z: number; w: number } };
          camera?: { rotation: { x: number; y: number; z: number; w: number } };
          getView?: () => { eye?: number[]; center?: number[]; up?: number[] };
          glrenderer?: { domElement?: HTMLCanvasElement };
        };

        // Try to get camera rotation directly
        const camera = anyViewer._camera ?? anyViewer.camera;
        if (camera?.rotation) {
          const { x, y, z, w } = camera.rotation;
          // Convert quaternion to Euler angles (simplified)
          const sy = 2 * (w * z + x * y);
          const cy = 1 - 2 * (y * y + z * z);
          const yaw = Math.atan2(sy, cy) * (180 / Math.PI);

          const sp = 2 * (w * y - z * x);
          const pitch = Math.asin(Math.max(-1, Math.min(1, sp))) * (180 / Math.PI);

          setTransform(`rotateX(${-pitch}deg) rotateY(${-yaw}deg)`);
        } else {
          // Fallback: use getView() to estimate rotation
          const view = anyViewer.getView?.();
          if (view?.eye && view?.center) {
            const [ex, ey, ez] = view.eye;
            const [cx, cy, cz] = view.center;
            const dx = ex - cx;
            const dy = ey - cy;
            const dz = ez - cz;

            // Simplified: use eye position to estimate rotation
            const azimuth = Math.atan2(dx, dz) * (180 / Math.PI);
            const elevation = Math.atan2(ey, Math.sqrt(dx * dx + dz * dz)) * (180 / Math.PI);

            setTransform(`rotateX(${-elevation}deg) rotateY(${-azimuth}deg)`);
          }
        }
      } catch {
        // Camera access is best-effort
      }

      if (!cancelled) {
        rafId = requestAnimationFrame(updateRotation);
      }
    };

    // Start animation frame loop
    rafId = requestAnimationFrame(updateRotation);

    return () => {
      cancelled = true;
      if (rafId !== null) {
        cancelAnimationFrame(rafId);
      }
    };
  }, [viewer]);

  return transform;
}

const CoordinateAxes: React.FC<CoordinateAxesProps> = ({
  viewer,
  size = SVG_SIZE,
}) => {
  const transform = useCameraRotation(viewer);
  const containerRef = useRef<HTMLDivElement>(null);

  return (
    <div
      ref={containerRef}
      style={{
        position: 'absolute',
        left: 12,
        bottom: 12,
        width: size,
        height: size,
        pointerEvents: 'none',
        zIndex: 10,
      }}
      className="matgen-coordinate-axes"
    >
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${SVG_SIZE} ${SVG_SIZE}`}
        style={{
          width: '100%',
          height: '100%',
          filter: 'drop-shadow(0 0 3px rgba(0,0,0,0.3))',
          transformStyle: 'preserve-3d',
          transition: 'transform 0.05s linear',
        }}
      >
        {/* Background circle for better visibility */}
        <circle
          cx={SVG_SIZE / 2}
          cy={SVG_SIZE / 2}
          r={SVG_SIZE / 2 - 2}
          fill="rgba(255, 255, 255, 0.85)"
          stroke="rgba(0, 0, 0, 0.1)"
          strokeWidth={1}
        />

        {/* Coordinate axes */}
        <g style={{ transform: transform || 'none' }}>
          {AXES.map((axis) => (
            <g key={axis.label}>
              {/* Axis line */}
              <line
                x1={SVG_SIZE / 2}
                y1={SVG_SIZE / 2}
                x2={SVG_SIZE / 2 + axis.x2}
                y2={SVG_SIZE / 2 + axis.y2}
                stroke={axis.color}
                strokeWidth={2.5}
                strokeLinecap="round"
                style={{
                  filter: `drop-shadow(0 0 2px ${axis.color})`,
                }}
              />
              {/* Axis label */}
              <text
                x={SVG_SIZE / 2 + axis.x2 * (LABEL_OFFSET / 50)}
                y={SVG_SIZE / 2 + axis.y2 * (LABEL_OFFSET / 50)}
                fill={axis.color}
                fontSize={12}
                fontWeight="bold"
                fontFamily="monospace"
                textAnchor="middle"
                dominantBaseline="central"
                style={{
                  filter: `drop-shadow(0 0 2px ${axis.color})`,
                }}
              >
                {axis.label}
              </text>
            </g>
          ))}
        </g>
      </svg>
    </div>
  );
};

export default CoordinateAxes;
