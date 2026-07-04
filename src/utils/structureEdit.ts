import { getStructure } from '@/services/api';
import { useProjectStore } from '@/stores/projectStore';

export async function applyStructureEditResult(result: unknown): Promise<boolean> {
  const data = result as any;
  const inlineStructure = data?.new_structure || data?.newStructure || data?.structure;
  const newStructureId =
    data?.new_structure_id ||
    data?.newStructureId ||
    data?.structure_id ||
    data?.structureId ||
    inlineStructure?.structureId;
  if (!newStructureId && !inlineStructure?.structureId) return false;

  const nextStructure = newStructureId
    ? await getStructure(String(newStructureId)).catch(() => inlineStructure)
    : inlineStructure;
  if (!nextStructure?.structureId) return false;

  const changedAtoms = Array.isArray(data?.changed_atoms) ? data.changed_atoms : [];
  const changedIndices = changedAtoms
    .map((item: any) => Number(item?.after?.index ?? item?.index))
    .filter((value: number) => Number.isFinite(value));

  const store = useProjectStore.getState();
  store.addStructure(nextStructure);
  store.setCurrentStructure(nextStructure);
  store.setHighlightedAtomIndices(changedIndices);
  store.setSelectedAtomIndices(changedIndices);
  return true;
}
