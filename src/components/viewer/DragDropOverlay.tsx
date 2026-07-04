/**
 * DragDropOverlay — full-viewport drag-and-drop overlay
 *
 * Codex/WorkBuddy-style: backdrop blur, large icon,
 * smooth animations, file-type validation, multi-file support.
 */
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { UploadOutlined } from '@ant-design/icons';
import { isAcceptedFile, ACCEPTED_FORMAT_LABELS } from '@/constants/fileTypes';

interface DragDropOverlayProps {
  /** Called with accepted files when one or more are dropped. */
  onFilesDropped: (files: File[]) => void;
  /** Called when the overlay is dismissed (drag leave / ESC). */
  onDismiss: () => void;
}

/**
 * Reads the first file from a DataTransferItemList (handles webkit-only
 * directory drops gracefully by falling back to the plain `files` list).
 */
function extractFiles(dt: DataTransfer): Promise<File[]> {
  const fromList: File[] = [];
  for (let i = 0; i < dt.files.length; i++) {
    const f = dt.files.item(i);
    if (f) fromList.push(f);
  }
  return Promise.resolve(fromList);
}

const DragDropOverlay: React.FC<DragDropOverlayProps> = ({
  onFilesDropped,
  onDismiss,
}) => {
  const [isOver, setIsOver] = useState(false);
  const [isActive, setIsActive] = useState(false);
  const dragDepth = useRef(0);
  const dismissRef = useRef(onDismiss);
  const filesRef = useRef<File[]>([]);
  dismissRef.current = onDismiss;

  // Reset on mount
  useEffect(() => {
    dragDepth.current = 0;
    filesRef.current = [];
  }, []);

  const showOverlay = useCallback(() => {
    setIsActive(true);
    // Allow a frame for the DOM to mount before triggering the CSS activation
    requestAnimationFrame(() => setIsOver(true));
  }, []);

  const hideOverlay = useCallback(() => {
    setIsOver(false);
    dismissRef.current();
    // Wait for fade-out transition before unmounting
    const timer = setTimeout(() => setIsActive(false), 200);
    return () => clearTimeout(timer);
  }, []);

  const handleDragEnter = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!e.dataTransfer?.types.includes('Files')) return;
    dragDepth.current++;
    if (dragDepth.current === 1) showOverlay();
  }, [showOverlay]);

  const handleDragLeave = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepth.current--;
    if (dragDepth.current <= 0) {
      dragDepth.current = 0;
      hideOverlay();
    }
  }, [hideOverlay]);

  const handleDragOver = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy';
  }, []);

  const handleDrop = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepth.current = 0;
    const files = e.dataTransfer ? [...e.dataTransfer.files] : [];
    const accepted = files.filter((f) => isAcceptedFile(f.name));
    if (accepted.length > 0) onFilesDropped(accepted);
    hideOverlay();
  }, [onFilesDropped, hideOverlay]);

  // Attach global listeners when active, cleanup on unmount
  useEffect(() => {
    if (!isActive) return;
    const opts = true as any; // useCapture = true
    window.addEventListener('dragenter', handleDragEnter, opts);
    window.addEventListener('dragleave', handleDragLeave, opts);
    window.addEventListener('dragover', handleDragOver, opts);
    window.addEventListener('drop', handleDrop, opts);
    return () => {
      window.removeEventListener('dragenter', handleDragEnter, opts);
      window.removeEventListener('dragleave', handleDragLeave, opts);
      window.removeEventListener('dragover', handleDragOver, opts);
      window.removeEventListener('drop', handleDrop, opts);
    };
  }, [isActive, handleDragEnter, handleDragLeave, handleDragOver, handleDrop]);

  // ESC to dismiss
  useEffect(() => {
    if (!isActive) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') hideOverlay();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [isActive, hideOverlay]);

  // Prevent browser default drop behaviour (opening the file)
  useEffect(() => {
    const prevent = (e: DragEvent) => { e.preventDefault(); };
    document.body.addEventListener('dragover', prevent as any);
    document.body.addEventListener('drop', prevent as any);
    return () => {
      document.body.removeEventListener('dragover', prevent as any);
      document.body.removeEventListener('drop', prevent as any);
    };
  }, []);

  if (!isActive) return null;

  return (
    <div
      className={`matgen-drop-overlay${isOver ? ' matgen-active' : ''}`}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 99999,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backdropFilter: 'blur(14px)',
        WebkitBackdropFilter: 'blur(14px)',
        backgroundColor: 'rgba(10, 10, 26, 0.6)',
        opacity: isOver ? 1 : 0,
        visibility: isOver ? 'visible' : 'hidden',
        transition: 'opacity 160ms ease, visibility 160ms ease',
        pointerEvents: 'auto',
      }}
    >
      {/* Animated border ring */}
      <div
        style={{
          position: 'absolute',
          inset: 20,
          borderRadius: 20,
          border: isOver
            ? '3px solid rgba(92, 107, 255, 0.9)'
            : '3px dashed rgba(92, 107, 255, 0.35)',
          transition: 'border 220ms ease',
          pointerEvents: 'none',
          animation: isOver
            ? 'matgen-pulse-border 1.4s ease-in-out infinite'
            : 'none',
          boxShadow: isOver
            ? 'inset 0 0 32px rgba(92, 107, 255, 0.08), 0 0 40px rgba(92, 107, 255, 0.15)'
            : 'none',
        }}
      />
      {/* Centre content */}
      <div
        style={{
          position: 'relative',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 14,
          padding: '44px 60px',
          borderRadius: 20,
          background: isOver
            ? 'rgba(92, 107, 255, 0.10)'
            : 'rgba(255,255,255,0.03)',
          border: '1px solid rgba(92, 107, 255, 0.15)',
          transition: 'background 220ms ease, border-color 220ms ease, transform 200ms ease, opacity 200ms ease',
          pointerEvents: 'none',
          transform: isOver ? 'scale(1)' : 'scale(0.96)',
          opacity: isOver ? 1 : 0,
        }}
      >
        {/* Large upload icon */}
        <div
          style={{
            fontSize: 52,
            color: isOver ? '#5c6bff' : 'rgba(92, 107, 255, 0.45)',
            transition: 'color 200ms ease, transform 200ms ease, filter 200ms ease',
            transform: isOver ? 'scale(1.08)' : 'scale(1)',
            filter: isOver ? 'drop-shadow(0 0 20px rgba(92,107,255,0.55))' : 'none',
          }}
        >
          <UploadOutlined />
        </div>

        {/* Primary text */}
        <div
          style={{
            fontSize: 20,
            fontWeight: 600,
            color: isOver ? '#fff' : 'rgba(255,255,255,0.8)',
            transition: 'color 200ms ease',
            textAlign: 'center',
            letterSpacing: '0.01em',
          }}
        >
          {isOver ? 'Release to import structure file' : 'Drop file to import structure'}
        </div>

        {/* Accepted formats */}
        <div
          style={{
            fontSize: 12,
            color: 'rgba(255,255,255,0.4)',
            textAlign: 'center',
            lineHeight: 1.7,
          }}
        >
          Accepts:{' '}
          {ACCEPTED_FORMAT_LABELS.map(
            ([label, ext], i, arr) => (
              <span key={ext}>
                <span style={{ color: 'rgba(255,255,255,0.6)' }}>{label}</span>
                {i < arr.length - 1 ? ', ' : ''}
              </span>
            ),
          )}
        </div>

        {/* ESC hint */}
        <div style={{ fontSize: 11, color: 'rgba(255,255,255,0.25)', marginTop: 2 }}>
          Press{' '}
          <kbd
            style={{
              padding: '1px 5px',
              borderRadius: 4,
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid rgba(255,255,255,0.1)',
              fontFamily: 'monospace',
              fontSize: 10,
            }}
          >
            ESC
          </kbd>{' '}
          to cancel
        </div>
      </div>
    </div>
  );
};

export default DragDropOverlay;
