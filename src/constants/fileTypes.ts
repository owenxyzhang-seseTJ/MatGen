/**
 * Shared file-type constants for structure file import.
 *
 * Used by DragDropOverlay, StructureViewer, and any other component
 * that needs to validate accepted structure file extensions.
 */

/** Lowercase extensions accepted for structure file import. */
export const ACCEPTED_EXTS = new Set([
  '.cif', '.cif_', '.poscar', '.vasp',
  '.xyz', '.mol', '.mol2', '.pdb',
]);

/** HTML accept attribute value for file input. */
export const ACCEPTED_MIME = '.cif,.poscar,.vasp,.xyz,.mol,.mol2,.pdb,.cif_*';

/** Check if a filename has an accepted structure file extension. */
export function isAcceptedFile(filename: string): boolean {
  const lower = filename.toLowerCase();
  return [...ACCEPTED_EXTS].some((ext) => lower.endsWith(ext));
}

/** Human-readable list of accepted formats. */
export const ACCEPTED_FORMAT_LABELS = [
  ['CIF', '.cif'],
  ['POSCAR', '.poscar'],
  ['XYZ', '.xyz'],
  ['MOL', '.mol'],
  ['PDB', '.pdb'],
] as const;
