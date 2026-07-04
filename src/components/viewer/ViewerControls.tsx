/**
 * MatGen — ViewerControls
 *
 * Bottom control panel for the 3D structure viewer: supercell a/b/c,
 * atom scale, bond radius, and background color. Compact layout that
 * floats over the bottom-right of the canvas.
 */
import React from 'react';
import { ColorPicker, InputNumber, Slider } from 'antd';
import type { ViewerConfig } from './viewerEngine';

export interface ViewerControlsProps {
  config: ViewerConfig;
  onChange: (patch: Partial<ViewerConfig>) => void;
}

const labelStyle: React.CSSProperties = {
  fontSize: 12,
  color: 'var(--matgen-color-text-secondary)',
  userSelect: 'none',
  minWidth: 44,
};

const axisLabelStyle: React.CSSProperties = {
  fontSize: 11,
  color: 'var(--matgen-color-text-tertiary)',
  width: 12,
  textAlign: 'right' as const,
};

const rowStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: 6,
};

const ViewerControls: React.FC<ViewerControlsProps> = ({ config, onChange }) => {
  const setSupercellAxis = (axis: 0 | 1 | 2, value: number | null) => {
    const next: [number, number, number] = [...config.supercell];
    next[axis] = Math.min(5, Math.max(1, Number(value ?? 1)));
    onChange({ supercell: next });
  };

  return (
    <div
      className="mg-viewer-control-panel"
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
        fontSize: 12,
      }}
    >
      {/* Supercell a/b/c */}
      <div style={rowStyle}>
        <span style={labelStyle}>Supercell</span>
        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          {([0, 1, 2] as const).map((i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 3 }}>
              <span style={axisLabelStyle}>{['a', 'b', 'c'][i]}</span>
              <InputNumber
                size="small"
                min={1}
                max={5}
                value={config.supercell[i]}
                controls={false}
                style={{ width: 44 }}
                onChange={(v) => setSupercellAxis(i, v)}
              />
            </div>
          ))}
        </div>
      </div>

      {/* Atom scale slider */}
      <div style={rowStyle}>
        <span style={labelStyle}>Atom</span>
        <Slider
          min={0.2}
          max={1.0}
          step={0.02}
          value={config.atomScale}
          onChange={(v) => onChange({ atomScale: Array.isArray(v) ? v[0] : v })}
          style={{ flex: 1, margin: 0 }}
          tooltip={{ open: false }}
        />
        <span style={{ ...axisLabelStyle, width: 32 }}>
          {config.atomScale.toFixed(2)}
        </span>
      </div>

      {/* Bond radius slider */}
      <div style={rowStyle}>
        <span style={labelStyle}>Bond</span>
        <Slider
          min={0.05}
          max={0.3}
          step={0.01}
          value={config.bondRadius}
          onChange={(v) => onChange({ bondRadius: Array.isArray(v) ? v[0] : v })}
          style={{ flex: 1, margin: 0 }}
          tooltip={{ open: false }}
        />
        <span style={{ ...axisLabelStyle, width: 32 }}>
          {config.bondRadius.toFixed(2)}
        </span>
      </div>

      {/* Background color */}
      <div style={rowStyle}>
        <span style={labelStyle}>Background</span>
        <ColorPicker
          size="small"
          value={config.backgroundColor}
          onChangeComplete={(color) => onChange({ backgroundColor: color.toHexString() })}
        />
        <span
          style={{
            fontSize: 11,
            color: 'var(--matgen-color-text-tertiary)',
            fontFamily: 'var(--matgen-font-family-mono)',
          }}
        >
          {config.backgroundColor.toUpperCase()}
        </span>
      </div>
    </div>
  );
};

export default ViewerControls;
