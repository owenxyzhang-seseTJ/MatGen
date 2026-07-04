const GENMAT_EMBEDDED = true;
const GENMAT_ENABLE_PORE = false;

const DEFAULT_COLORS = {
  H: "#e3ebf4",
  C: "#919191",
  N: "#ababe0",
  O: "#df5e5e",
  F: "#a7d16e",
  P: "#ff9a3d",
  S: "#f6bf52",
  Cl: "#34c759",
  Br: "#c46b39",
  I: "#8d68e8",
};

const METAL_DEFAULT_COLOR = "#167a9e";

const VIEWER_I18N = {
  "zh-CN": {
    backToWorkbench: "← 返回工作台",
    resetView: "重置视角",
    saveWorkbench: "保存到工作台",
    exportSvg: "导出 SVG",
    exportPng: "导出 PNG",
    sourceTitle: "结构来源",
    sourceHeading: "工作台同步",
    sourceBody: "此独立窗口只显示从 MatGen 工作台打开的结构。请在工作台导入文件后再打开 Viewer。",
    sourceBadge: "只读入口",
    modelHeading: "模型表达",
    agentIntro: "选中原子后可以直接描述编辑，例如“把选中的 O 沿 z 方向移动 0.1 A”，Agent 会生成新结构版本并同步回工作台。",
    agentPlaceholder: "描述要检查或编辑的结构...",
    send: "发送",
    emptyTitle: "等待工作台结构",
    emptyStatus: "请从主工作台选择结构后打开结构查看器",
    gesture: "拖动旋转 · 滚轮缩放 · 右键平移",
    noStructureSave: "当前没有可保存的结构。",
    noStructureAgent: "请先从工作台打开一个结构，再使用 Viewer Agent。",
    agentSaving: "当前结构还没有工作台版本，正在先保存一次。",
    toolCall: "调用工具：",
    newStructure: "已生成新结构版本：",
    confirmation: "该操作需要在主工作台确认后继续。",
    agentError: "Agent 错误：",
    sendFailed: "发送失败：",
    viewReset: "视角已重置",
    serviceReady: "后端服务已连接",
    serviceOffline: "后端服务未连接",
    serviceChecking: "正在检测本地服务",
    directPreview: "直接预览可用",
    disorderLabel: "无序显示",
    renderStyle: "渲染样式",
    materialMood: "材质气质",
    atomScale: "原子尺度",
    bondRadius: "键半径",
    showHydrogens: "显示氢原子",
    autoAddHydrogens: "自动补氢（CNOS）",
    quickOptimize: "小分子快速优化",
    optimizeSteps: "优化步数",
    optimizeConformer: "快速优化构象",
    restoreGeometry: "恢复原始坐标",
    unitCellExpansion: "晶胞与扩胞",
    fullCrystal: "完整晶体（对称展开）",
    asymmetricUnit: "结构基元（非对称单元）",
    drawCellBox: "绘制晶胞边框与轴向",
    autoRepairBonds: "自动补全 CIF 漏键",
    cellBondHint: "载入 CIF 后可直接扩胞，也可对常见位点补全漏掉的键。",
    waitingStructure: "等待工作台结构",
    lightingCanvas: "光照与画布",
    lightingMode: "光照模式",
    shadowIntensity: "阴影强度",
    shadowRadius: "阴影半径",
    backgroundColor: "背景色",
    projectionView: "投影视图",
    perspective: "透视",
    orthographic: "正交（无透视）",
    autoRotate: "自动旋转",
    viewPresets: "视角预设",
    selectedAtomScale: "选中原子尺度",
    selectedBondRadius: "选中键半径",
    selectedColor: "选中色",
    resetSelectedAppearance: "恢复跟随全局",
    bondEditing: "化学键编辑",
    setSingleBond: "设为单键",
    setDoubleBond: "设为双键",
    setTripleBond: "设为三键",
    deleteBond: "删除这条键",
    molecularBoundingBox: "分子尺寸框",
    measureSelected: "框住当前选中分子",
    clearMeasure: "清除尺寸框",
    undoGroup: "撤回",
    undoStep: "返回上一步",
    elementColors: "元素颜色",
    structureSummary: "结构摘要与晶体参数",
    currentStructure: "当前结构",
    crystalInfo: "晶体信息",
    unitCellFormula: "完整晶胞化学式",
    notApplicable: "不适用",
    spaceGroup: "空间群",
    crystalSystem: "晶系",
    cellParameters: "晶胞参数",
    currentState: "当前状态",
    supercellSetting: "扩胞设置",
    conformerState: "构象状态",
    originalCoordinates: "原始导入坐标",
    hydrogenAtoms: "氢原子",
    sourceFileDisplay: "源文件显示",
    cifOnly: "仅 CIF 启用",
    editState: "编辑状态",
    disorderMode: "无序模式",
    showAll: "显示全部",
    atomSelection: "原子选择",
    bondEditState: "键编辑",
    selectTwoAtoms: "请选中两个原子",
    contactNote: "如有需要，欢迎联系 owenxyzhang@gmail.com。",
    cifBlock: "CIF 结构块",

    millerViewNormal: "垂直于 hkl 晶面",
    clickToSelect: "点击画布选中原子",
    selectMolecule: "选中分子",
    hideSelected: "隐藏选中原子",
    clearSelection: "清除选中",
    selectedAtomAppearance: "选中原子表达",
    selectedStyle: "选中样式",
    selectedMaterial: "选中材质",

  },
  "en-US": {
    backToWorkbench: "← Back to Workbench",
    resetView: "Reset View",
    saveWorkbench: "Save to Workbench",
    exportSvg: "Export SVG",
    exportPng: "Export PNG",
    sourceTitle: "Source",
    sourceHeading: "Workbench Sync",
    sourceBody: "This window only displays structures opened from the MatGen workbench. Import files in the workbench, then open Viewer.",
    sourceBadge: "Read-only entry",
    modelHeading: "Model Style",
    agentIntro: "Select atoms and describe an edit. The Agent will create a new structure version and sync it back to the workbench.",
    agentPlaceholder: "Describe what to inspect or edit...",
    send: "Send",
    emptyTitle: "Waiting for a workbench structure",
    emptyStatus: "Select a structure in the main workbench, then open the structure viewer",
    gesture: "Drag to rotate · Wheel to zoom · Right-click to pan",
    noStructureSave: "There is no structure to save.",
    noStructureAgent: "Open a structure from the workbench before using Viewer Agent.",
    agentSaving: "This structure has no workbench version yet. Saving it first.",
    toolCall: "Calling tool: ",
    newStructure: "New structure version created: ",
    confirmation: "This operation needs confirmation in the main workbench.",
    agentError: "Agent error: ",
    sendFailed: "Send failed: ",
    viewReset: "View reset",
    serviceReady: "Backend connected",
    serviceOffline: "Backend offline",
    serviceChecking: "Checking backend",
    directPreview: "Preview still available",
    disorderLabel: "Disorder",
    renderStyle: "Render Style",
    materialMood: "Material Mood",
    atomScale: "Atom Scale",
    bondRadius: "Bond Radius",
    showHydrogens: "Show Hydrogens",
    autoAddHydrogens: "Auto-add H (CNOS)",
    quickOptimize: "Quick Conformer Optimize",
    optimizeSteps: "Optimize Steps",
    optimizeConformer: "Optimize Conformer",
    restoreGeometry: "Restore Original Coordinates",
    unitCellExpansion: "Unit Cell & Supercell",
    fullCrystal: "Full Crystal (symmetry-expanded)",
    asymmetricUnit: "Asymmetric Unit",
    drawCellBox: "Draw cell box & axes",
    autoRepairBonds: "Auto-repair missing CIF bonds",
    cellBondHint: "After loading a CIF you can expand the cell and repair missing bonds at common sites.",
    waitingStructure: "Waiting for workbench structure",
    lightingCanvas: "Lighting & Canvas",
    lightingMode: "Lighting Mode",
    shadowIntensity: "Shadow Intensity",
    shadowRadius: "Shadow Radius",
    backgroundColor: "Background Color",
    projectionView: "Projection",
    perspective: "Perspective",
    orthographic: "Orthographic (no perspective)",
    autoRotate: "Auto-rotate",
    viewPresets: "View Presets",
    selectedAtomScale: "Selected Atom Scale",
    selectedBondRadius: "Selected Bond Radius",
    selectedColor: "Selected Color",
    resetSelectedAppearance: "Reset to global",
    bondEditing: "Bond Editing",
    setSingleBond: "Set Single Bond",
    setDoubleBond: "Set Double Bond",
    setTripleBond: "Set Triple Bond",
    deleteBond: "Delete This Bond",
    molecularBoundingBox: "Molecular Bounding Box",
    measureSelected: "Box Selected Molecule",
    clearMeasure: "Clear Bounding Box",
    undoGroup: "Undo",
    undoStep: "Undo Last Step",
    elementColors: "Element Colors",
    structureSummary: "Structure Summary & Crystal Parameters",
    currentStructure: "Current Structure",
    crystalInfo: "Crystal Info",
    unitCellFormula: "Unit Cell Formula",
    notApplicable: "N/A",
    spaceGroup: "Space Group",
    crystalSystem: "Crystal System",
    cellParameters: "Cell Parameters",
    currentState: "Current State",
    supercellSetting: "Supercell Setting",
    conformerState: "Conformer State",
    originalCoordinates: "Original imported coordinates",
    hydrogenAtoms: "Hydrogen Atoms",
    sourceFileDisplay: "Source file display",
    cifOnly: "CIF only",
    editState: "Edit State",
    disorderMode: "Disorder Mode",
    showAll: "Show all",
    atomSelection: "Atom Selection",
    bondEditState: "Bond Edit",
    selectTwoAtoms: "Select two atoms",
    contactNote: "Contact: owenxyzhang@gmail.com",
    cifBlock: "CIF Block",

    millerViewNormal: "Normal to hkl plane",
    clickToSelect: "Click canvas to select atoms",
    selectMolecule: "Select Molecule",
    hideSelected: "Hide Selected Atoms",
    clearSelection: "Clear Selection",
    selectedAtomAppearance: "Selected Atom Appearance",
    selectedStyle: "Selected Style",
    selectedMaterial: "Selected Material",

  },
  "ja-JP": {
    backToWorkbench: "← ワークベンチへ戻る",
    resetView: "視点をリセット",
    saveWorkbench: "ワークベンチへ保存",
    exportSvg: "SVGを書き出し",
    exportPng: "PNGを書き出し",
    sourceTitle: "構造ソース",
    sourceHeading: "ワークベンチ同期",
    sourceBody: "この独立ウィンドウは MatGen ワークベンチから開いた構造のみ表示します。ファイルはワークベンチで読み込んでください。",
    sourceBadge: "読み取り専用入口",
    modelHeading: "モデル表示",
    agentIntro: "原子を選択して編集内容を記述すると、Agent が新しい構造版を作成しワークベンチへ同期します。",
    agentPlaceholder: "検査または編集内容を入力...",
    send: "送信",
    emptyTitle: "ワークベンチ構造を待機中",
    emptyStatus: "メインワークベンチで構造を選択してから構造ビューアを開いてください",
    gesture: "ドラッグで回転 · ホイールでズーム · 右クリックでパン",
    noStructureSave: "保存できる構造がありません。",
    noStructureAgent: "Viewer Agent を使う前にワークベンチから構造を開いてください。",
    agentSaving: "この構造にはワークベンチ版がないため、先に保存します。",
    toolCall: "ツール呼び出し: ",
    newStructure: "新しい構造版を作成しました: ",
    confirmation: "この操作はメインワークベンチで確認が必要です。",
    agentError: "Agent エラー: ",
    sendFailed: "送信失敗: ",
    viewReset: "視点をリセットしました",
    serviceReady: "バックエンド接続済み",
    serviceOffline: "バックエンド未接続",
    serviceChecking: "バックエンド確認中",
    directPreview: "プレビューは利用可能",
    disorderLabel: "無秩序表示",
    renderStyle: "レンダースタイル",
    materialMood: "マテリアル",
    atomScale: "原子スケール",
    bondRadius: "結合半径",
    showHydrogens: "水素原子を表示",
    autoAddHydrogens: "自動水素付加（CNOS）",
    quickOptimize: "小分子最適化",
    optimizeSteps: "最適化ステップ",
    optimizeConformer: "配座を最適化",
    restoreGeometry: "元の座標に戻す",
    unitCellExpansion: "単位胞と拡張",
    fullCrystal: "完全結晶（対称展開）",
    asymmetricUnit: "非対称単位",
    drawCellBox: "単位胞枠と軸を描画",
    autoRepairBonds: "CIF 欠損結合を自動修復",
    cellBondHint: "CIF 読込後、拡胞や一般的なサイトの結合修復が可能です。",
    waitingStructure: "ワークベンチ構造を待機中",
    lightingCanvas: "ライティングとキャンバス",
    lightingMode: "ライティングモード",
    shadowIntensity: "影の強度",
    shadowRadius: "影の半径",
    backgroundColor: "背景色",
    projectionView: "投影",
    perspective: "透視",
    orthographic: "正投影（透視なし）",
    autoRotate: "自動回転",
    viewPresets: "視点プリセット",
    selectedAtomScale: "選択原子スケール",
    selectedBondRadius: "選択結合半径",
    selectedColor: "選択色",
    resetSelectedAppearance: "グローバルに戻す",
    bondEditing: "結合編集",
    setSingleBond: "単結合に設定",
    setDoubleBond: "二重結合に設定",
    setTripleBond: "三重結合に設定",
    deleteBond: "この結合を削除",
    molecularBoundingBox: "分子バウンディングボックス",
    measureSelected: "選択分子を囲む",
    clearMeasure: "ボックスをクリア",
    undoGroup: "元に戻す",
    undoStep: "前のステップに戻る",
    elementColors: "元素色",
    structureSummary: "構造サマリーと結晶パラメータ",
    currentStructure: "現在の構造",
    crystalInfo: "結晶情報",
    unitCellFormula: "単位胞化学式",
    notApplicable: "該当なし",
    spaceGroup: "空間群",
    crystalSystem: "結晶系",
    cellParameters: "単位胞パラメータ",
    currentState: "現在の状態",
    supercellSetting: "拡胞設定",
    conformerState: "配座状態",
    originalCoordinates: "元の導入座標",
    hydrogenAtoms: "水素原子",
    sourceFileDisplay: "ソースファイル表示",
    cifOnly: "CIF のみ",
    editState: "編集状態",
    disorderMode: "無秩序モード",
    showAll: "すべて表示",
    atomSelection: "原子選択",
    bondEditState: "結合編集",
    selectTwoAtoms: "2 つの原子を選択",
    contactNote: "お問い合わせ: owenxyzhang@gmail.com",
    cifBlock: "CIF ブロック",

    millerViewNormal: "hkl 面に垂直",
    clickToSelect: "キャンバスをクリックして原子を選択",
    selectMolecule: "分子を選択",
    hideSelected: "選択原子を非表示",
    clearSelection: "選択をクリア",
    selectedAtomAppearance: "選択原子の表現",
    selectedStyle: "選択スタイル",
    selectedMaterial: "選択マテリアル",

  },
};

function t(key) {
  const locale = VIEWER_I18N[state.locale] ? state.locale : "zh-CN";
  return VIEWER_I18N[locale][key] || VIEWER_I18N["zh-CN"][key] || key;
}

const COVALENT_RADII = {
  H: 0.31,
  B: 0.85,
  C: 0.76,
  N: 0.71,
  O: 0.66,
  F: 0.57,
  Si: 1.11,
  P: 1.07,
  S: 1.05,
  Cl: 1.02,
  Br: 1.2,
  I: 1.39,
};

const VDW_RADII = {
  H: 1.2,
  B: 1.92,
  C: 1.7,
  N: 1.55,
  O: 1.52,
  F: 1.47,
  Si: 2.1,
  P: 1.8,
  S: 1.8,
  Cl: 1.75,
  Br: 1.85,
  I: 1.98,
  Na: 2.27,
  K: 2.75,
  Ca: 2.31,
  Mg: 1.73,
  Zn: 1.39,
  Cu: 1.4,
  Fe: 1.94,
  Co: 1.92,
  Ni: 1.63,
};

const SPECIAL_PLANAR_MEASURE_FORMULAS = new Set([
  "C2H2",
  "C2H4",
]);

const state = {
  baseFileName: "4,4'- 联吡啶.mol",
  originalText: "",
  sourceText: "",
  rawText: "",
  format: "sdf",
  fileName: "4,4'- 联吡啶.mol",
  isCrystal: false,
  currentElements: [],
  elementColors: {},
  atomCount: 0,
  coordinateOverrides: null,
  baseModel: null,
  optimizationSummary: "原始导入坐标",
  optimizationRunning: false,
  generatedHydrogenCount: 0,
  cifBlocks: [],
  selectedCifBlock: 0,
  cifDisorderOptions: [],
  selectedDisorderMode: "all",
  crystalCell: null,
  renderAtomCount: 0,
  sourceAtomCount: 0,
  completedBondCount: 0,
  pickedAtomIndices: new Set(),
  hiddenAtomIndices: new Set(),
  manualBondOverrides: new Map(),
  atomAppearanceOverrides: new Map(),
  selectionAppearance: {
    color: "#ffc857",
    stylePreset: "ball-stick",
    materialPreset: "ceramic",
    atomScale: 0.56,
    bondRadius: 0.16,
  },
  devBoundingBox: null,
  devPore: {
    probePreset: "H2",
    customProbeRadius: 1.2,
    surfaceMode: "accessible-void",
    componentFilter: "all",
    percolationFilter: "any",
    colorMode: "diameter",
    solidColor: "#5ac8fa",
    opacity: 0.38,
    smoothing: 1,
    highAccuracy: true,
    showRawOutput: false,
    loading: false,
    mesh: null,
    analysisResults: [],
    rawOutput: "",
    legendRange: null,
    cell: null,
  },
  undoStack: [],
  isRestoringUndo: false,
  sceneVersion: 0,
  illustrationSignature: "",
  pointerDownPosition: null,
  backendService: {
    status: "unknown",
    baseUrl: null,
  },
  projectId: "default",
  structureId: "",
  sessionId: "",
  locale: "zh-CN",
  themeMode: "light",
  resolvedTheme: "light",
  savingToWorkbench: false,
  agentRunning: false,
};

const controls = {};
let viewer;
const UNDO_LIMIT = 5;

const UNDO_CONTROL_KEYS = [
  "stylePreset",
  "materialPreset",
  "atomScale",
  "bondRadius",
  "showHydrogens",
  "autoAddHydrogens",
  "cifDisplayMode",
  "showUnitCell",
  "completeCifBonds",
  "supercellA",
  "supercellB",
  "supercellC",
  "lightingPreset",
  "aoStrength",
  "aoRadius",
  "backgroundColor",
  "projection",
  "spinEnabled",
  "selectedStylePreset",
  "selectedMaterialPreset",
  "selectedAtomScale",
  "selectedBondRadius",
  "selectedAtomColor",
  "poreProbePreset",
  "poreCustomProbeRadius",
  "poreSurfaceMode",
  "poreComponentFilter",
  "porePercolationFilter",
  "poreColorMode",
  "poreSolidColor",
  "poreOpacity",
  "poreSmooth",
  "poreHighAccuracy",
  "poreShowRaw",
];

function getDefaultSelectionAppearance() {
  return {
    color: "#ffc857",
    stylePreset: controls.stylePreset?.value || "ball-stick",
    materialPreset: controls.materialPreset?.value || "ceramic",
    atomScale: Number(controls.atomScale?.value || 0.56),
    bondRadius: Number(controls.bondRadius?.value || 0.16),
  };
}

function getDefaultDevPoreState() {
  return {
    probePreset: "H2",
    customProbeRadius: 1.2,
    surfaceMode: "accessible-void",
    componentFilter: "all",
    percolationFilter: "any",
    colorMode: "diameter",
    solidColor: "#5ac8fa",
    opacity: 0.38,
    smoothing: 1,
    highAccuracy: true,
    showRawOutput: false,
    loading: false,
    mesh: null,
    analysisResults: [],
    rawOutput: "",
    legendRange: null,
    cell: null,
  };
}

function syncSelectedAppearanceControls() {
  if (!controls.selectedStylePreset) return;
  controls.selectedStylePreset.value = state.selectionAppearance.stylePreset;
  controls.selectedMaterialPreset.value = state.selectionAppearance.materialPreset;
  controls.selectedAtomScale.value = String(state.selectionAppearance.atomScale);
  controls.selectedBondRadius.value = String(state.selectionAppearance.bondRadius);
  controls.selectedAtomColor.value = state.selectionAppearance.color;
  setRangeValue("selectedAtomScaleValue", state.selectionAppearance.atomScale);
  setRangeValue("selectedBondRadiusValue", state.selectionAppearance.bondRadius);
}

function syncDevPoreControls() {
  if (!controls.poreProbePreset) return;
  controls.poreProbePreset.value = state.devPore.probePreset;
  controls.poreCustomProbeRadius.value = String(state.devPore.customProbeRadius);
  controls.poreSurfaceMode.value = state.devPore.surfaceMode;
  controls.poreComponentFilter.value = state.devPore.componentFilter;
  controls.porePercolationFilter.value = state.devPore.percolationFilter;
  controls.poreColorMode.value = state.devPore.colorMode;
  controls.poreSolidColor.value = state.devPore.solidColor;
  controls.poreOpacity.value = String(state.devPore.opacity);
  controls.poreSmooth.value = String(state.devPore.smoothing);
  controls.poreHighAccuracy.checked = Boolean(state.devPore.highAccuracy);
  controls.poreShowRaw.checked = Boolean(state.devPore.showRawOutput);
  setRangeValue("poreCustomProbeRadiusValue", state.devPore.customProbeRadius);
  setRangeValue("poreOpacityValue", state.devPore.opacity);
  setRangeValue("poreSmoothValue", state.devPore.smoothing);
}

function updateSelectionAppearanceFromControls() {
  if (!controls.selectedStylePreset) return;
  state.selectionAppearance = {
    color: controls.selectedAtomColor.value,
    stylePreset: controls.selectedStylePreset.value,
    materialPreset: controls.selectedMaterialPreset.value,
    atomScale: Number(controls.selectedAtomScale.value),
    bondRadius: Number(controls.selectedBondRadius.value),
  };

  if (state.pickedAtomIndices.size) {
    const appearance = { ...state.selectionAppearance };
    state.pickedAtomIndices.forEach((index) => {
      state.atomAppearanceOverrides.set(index, appearance);
    });
  }
}

function resetSelectionAppearance(renderAfter = true) {
  if (state.pickedAtomIndices.size) {
    state.pickedAtomIndices.forEach((index) => state.atomAppearanceOverrides.delete(index));
  }
  state.selectionAppearance = getDefaultSelectionAppearance();
  syncSelectedAppearanceControls();
  if (renderAfter && state.baseModel) {
    renderStructure(false);
  }
}

function serializeAppearanceOverrides() {
  return JSON.stringify(
    [...state.atomAppearanceOverrides.entries()]
      .sort((left, right) => left[0] - right[0]),
  );
}

function cloneDevPoreState(source = state.devPore) {
  return {
    probePreset: source.probePreset || "H2",
    customProbeRadius: Number(source.customProbeRadius ?? 1.2),
    surfaceMode: source.surfaceMode || "accessible-void",
    componentFilter: source.componentFilter || "all",
    percolationFilter: source.percolationFilter || "any",
    colorMode: source.colorMode || "diameter",
    solidColor: source.solidColor || "#5ac8fa",
    opacity: Number(source.opacity ?? 0.38),
    smoothing: Number(source.smoothing ?? 1),
    highAccuracy: Boolean(source.highAccuracy ?? true),
    showRawOutput: Boolean(source.showRawOutput ?? false),
    loading: false,
    mesh: source.mesh
      ? {
          vertices: source.mesh.vertices.map((vertex) => [...vertex]),
          faces: source.mesh.faces.map((face) => [...face]),
          faceColors: (source.mesh.faceColors || []).slice(),
        }
      : null,
    analysisResults: (source.analysisResults || []).map((entry) => JSON.parse(JSON.stringify(entry))),
    rawOutput: source.rawOutput || "",
    legendRange: source.legendRange ? { ...source.legendRange } : null,
    cell: source.cell ? JSON.parse(JSON.stringify(source.cell)) : null,
  };
}

function cloneDevBoundingBox(box = state.devBoundingBox) {
  if (!box) return null;
  return {
    min: { ...box.min },
    max: { ...box.max },
    dimensions: { ...box.dimensions },
    label: box.label,
  };
}

function getBackendBaseCandidates() {
  const candidates = [];
  const params = new URLSearchParams(window.location.search);
  const explicitBase = params.get("backendBase");
  if (explicitBase) {
    candidates.push(explicitBase);
  }
  const structureUrl = params.get("structureUrl");
  if (structureUrl) {
    try {
      candidates.push(new URL(structureUrl, window.location.href).origin);
    } catch (error) {
      // ignore malformed optional URL
    }
  }
  candidates.push("http://127.0.0.1:8000");
  if (window.location.protocol.startsWith("http") && !/:(5173|4180)$/.test(window.location.origin)) {
    candidates.push(window.location.origin);
  }
  return [...new Set(candidates)];
}

function applyQueryContext() {
  const params = new URLSearchParams(window.location.search);
  state.projectId = params.get("projectId") || state.projectId || "default";
  state.structureId = params.get("structureId") || state.structureId || "";
  const nextLocale = params.get("locale") || localStorage.getItem("matgen-locale") || state.locale || "zh-CN";
  state.locale = VIEWER_I18N[nextLocale] ? nextLocale : "zh-CN";
  const nextThemeMode = params.get("themeMode") || localStorage.getItem("matgen.themeMode") || state.themeMode || "light";
  state.themeMode = ["light", "dark", "auto"].includes(nextThemeMode) ? nextThemeMode : "light";
  const explicitTheme = params.get("resolvedTheme");
  state.resolvedTheme = explicitTheme === "dark" || explicitTheme === "light"
    ? explicitTheme
    : resolveViewerTheme(state.themeMode);
  state.sessionId = params.get("sessionId") || state.sessionId || "";
  applyTheme();
  applyLocale();
}

function resolveViewerTheme(themeMode) {
  if (themeMode === "dark" || themeMode === "light") return themeMode;
  return window.matchMedia?.("(prefers-color-scheme: dark)")?.matches ? "dark" : "light";
}

function applyTheme() {
  state.resolvedTheme = resolveViewerTheme(state.themeMode);
  document.documentElement.dataset.theme = state.resolvedTheme;
  document.documentElement.dataset.themeMode = state.themeMode;
  document.documentElement.style.colorScheme = state.resolvedTheme;
}

function applyLocale() {
  document.documentElement.lang = state.locale;
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.setAttribute("placeholder", t(node.dataset.i18nPlaceholder));
  });
  if (controls.viewerAgentLog && !controls.viewerAgentLog.dataset.localized) {
    controls.viewerAgentLog.dataset.localized = "true";
    controls.viewerAgentLog.innerHTML = "";
    appendViewerAgentMessage("system", t("agentIntro"));
  }
}

function apiPath(path) {
  const base = state.backendService.baseUrl || getBackendBaseCandidates()[0] || "http://127.0.0.1:8000";
  return `${base.replace(/\/+$/, "")}${path.startsWith("/") ? path : `/${path}`}`;
}

function notifyWorkbenchStructureSaved(structure) {
  if (!structure?.structureId) return;
  const payload = {
    structureId: structure.structureId,
    projectId: structure.projectId || state.projectId || "default",
    name: structure.name || state.fileName,
    at: Date.now(),
  };
  localStorage.setItem("matgen.viewer.savedStructure", JSON.stringify(payload));
}

function captureUndoSnapshot(label = "编辑") {
  return {
    label,
    selectedCifBlock: state.selectedCifBlock,
    selectedDisorderMode: state.selectedDisorderMode,
    coordinateOverrides: state.coordinateOverrides ? state.coordinateOverrides.map((entry) => [...entry]) : null,
    optimizationSummary: state.optimizationSummary,
    generatedHydrogenCount: state.generatedHydrogenCount,
    manualBondOverrides: [...state.manualBondOverrides.entries()],
    atomAppearanceOverrides: [...state.atomAppearanceOverrides.entries()].map(([index, appearance]) => [index, { ...appearance }]),
    pickedAtomIndices: [...state.pickedAtomIndices],
    hiddenAtomIndices: [...state.hiddenAtomIndices],
    selectionAppearance: { ...state.selectionAppearance },
    devBoundingBox: cloneDevBoundingBox(),
    devPore: cloneDevPoreState(),
    controls: Object.fromEntries(
      UNDO_CONTROL_KEYS
        .filter((key) => controls[key])
        .map((key) => {
          const node = controls[key];
          return [key, node.type === "checkbox" ? Boolean(node.checked) : node.value];
        }),
    ),
  };
}

function pushUndoSnapshot(label = "编辑") {
  if (state.isRestoringUndo) return;
  const snapshot = captureUndoSnapshot(label);
  const signature = JSON.stringify(snapshot);
  const lastSignature = state.undoStack.length
    ? JSON.stringify(state.undoStack[state.undoStack.length - 1])
    : "";
  if (signature === lastSignature) return;
  state.undoStack.push(snapshot);
  if (state.undoStack.length > UNDO_LIMIT) {
    state.undoStack = state.undoStack.slice(-UNDO_LIMIT);
  }
}

function applyUndoSnapshot(snapshot) {
  if (!snapshot) return;
  state.isRestoringUndo = true;
  try {
    Object.entries(snapshot.controls || {}).forEach(([key, value]) => {
      const node = controls[key];
      if (!node) return;
      if (node.type === "checkbox") {
        node.checked = Boolean(value);
      } else {
        node.value = String(value);
      }
    });

    state.selectedCifBlock = Number(snapshot.selectedCifBlock || 0);
    state.selectedDisorderMode = snapshot.selectedDisorderMode || "all";
    state.fileName = state.format === "cif" && state.cifBlocks.length > 1
      ? `${state.baseFileName} · ${(state.cifBlocks[state.selectedCifBlock] || state.cifBlocks[0]).name}`
      : state.baseFileName;
    state.coordinateOverrides = snapshot.coordinateOverrides ? snapshot.coordinateOverrides.map((entry) => [...entry]) : null;
    state.optimizationSummary = snapshot.optimizationSummary || "原始导入坐标";
    state.generatedHydrogenCount = Number(snapshot.generatedHydrogenCount || 0);
    state.manualBondOverrides = new Map((snapshot.manualBondOverrides || []).map(([key, order]) => [key, Number(order)]));
    state.atomAppearanceOverrides = new Map((snapshot.atomAppearanceOverrides || []).map(([index, appearance]) => [Number(index), { ...appearance }]));
    state.pickedAtomIndices = new Set((snapshot.pickedAtomIndices || []).map(Number));
    state.hiddenAtomIndices = new Set((snapshot.hiddenAtomIndices || []).map(Number));
    state.selectionAppearance = { ...snapshot.selectionAppearance };
    state.devBoundingBox = snapshot.devBoundingBox ? cloneDevBoundingBox(snapshot.devBoundingBox) : null;
    state.devPore = snapshot.devPore ? cloneDevPoreState(snapshot.devPore) : cloneDevPoreState(getDefaultDevPoreState());
    syncSelectedAppearanceControls();
    syncDevPoreControls();
    rebuildActiveStructureText();
    state.sceneVersion += 1;
    renderStructure(false);
  } finally {
    state.isRestoringUndo = false;
  }
}

function undoLastAction() {
  if (!state.undoStack.length) {
    setStatus("没有更早的操作可以撤回");
    return;
  }
  const snapshot = state.undoStack.pop();
  applyUndoSnapshot(snapshot);
  setStatus(`已撤回到上一步${snapshot?.label ? `：${snapshot.label}` : ""}`);
}

function armUndoCapture(control, label) {
  if (!control) return;
  control.addEventListener("pointerdown", () => pushUndoSnapshot(label), true);
  control.addEventListener("focus", () => pushUndoSnapshot(label), true);
}

const METAL_ELEMENTS = new Set([
  "Li", "Na", "K", "Rb", "Cs", "Fr", "Be", "Mg", "Ca", "Sr", "Ba", "Ra",
  "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn", "Y", "Zr", "Nb",
  "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "Hf", "Ta", "W", "Re", "Os", "Ir",
  "Pt", "Au", "Hg", "Al", "Ga", "In", "Sn", "Tl", "Pb", "Bi", "La", "Ce", "Pr",
  "Nd", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu",
]);

const DONOR_ELEMENTS = new Set(["N", "O", "S", "P", "F", "Cl", "Br", "I"]);

const MAX_COVALENT_VALENCE = {
  H: 1,
  B: 3,
  C: 4,
  N: 4,
  O: 2,
  F: 1,
  Si: 4,
  P: 5,
  S: 6,
  Cl: 1,
  Br: 1,
  I: 1,
};

const STYLE_HINTS = {
  "ball-stick": "平衡科研可读性和视觉层次的经典球棍样式。",
  sticks: "更偏科研软件常用的棍状表示，适合看连接关系。",
  licorice: "更浓更厚的棒棒糖质感，适合做深色或高级展示图。",
  "pymol-premium": "偏 PyMOL / 论文插图的精致球棍风格，适合科研出图。",
  "editorial-ink": "像杂志信息图一样克制、清晰，适合做示意图和封面风。",
  spacefill: "强调体积与占据空间，适合观察堆积与孔道遮挡。",
  candy: "高饱和糖果感配色，适合演示和更卡通的视觉表达。",
  "cartoon-pop": "更圆润、更柔和、更像插画玩具的卡通分子风格。",
  toybox: "更夸张、更像手办模型的玩具风格，适合展示和演示。",
  ghost: "半透明磨砂玻璃效果，适合叠加结构或观察内部关系。",
  "crystal-lattice": "更适合 MOF 和晶体框架，突出节点与骨架节奏。",
  wire: "轻量线框和小节点，适合快速浏览大结构。",
  line: "最简洁的示意视图，适合配合轮廓光使用。",
};

const LIGHT_HINTS = {
  studio: "冷白棚拍风格，适合大多数分子与晶体模型。",
  northern: "更偏冷色天空光，层次更通透，适合无机结构和晶体。",
  museum: "深色展厅打光，轮廓和主体对比最强，适合出图。",
  sunset: "暖色边缘光，更有氛围感，适合展示型画面。",
  blueprint: "高对比蓝图风，边缘更利落，适合技术示意和封面感。",
};

function $(id) {
  return document.getElementById(id);
}

function setStatus(message) {
  $("statusText").textContent = message;
}

function updateServiceMeta() {
  const node = $("serviceMeta");
  if (!node) return;
  if (state.backendService.status === "online") {
    const origin = state.backendService.baseUrl || "http://127.0.0.1:8000";
    node.textContent = `${t("serviceReady")} · ${origin} · ${t("gesture")}`;
    return;
  }
  if (state.backendService.status === "offline") {
    node.textContent = `${t("serviceOffline")} · ${t("directPreview")}`;
    return;
  }
  node.textContent = `${t("serviceChecking")} · ${t("gesture")}`;
}

async function refreshBackendServiceState() {
  const candidates = getBackendBaseCandidates();
  for (const baseUrl of candidates) {
    try {
      const response = await fetch(`${baseUrl}/healthz`, { method: "GET" });
      if (!response.ok) continue;
      const result = await response.json();
      if (result?.ok) {
        state.backendService.status = "online";
        state.backendService.baseUrl = baseUrl;
        updateServiceMeta();
        updateOptimizationUI();
        updateDevPoreUI();
        return true;
      }
    } catch (error) {
      // noop
    }
  }

  state.backendService.status = "offline";
  state.backendService.baseUrl = null;
  updateServiceMeta();
  updateOptimizationUI();
  updateDevPoreUI();
  return false;
}

function setRangeValue(id, value) {
  const numericValue = Number(value);
  if (id === "optimizeStepsValue") {
    $(id).textContent = String(Math.round(numericValue));
    return;
  }
  $(id).textContent = numericValue.toFixed(id === "aoRadiusValue" ? 1 : 2).replace(/\.00$/, "");
}

function inferFormat(fileName) {
  const ext = fileName.split(".").pop().toLowerCase();
  if (ext === "mol" || ext === "sdf") return "sdf";
  if (ext === "cif") return "cif";
  if (ext === "xyz") return "xyz";
  if (ext === "pdb") return "pdb";
  if (ext === "mol2") return "mol2";
  throw new Error(`暂不支持的文件格式: .${ext}`);
}

function detectCrystal(format, text) {
  if (format === "cif") return true;
  return /_cell_length_a|Lattice\s*=|CRYST1/.test(text);
}

function parseCellNumber(token) {
  if (token === undefined || token === null) return null;
  const cleaned = String(token).replace(/["']/g, "").replace(/\(.*/, "").trim();
  const value = Number(cleaned);
  return Number.isFinite(value) ? value : null;
}

function normalizeCifScalar(value) {
  const normalized = stripCifTokenQuotes(value);
  return normalized && normalized !== "?" && normalized !== "." ? normalized : "";
}

function extractCifScalarValue(text, keys) {
  if (!text) return "";
  for (const key of keys) {
    const match = text.match(new RegExp(`^${key.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\s+(.+)$`, "m"));
    if (match) {
      const normalized = normalizeCifScalar(match[1]);
      if (normalized) return normalized;
    }
  }
  return "";
}

function parseFormulaCounts(formula) {
  const counts = new Map();
  if (!formula) return counts;

  const normalized = String(formula).replace(/[·,;]/g, " ");
  const pattern = /([A-Z][a-z]*)(\d+(?:\.\d+)?)?/g;
  let match;
  while ((match = pattern.exec(normalized)) !== null) {
    const element = match[1];
    const count = Number(match[2] || 1);
    if (!Number.isFinite(count)) continue;
    counts.set(element, (counts.get(element) || 0) + count);
  }
  return counts;
}

function multiplyFormulaCounts(counts, factor) {
  const multiplied = new Map();
  counts.forEach((count, element) => {
    multiplied.set(element, count * factor);
  });
  return multiplied;
}

function formatFormulaCounts(counts) {
  if (!counts || !counts.size) return "未识别";

  const entries = [...counts.entries()];
  const hasCarbon = counts.has("C");
  entries.sort(([left], [right]) => {
    if (hasCarbon) {
      if (left === "C") return -1;
      if (right === "C") return 1;
      if (left === "H" && right !== "C") return -1;
      if (right === "H" && left !== "C") return 1;
    }
    return left.localeCompare(right, "en");
  });

  return entries
    .map(([element, count]) => {
      const rounded = Math.abs(count - Math.round(count)) < 1e-6 ? String(Math.round(count)) : count.toFixed(2).replace(/\.?0+$/, "");
      return `${element}${rounded === "1" ? "" : rounded}`;
    })
    .join(" ");
}

function formatCellParameters(cell) {
  if (!cell) return "不适用";
  return [
    `a ${cell.a.toFixed(4)} A`,
    `b ${cell.b.toFixed(4)} A`,
    `c ${cell.c.toFixed(4)} A`,
    `alpha ${cell.alpha.toFixed(2)}°`,
    `beta ${cell.beta.toFixed(2)}°`,
    `gamma ${cell.gamma.toFixed(2)}°`,
  ].join(" · ");
}

function parseCifMetadata(text) {
  if (!text) {
    return {
      formulaSum: "",
      unitCellFormula: "",
      spaceGroup: "",
      crystalSystem: "",
      zValue: null,
    };
  }

  const formulaSum = extractCifScalarValue(text, ["_chemical_formula_sum", "_chemical_formula_moiety"]);
  const zValue = parseCellNumber(extractCifScalarValue(text, ["_cell_formula_units_Z"]));
  const unitCellFormula = formulaSum && Number.isFinite(zValue)
    ? formatFormulaCounts(multiplyFormulaCounts(parseFormulaCounts(formulaSum), zValue))
    : "";

  return {
    formulaSum,
    unitCellFormula,
    spaceGroup: extractCifScalarValue(text, ["_space_group_name_H-M_alt", "_symmetry_space_group_name_H-M", "_space_group_name_Hall"]),
    crystalSystem: extractCifScalarValue(text, ["_space_group_crystal_system", "_symmetry_cell_setting"]),
    zValue,
  };
}

function getCurrentSourceAtoms() {
  if (!state.baseModel) return [];
  return state.baseModel.selectedAtoms({})
    .filter((atom) => Number(atom.index ?? -1) < state.sourceAtomCount)
    .sort((left, right) => (left.index ?? 0) - (right.index ?? 0));
}

function getCurrentFormula() {
  if (state.format === "cif") {
    const metadata = parseCifMetadata(state.sourceText || state.rawText || "");
    if (metadata.formulaSum) return metadata.formulaSum;
  }

  const counts = new Map();
  const atoms = state.baseModel
    ? (controls.autoAddHydrogens.checked ? state.baseModel.selectedAtoms({}) : getCurrentSourceAtoms())
    : [];

  atoms.forEach((atom) => {
    const element = normalizeElement(atom.elem || atom.atom);
    if (!element) return;
    counts.set(element, (counts.get(element) || 0) + 1);
  });

  return formatFormulaCounts(counts);
}

function getCellVectorsFromParameters(a, b, c, alpha, beta, gamma) {
  const alphaRad = alpha * Math.PI / 180;
  const betaRad = beta * Math.PI / 180;
  const gammaRad = gamma * Math.PI / 180;
  const sinGamma = Math.sin(gammaRad) || 1e-6;

  const vectorA = { x: a, y: 0, z: 0 };
  const vectorB = {
    x: b * Math.cos(gammaRad),
    y: b * sinGamma,
    z: 0,
  };
  const cx = c * Math.cos(betaRad);
  const cy = c * (Math.cos(alphaRad) - Math.cos(betaRad) * Math.cos(gammaRad)) / sinGamma;
  const czSquared = Math.max(0, c * c - cx * cx - cy * cy);
  const vectorC = {
    x: cx,
    y: cy,
    z: Math.sqrt(czSquared),
  };

  return [vectorA, vectorB, vectorC];
}

function parseCrystalCell(format, text) {
  let a = null;
  let b = null;
  let c = null;
  let alpha = null;
  let beta = null;
  let gamma = null;

  if (!text) return null;

  if (format === "cif" || /_cell_length_a|_cell_angle_alpha/.test(text)) {
    text.split(/\r?\n/).forEach((line) => {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) return;
      const parts = trimmed.split(/\s+/);
      const key = parts[0];
      const value = parseCellNumber(parts[1]);
      if (value === null) return;
      if (key === "_cell_length_a") a = value;
      if (key === "_cell_length_b") b = value;
      if (key === "_cell_length_c") c = value;
      if (key === "_cell_angle_alpha") alpha = value;
      if (key === "_cell_angle_beta") beta = value;
      if (key === "_cell_angle_gamma") gamma = value;
    });
  }

  if (![a, b, c, alpha, beta, gamma].every((value) => Number.isFinite(value))) {
    const cryst1Match = text.match(
      /^CRYST1\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)/m,
    );
    if (cryst1Match) {
      a = parseCellNumber(cryst1Match[1]);
      b = parseCellNumber(cryst1Match[2]);
      c = parseCellNumber(cryst1Match[3]);
      alpha = parseCellNumber(cryst1Match[4]);
      beta = parseCellNumber(cryst1Match[5]);
      gamma = parseCellNumber(cryst1Match[6]);
    }
  }

  if (![a, b, c, alpha, beta, gamma].every((value) => Number.isFinite(value))) {
    return null;
  }

  return {
    a,
    b,
    c,
    alpha,
    beta,
    gamma,
    vectors: getCellVectorsFromParameters(a, b, c, alpha, beta, gamma),
  };
}

function splitCifBlocks(text) {
  const lines = text.split(/\r?\n/);
  const blocks = [];
  let current = null;

  lines.forEach((line) => {
    const trimmed = line.trim();
    if (/^data_/i.test(trimmed)) {
      if (current && current.lines.length) {
        blocks.push({
          name: current.name,
          text: current.lines.join("\n"),
        });
      }

      current = {
        name: trimmed.replace(/^data_/i, "") || `block-${blocks.length + 1}`,
        lines: [line],
      };
      return;
    }

    if (current) {
      current.lines.push(line);
    }
  });

  if (current && current.lines.length) {
    blocks.push({
      name: current.name,
      text: current.lines.join("\n"),
    });
  }

  return blocks.filter((block) => block.text.trim());
}

function tokenizeCifRow(line) {
  return line.match(/'(?:[^']|'')*'|"(?:[^"]|"")*"|\S+/g) || [];
}

function stripCifTokenQuotes(value) {
  return String(value ?? "").trim().replace(/^['"]|['"]$/g, "");
}

function extractCifLoopColumnValues(text, headerNames) {
  const targetHeaders = new Set(headerNames);
  const lines = text.split(/\r?\n/);
  let index = 0;

  while (index < lines.length) {
    if (lines[index].trim() !== "loop_") {
      index += 1;
      continue;
    }

    let cursor = index + 1;
    const headers = [];
    while (cursor < lines.length && lines[cursor].trim().startsWith("_")) {
      headers.push(lines[cursor].trim());
      cursor += 1;
    }

    const targetIndex = headers.findIndex((header) => targetHeaders.has(header));
    if (targetIndex === -1) {
      index = cursor;
      continue;
    }

    const values = [];
    while (cursor < lines.length) {
      const trimmed = lines[cursor].trim();
      if (trimmed && (trimmed === "loop_" || /^data_/i.test(trimmed) || /^save_/i.test(trimmed) || trimmed.startsWith("_"))) {
        break;
      }

      if (trimmed) {
        const tokens = tokenizeCifRow(trimmed);
        if (tokens[targetIndex] !== undefined) {
          values.push(stripCifTokenQuotes(tokens[targetIndex]));
        }
      }
      cursor += 1;
    }

    if (values.length) {
      return values;
    }

    index = cursor;
  }

  return [];
}

function ensureLegacyCifSymmetryLoop(text) {
  if (!text) return text;

  const legacyOperations = extractCifLoopColumnValues(text, ["_symmetry_equiv_pos_as_xyz"]);
  if (legacyOperations.length) {
    return text;
  }

  const modernOperations = extractCifLoopColumnValues(text, [
    "_space_group_symop_operation_xyz",
    "_space_group_symop.operation_xyz",
  ]);

  if (!modernOperations.length) {
    return text;
  }

  const symmetryLoop = [
    "loop_",
    "  _symmetry_equiv_pos_as_xyz",
    ...modernOperations.map((operation) => ` '${operation}'`),
  ].join("\n");

  return `${text.replace(/\s*$/, "")}\n\n${symmetryLoop}\n`;
}

function isMeaningfulDisorderValue(value) {
  if (value === undefined || value === null) return false;
  const normalized = String(value).trim();
  return normalized && ![".", "?", "0"].includes(normalized);
}

function disorderLabelBase(label) {
  const normalized = String(label || "").trim();
  const grouped = normalized.match(/^([A-Za-z]+[A-Za-z0-9]*?\d+)[A-Za-z]+$/);
  return grouped ? grouped[1] : normalized;
}

function collectAtomSiteLoops(text) {
  const lines = text.split(/\r?\n/);
  const loops = [];

  let index = 0;
  while (index < lines.length) {
    if (lines[index].trim() !== "loop_") {
      index += 1;
      continue;
    }

    let cursor = index + 1;
    const headers = [];
    while (cursor < lines.length && lines[cursor].trim().startsWith("_")) {
      headers.push(lines[cursor].trim());
      cursor += 1;
    }

    if (!headers.some((header) => header.startsWith("_atom_site_"))) {
      index = cursor;
      continue;
    }

    const rowStart = cursor;
    const rowLines = [];
    while (cursor < lines.length) {
      const trimmed = lines[cursor].trim();
      if (trimmed && (trimmed === "loop_" || /^data_/i.test(trimmed) || /^save_/i.test(trimmed) || trimmed.startsWith("_"))) {
        break;
      }
      rowLines.push(lines[cursor]);
      cursor += 1;
    }

    loops.push({
      headers,
      rowStart,
      rowEnd: cursor,
      rowLines,
    });
    index = cursor;
  }

  return { lines, loops };
}

function extractCifDisorderOptions(text) {
  const groupValues = new Set();
  let hasOccupancyDisorder = false;
  const { loops } = collectAtomSiteLoops(text);

  loops.forEach((loop) => {
    const disorderIndex = loop.headers.indexOf("_atom_site_disorder_group");
    const occupancyIndex = loop.headers.indexOf("_atom_site_occupancy");

    loop.rowLines.forEach((line) => {
      const trimmed = line.trim();
      if (!trimmed) return;
      const tokens = tokenizeCifRow(trimmed);
      if (disorderIndex !== -1) {
        const groupValue = tokens[disorderIndex];
        if (isMeaningfulDisorderValue(groupValue)) {
          groupValues.add(String(groupValue).trim());
        }
      }
      if (occupancyIndex !== -1 && Number(tokens[occupancyIndex]) > 0 && Number(tokens[occupancyIndex]) < 0.999) {
        hasOccupancyDisorder = true;
      }
    });
  });

  if (!groupValues.size) {
    loops.forEach((loop) => {
      const occupancyIndex = loop.headers.indexOf("_atom_site_occupancy");
      if (occupancyIndex === -1) return;
      loop.rowLines.forEach((line) => {
        const trimmed = line.trim();
        if (!trimmed) return;
        const tokens = tokenizeCifRow(trimmed);
        const occupancy = Number(tokens[occupancyIndex]);
        if (occupancy > 0 && occupancy < 0.999) {
          hasOccupancyDisorder = true;
        }
      });
    });
  }

  return [
    { value: "all", label: "显示全部" },
    ...((hasOccupancyDisorder && !groupValues.size) ? [{ value: "major", label: "仅显示主占位构型" }] : []),
    ...[...groupValues].sort((left, right) => left.localeCompare(right, "zh-CN", { numeric: true })).map((value) => ({
      value,
      label: `仅显示无序组 ${value}`,
    })),
  ];
}

function applyCifDisorderMode(text, mode) {
  if (!mode || mode === "all") return text;

  const { lines, loops } = collectAtomSiteLoops(text);
  if (!loops.length) return text;
  const nextLines = [...lines];

  [...loops].reverse().forEach((loop) => {
    const disorderIndex = loop.headers.indexOf("_atom_site_disorder_group");
    const occupancyIndex = loop.headers.indexOf("_atom_site_occupancy");
    const labelIndex = loop.headers.indexOf("_atom_site_label");
    let filteredRows = loop.rowLines.filter((line) => line.trim());

    if (mode === "major" && disorderIndex === -1 && occupancyIndex !== -1 && labelIndex !== -1) {
      const bestRows = new Map();
      const untouchedRows = [];

      filteredRows.forEach((line) => {
        const tokens = tokenizeCifRow(line.trim());
        const occupancy = Number(tokens[occupancyIndex]);
        const label = tokens[labelIndex];
        if (!(occupancy > 0 && occupancy < 0.999) || !label) {
          untouchedRows.push(line);
          return;
        }

        const baseLabel = disorderLabelBase(label);
        const current = bestRows.get(baseLabel);
        if (!current || occupancy > current.occupancy) {
          bestRows.set(baseLabel, { line, occupancy });
        }
      });

      filteredRows = [
        ...untouchedRows,
        ...[...bestRows.values()].map((entry) => entry.line),
      ];
    } else if (disorderIndex !== -1) {
      filteredRows = filteredRows.filter((line) => {
        const tokens = tokenizeCifRow(line.trim());
        const groupValue = tokens[disorderIndex];
        if (!isMeaningfulDisorderValue(groupValue)) {
          return true;
        }
        return String(groupValue).trim() === mode;
      });
    }

    nextLines.splice(loop.rowStart, loop.rowEnd - loop.rowStart, ...filteredRows);
  });

  return nextLines.join("\n");
}

function normalizeElement(symbol) {
  if (!symbol) return "";
  const cleaned = String(symbol).replace(/[^A-Za-z]/g, "");
  if (!cleaned) return "";
  return cleaned[0].toUpperCase() + cleaned.slice(1).toLowerCase();
}

function getDefaultColor(element) {
  if (isMetalElement(element)) {
    return METAL_DEFAULT_COLOR;
  }
  return DEFAULT_COLORS[element] || "#8d9bb1";
}

function getCovalentRadius(element) {
  return COVALENT_RADII[element] || 0.82;
}

function getVanDerWaalsRadius(element) {
  return VDW_RADII[element] || 1.8;
}

function getFormulaFromAtoms(atoms) {
  const counts = new Map();
  atoms.forEach((atom) => {
    const element = atom.element || normalizeElement(atom.elem || atom.atom);
    if (!element) return;
    counts.set(element, (counts.get(element) || 0) + 1);
  });
  return formatFormulaCounts(counts);
}

function extractMeasurementAtoms(selectedIndices) {
  if (!state.baseModel) return [];
  return state.baseModel.selectedAtoms({})
    .map((atom, index) => ({
      rawIndex: atom.index ?? index,
      element: normalizeElement(atom.elem || atom.atom),
      x: Number(atom.x || 0),
      y: Number(atom.y || 0),
      z: Number(atom.z || 0),
      bonds: Array.isArray(atom.bonds) ? [...atom.bonds] : [],
      bondOrder: Array.isArray(atom.bondOrder) ? [...atom.bondOrder] : [],
    }))
    .filter((atom) => atom.element && selectedIndices.has(Number(atom.rawIndex)) && !state.hiddenAtomIndices.has(atom.rawIndex));
}

function isAlleneMeasurementCandidate(atoms) {
  const formula = getFormulaFromAtoms(atoms);
  if (formula !== "C3H4") return false;
  const atomLookup = new Map(atoms.map((atom) => [atom.rawIndex, atom]));
  const carbons = atoms.filter((atom) => atom.element === "C");
  if (carbons.length !== 3) return false;

  return carbons.some((atom) => {
    const carbonNeighbors = atom.bonds
      .map((ref, index) => ({
        atom: atomLookup.get(ref),
        order: Number(atom.bondOrder[index] || 1),
      }))
      .filter((entry) => entry.atom?.element === "C");
    return carbonNeighbors.length === 2 && carbonNeighbors.every((entry) => entry.order >= 1.5);
  });
}

function getAlleneAxisFrame(atoms, tolerance = 1e-4) {
  if (!isAlleneMeasurementCandidate(atoms)) return null;
  const atomLookup = new Map(atoms.map((atom) => [atom.rawIndex, atom]));
  const carbons = atoms.filter((atom) => atom.element === "C");
  const center = carbons.find((atom) => {
    const carbonNeighbors = atom.bonds
      .map((ref, index) => ({
        atom: atomLookup.get(ref),
        order: Number(atom.bondOrder[index] || 1),
      }))
      .filter((entry) => entry.atom?.element === "C");
    return carbonNeighbors.length === 2 && carbonNeighbors.every((entry) => entry.order >= 1.5);
  });
  if (!center) return null;

  const terminals = center.bonds
    .map((ref) => atomLookup.get(ref))
    .filter((atom) => atom?.element === "C");
  if (terminals.length !== 2) return null;

  const axis1 = normalizeSafe(subVectors(terminals[1], terminals[0]));
  if (!vectorLength(axis1)) return null;

  let axis2 = null;
  for (const atom of atoms) {
    const projected = subVectors(subVectors(atom, center), scaleVector(axis1, dotVectors(subVectors(atom, center), axis1)));
    if (vectorLength(projected) > tolerance) {
      axis2 = normalizeSafe(projected);
      break;
    }
  }
  if (!axis2) {
    axis2 = choosePerpendicularAxis(axis1);
  }
  const axis3 = normalizeSafe(crossVectors(axis1, axis2));
  return [axis1, axis2, axis3];
}

function choosePerpendicularAxis(axis) {
  const references = [
    { x: 1, y: 0, z: 0 },
    { x: 0, y: 1, z: 0 },
    { x: 0, y: 0, z: 1 },
  ];
  for (const reference of references) {
    const candidate = crossVectors(axis, reference);
    if (vectorLength(candidate) > 1e-4) {
      return normalizeSafe(candidate);
    }
  }
  return { x: 1, y: 0, z: 0 };
}

function findLinearDirection(atoms, tolerance = 1e-4) {
  if (atoms.length <= 1) return { x: 1, y: 0, z: 0 };
  const origin = atoms[0];
  let direction = null;

  for (let index = 1; index < atoms.length; index += 1) {
    const candidate = subVectors(atoms[index], origin);
    if (vectorLength(candidate) > tolerance) {
      direction = normalizeSafe(candidate);
      break;
    }
  }

  if (!direction) {
    return { x: 1, y: 0, z: 0 };
  }

  for (let index = 1; index < atoms.length; index += 1) {
    const delta = subVectors(atoms[index], origin);
    if (vectorLength(crossVectors(direction, delta)) > tolerance) {
      return null;
    }
  }

  let longest = 0;
  let best = direction;
  for (let left = 0; left < atoms.length; left += 1) {
    for (let right = left + 1; right < atoms.length; right += 1) {
      const delta = subVectors(atoms[right], atoms[left]);
      const length = vectorLength(delta);
      if (length > longest) {
        longest = length;
        best = normalizeSafe(delta);
      }
    }
  }
  return best;
}

function findPlaneNormal(atoms, tolerance = 1e-4) {
  if (atoms.length <= 2) return null;
  const origin = atoms[0];
  let first = null;
  let second = null;

  for (let index = 1; index < atoms.length; index += 1) {
    const delta = subVectors(atoms[index], origin);
    if (vectorLength(delta) > tolerance) {
      first = delta;
      break;
    }
  }
  if (!first) return null;

  for (let index = 1; index < atoms.length; index += 1) {
    const delta = subVectors(atoms[index], origin);
    const normal = crossVectors(first, delta);
    if (vectorLength(normal) > tolerance) {
      second = delta;
      break;
    }
  }
  if (!second) return null;

  const normal = normalizeSafe(crossVectors(first, second));
  for (let index = 1; index < atoms.length; index += 1) {
    const delta = subVectors(atoms[index], origin);
    if (Math.abs(dotVectors(delta, normal)) > tolerance) {
      return null;
    }
  }
  return normal;
}

function buildSpecialMeasureBox(atoms, tolerance = 1e-4) {
  const formula = getFormulaFromAtoms(atoms);
  const eligible = atoms.length === 1
    || atoms.length === 2
    || atoms.length === 3
    || SPECIAL_PLANAR_MEASURE_FORMULAS.has(formula)
    || isAlleneMeasurementCandidate(atoms);

  if (!eligible) return null;

  const centroid = atoms.reduce((sum, atom) => addVectors(sum, atom), { x: 0, y: 0, z: 0 });
  const origin = scaleVector(centroid, 1 / atoms.length);

  let axes;
  if (atoms.length === 1) {
    axes = [
      { x: 1, y: 0, z: 0 },
      { x: 0, y: 1, z: 0 },
      { x: 0, y: 0, z: 1 },
    ];
  } else {
    const lineAxis = findLinearDirection(atoms, tolerance);
    const planeNormal = findPlaneNormal(atoms, tolerance);

    if (lineAxis) {
      const axis2 = choosePerpendicularAxis(lineAxis);
      const axis3 = normalizeSafe(crossVectors(lineAxis, axis2));
      axes = [lineAxis, axis2, axis3];
    } else if (planeNormal) {
      let axis1 = null;
      for (let index = 0; index < atoms.length; index += 1) {
        const projected = subVectors(subVectors(atoms[index], origin), scaleVector(planeNormal, dotVectors(subVectors(atoms[index], origin), planeNormal)));
        if (vectorLength(projected) > tolerance) {
          axis1 = normalizeSafe(projected);
          break;
        }
      }
      if (!axis1) return null;
      const axis2 = normalizeSafe(crossVectors(planeNormal, axis1));
      axes = [axis1, axis2, planeNormal];
    } else if (isAlleneMeasurementCandidate(atoms)) {
      axes = getAlleneAxisFrame(atoms, tolerance);
      if (!axes) return null;
    } else {
      return null;
    }
  }

  const extents = axes.map((axis) => {
    let min = Number.POSITIVE_INFINITY;
    let max = Number.NEGATIVE_INFINITY;
    atoms.forEach((atom) => {
      const radius = getCovalentRadius(atom.element || "C");
      const projection = dotVectors(subVectors(atom, origin), axis);
      min = Math.min(min, projection - radius);
      max = Math.max(max, projection + radius);
    });
    return { min, max, dimension: max - min };
  });

  const pointFromLocal = (u, v, w) => addVectors(
    addVectors(
      addVectors(origin, scaleVector(axes[0], u)),
      scaleVector(axes[1], v),
    ),
    scaleVector(axes[2], w),
  );

  const [xExtent, yExtent, zExtent] = extents;
  const corners = [
    pointFromLocal(xExtent.min, yExtent.min, zExtent.min),
    pointFromLocal(xExtent.max, yExtent.min, zExtent.min),
    pointFromLocal(xExtent.max, yExtent.max, zExtent.min),
    pointFromLocal(xExtent.min, yExtent.max, zExtent.min),
    pointFromLocal(xExtent.min, yExtent.min, zExtent.max),
    pointFromLocal(xExtent.max, yExtent.min, zExtent.max),
    pointFromLocal(xExtent.max, yExtent.max, zExtent.max),
    pointFromLocal(xExtent.min, yExtent.max, zExtent.max),
  ];
  const edgePairs = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]];

  return {
    corners,
    edges: edgePairs.map(([start, end]) => ({ start: corners[start], end: corners[end] })),
    labels: [
      {
        text: `X ${xExtent.dimension.toFixed(2)} Å`,
        point: pointFromLocal((xExtent.min + xExtent.max) / 2, yExtent.min, zExtent.min),
      },
      {
        text: `Y ${yExtent.dimension.toFixed(2)} Å`,
        point: pointFromLocal(xExtent.max, (yExtent.min + yExtent.max) / 2, zExtent.min),
      },
      {
        text: `Z ${zExtent.dimension.toFixed(2)} Å`,
        point: pointFromLocal(xExtent.min, yExtent.min, (zExtent.min + zExtent.max) / 2),
      },
    ],
    dimensions: {
      x: xExtent.dimension,
      y: yExtent.dimension,
      z: zExtent.dimension,
    },
    label: `${atoms.length} atoms · atomic radius box`,
  };
}

function getHydrogenBondLength(element) {
  switch (element) {
    case "N":
      return 1.01;
    case "O":
      return 0.98;
    case "S":
      return 1.34;
    case "C":
    default:
      return 1.09;
  }
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function parseHexColor(color) {
  const normalized = color.replace("#", "");
  const value = normalized.length === 3
    ? normalized.split("").map((char) => char + char).join("")
    : normalized;

  return {
    r: parseInt(value.slice(0, 2), 16),
    g: parseInt(value.slice(2, 4), 16),
    b: parseInt(value.slice(4, 6), 16),
  };
}

function toHexColor({ r, g, b }) {
  const encode = (channel) => clamp(Math.round(channel), 0, 255).toString(16).padStart(2, "0");
  return `#${encode(r)}${encode(g)}${encode(b)}`;
}

function mixColors(colorA, colorB, ratio = 0.5) {
  const a = parseHexColor(colorA);
  const b = parseHexColor(colorB);
  const weight = clamp(ratio, 0, 1);

  return toHexColor({
    r: a.r + (b.r - a.r) * weight,
    g: a.g + (b.g - a.g) * weight,
    b: a.b + (b.b - a.b) * weight,
  });
}

function brightenColor(color, ratio) {
  return mixColors(color, "#ffffff", ratio);
}

function deepenColor(color, ratio) {
  return mixColors(color, "#101826", ratio);
}

function withAlpha(color, alpha) {
  const rgb = parseHexColor(color);
  return `rgba(${rgb.r}, ${rgb.g}, ${rgb.b}, ${clamp(alpha, 0, 1)})`;
}

function isMetalElement(element) {
  return METAL_ELEMENTS.has(element);
}

function materialProfile(preset = controls.materialPreset?.value || "ceramic") {
  switch (preset) {
    case "glass":
      return { sphereOpacity: 0.58, stickOpacity: 0.46, sphereScale: 1.06 };
    case "satin":
      return { sphereOpacity: 0.9, stickOpacity: 0.78, sphereScale: 1.0 };
    case "technical":
      return { sphereOpacity: 1.0, stickOpacity: 0.92, sphereScale: 0.88 };
    case "ceramic":
    default:
      return { sphereOpacity: 0.98, stickOpacity: 0.9, sphereScale: 1.02 };
  }
}

function updateStyleHint() {
  $("styleHint").textContent = STYLE_HINTS[controls.stylePreset.value] || STYLE_HINTS["ball-stick"];
}

function rotateVectorByQuaternion(vector, quaternion) {
  const x = vector.x;
  const y = vector.y;
  const z = vector.z;
  const qx = quaternion.x;
  const qy = quaternion.y;
  const qz = quaternion.z;
  const qw = quaternion.w;

  const ix = qw * x + qy * z - qz * y;
  const iy = qw * y + qz * x - qx * z;
  const iz = qw * z + qx * y - qy * x;
  const iw = -qx * x - qy * y - qz * z;

  return {
    x: ix * qw + iw * -qx + iy * -qz - iz * -qy,
    y: iy * qw + iw * -qy + iz * -qx - ix * -qz,
    z: iz * qw + iw * -qz + ix * -qy - iy * -qx,
  };
}

function lightingProfile() {
  const strength = Number(controls.aoStrength.value);
  const radius = Number(controls.aoRadius.value);
  const baseColor = controls.backgroundColor.value;
  const frameBlur = 26 + radius * 7;
  const shadowDepth = 16 + strength * 18;
  const outlineWidth = 0.02 + strength * 0.18 + radius * 0.006;

  switch (controls.lightingPreset.value) {
    case "northern":
      return {
        viewStyle: {},
        clearColor: brightenColor(baseColor, 0.04),
        clearAlpha: 0.56,
        stageBackground: `
          radial-gradient(circle at 16% 14%, ${withAlpha("#ecf8ff", 0.95)}, transparent 30%),
          radial-gradient(circle at 84% 18%, ${withAlpha("#d8ecff", 0.92)}, transparent 26%),
          linear-gradient(180deg, ${brightenColor(baseColor, 0.24)} 0%, ${brightenColor(baseColor, 0.08)} 100%)
        `,
        stageOverlay: `
          radial-gradient(circle at 50% 82%, ${withAlpha("#7fb8ff", 0.05 + strength * 0.05)}, transparent ${38 + radius * 2}%),
          linear-gradient(180deg, transparent 0%, ${withAlpha("#b9d6f7", 0.05 + strength * 0.04)} 100%)
        `,
        stageBorder: withAlpha("#b8d2eb", 0.42),
        stageShadow: `inset 0 1px 0 rgba(255,255,255,0.72), 0 ${shadowDepth}px ${frameBlur}px ${withAlpha("#86abd6", 0.08 + strength * 0.08)}`,
        viewerFilter: `drop-shadow(0 ${8 + strength * 4}px ${18 + radius * 2.5}px ${withAlpha("#7ca6d8", 0.08 + strength * 0.08)}) saturate(${1.02 + strength * 0.07}) contrast(${1.01 + strength * 0.05})`,
      };
    case "museum":
      return {
        viewStyle: { style: "outline", width: outlineWidth, color: "#0d1524" },
        clearColor: deepenColor(baseColor, 0.86),
        clearAlpha: 0.72,
        stageBackground: `
          radial-gradient(circle at 50% 14%, ${withAlpha("#44556f", 0.24 + strength * 0.06)}, transparent 28%),
          radial-gradient(circle at 50% 100%, ${withAlpha("#060a11", 0.9)}, transparent 60%),
          linear-gradient(180deg, #182131 0%, #0b111a 46%, #05080e 100%)
        `,
        stageOverlay: `
          radial-gradient(circle at 50% 16%, ${withAlpha("#ffffff", 0.04 + strength * 0.03)}, transparent 22%),
          linear-gradient(180deg, transparent 0%, ${withAlpha("#02050b", 0.2 + strength * 0.12)} 100%)
        `,
        stageBorder: withAlpha("#2b3c55", 0.62),
        stageShadow: `inset 0 1px 0 rgba(255,255,255,0.08), 0 ${shadowDepth + 12}px ${frameBlur + 18}px ${withAlpha("#02050a", 0.28 + strength * 0.1)}`,
        viewerFilter: `drop-shadow(0 ${12 + strength * 6}px ${24 + radius * 3}px ${withAlpha("#000000", 0.26 + strength * 0.12)}) brightness(${0.98 + strength * 0.06}) contrast(${1.04 + strength * 0.14}) saturate(${1.02 + strength * 0.06})`,
      };
    case "sunset":
      return {
        viewStyle: { style: "outline", width: outlineWidth * 0.72, color: "#fff0dc" },
        clearColor: brightenColor(baseColor, 0.02),
        clearAlpha: 0.5,
        stageBackground: `
          radial-gradient(circle at 18% 18%, ${withAlpha("#ffe5c5", 0.92)}, transparent 28%),
          radial-gradient(circle at 86% 12%, ${withAlpha("#ffd7e2", 0.8)}, transparent 24%),
          linear-gradient(180deg, #fff5ee 0%, ${brightenColor(baseColor, 0.1)} 48%, #f7e1cf 100%)
        `,
        stageOverlay: `
          linear-gradient(180deg, ${withAlpha("#ffffff", 0.02)} 0%, transparent 40%, ${withAlpha("#efb987", 0.08 + strength * 0.06)} 100%),
          radial-gradient(circle at 50% 86%, ${withAlpha("#efb987", 0.06 + strength * 0.05)}, transparent ${36 + radius * 2}%)
        `,
        stageBorder: withAlpha("#f0caa8", 0.56),
        stageShadow: `inset 0 1px 0 rgba(255,255,255,0.62), 0 ${shadowDepth}px ${frameBlur}px ${withAlpha("#d7a27f", 0.12 + strength * 0.08)}`,
        viewerFilter: `drop-shadow(0 ${10 + strength * 5}px ${18 + radius * 2.8}px ${withAlpha("#d39567", 0.12 + strength * 0.09)}) saturate(${1.04 + strength * 0.1}) contrast(${1.02 + strength * 0.06})`,
      };
    case "blueprint":
      return {
        viewStyle: { style: "outline", width: outlineWidth * 1.1, color: "#dff4ff" },
        clearColor: brightenColor(baseColor, 0.12),
        clearAlpha: 0.32,
        stageBackground: `
          radial-gradient(circle at 14% 16%, ${withAlpha("#f4fbff", 0.86)}, transparent 26%),
          linear-gradient(180deg, #e8f5ff 0%, #d7ebfb 100%)
        `,
        stageOverlay: `
          repeating-linear-gradient(0deg, transparent 0 27px, ${withAlpha("#7eb5d7", 0.06 + strength * 0.03)} 27px 28px),
          repeating-linear-gradient(90deg, transparent 0 27px, ${withAlpha("#7eb5d7", 0.06 + strength * 0.03)} 27px 28px),
          linear-gradient(180deg, ${withAlpha("#ffffff", 0.06)} 0%, ${withAlpha("#8cc5e8", 0.04 + strength * 0.03)} 100%)
        `,
        stageBorder: withAlpha("#9ec7e3", 0.56),
        stageShadow: `inset 0 1px 0 rgba(255,255,255,0.78), 0 ${shadowDepth - 2}px ${frameBlur - 2}px ${withAlpha("#8cb6d3", 0.12 + strength * 0.08)}`,
        viewerFilter: `drop-shadow(0 ${7 + strength * 4}px ${16 + radius * 2.4}px ${withAlpha("#86afd0", 0.12 + strength * 0.08)}) contrast(${1.06 + strength * 0.08}) saturate(${1.01 + strength * 0.05})`,
      };
    case "studio":
    default:
      return {
        viewStyle: {},
        clearColor: baseColor,
        clearAlpha: 0.44,
        stageBackground: `
          radial-gradient(circle at 84% 12%, ${withAlpha("#d8e8fb", 0.86)}, transparent 24%),
          radial-gradient(circle at 18% 14%, ${withAlpha("#f9fdff", 0.96)}, transparent 30%),
          linear-gradient(180deg, #fbfdff 0%, ${brightenColor(baseColor, 0.08)} 100%)
        `,
        stageOverlay: `
          linear-gradient(180deg, ${withAlpha("#ffffff", 0.05)} 0%, transparent 36%, ${withAlpha("#b9c9dd", 0.05 + strength * 0.04)} 100%),
          radial-gradient(circle at 50% 82%, ${withAlpha("#8aa5c2", 0.04 + strength * 0.05)}, transparent ${34 + radius * 2}%)
        `,
        stageBorder: withAlpha("#c7d9ea", 0.46),
        stageShadow: `inset 0 1px 0 rgba(255,255,255,0.78), 0 ${shadowDepth}px ${frameBlur}px ${withAlpha("#8ca6c3", 0.1 + strength * 0.08)}`,
        viewerFilter: `drop-shadow(0 ${8 + strength * 4}px ${16 + radius * 2.6}px ${withAlpha("#90aac8", 0.1 + strength * 0.08)}) saturate(${1.01 + strength * 0.05}) contrast(${1 + strength * 0.04})`,
      };
  }
}

function updateLightHint() {
  $("lightHint").textContent = LIGHT_HINTS[controls.lightingPreset.value] || LIGHT_HINTS.studio;
}

function applyLightingRig() {
  const rig = lightingProfile();
  const frame = $("viewer").parentElement;

  frame.style.setProperty("--stage-background", rig.stageBackground);
  frame.style.setProperty("--stage-overlay", rig.stageOverlay);
  frame.style.setProperty("--stage-border", rig.stageBorder);
  frame.style.setProperty("--stage-shadow", rig.stageShadow);
  $("viewer").style.setProperty("--viewer-filter", rig.viewerFilter);
  viewer.setBackgroundColor(rig.clearColor, rig.clearAlpha);
  viewer.setViewStyle(rig.viewStyle || {});
  updateLightHint();
}

function buildStyle(color, overrides = {}) {
  const atomScale = Number(overrides.atomScale ?? controls.atomScale.value);
  const bondRadius = Number(overrides.bondRadius ?? controls.bondRadius.value);
  const profile = materialProfile(overrides.materialPreset ?? controls.materialPreset.value);
  const styleMode = overrides.stylePreset ?? controls.stylePreset.value;
  const pastelColor = brightenColor(color, 0.26);
  const candyColor = mixColors(brightenColor(color, 0.18), "#ffd7ea", 0.12);
  const ghostColor = brightenColor(color, 0.48);
  const deepColor = deepenColor(color, 0.14);
  const inkColor = deepenColor(color, 0.34);
  const porcelainColor = brightenColor(color, 0.08);
  const toyColor = mixColors(brightenColor(color, 0.12), "#ffe3a8", 0.1);

  if (styleMode === "pymol-premium") {
    return {
      sphere: {
        color: porcelainColor,
        scale: atomScale * 0.82 * profile.sphereScale,
        opacity: 1,
      },
      stick: {
        color: deepenColor(color, 0.06),
        radius: bondRadius * 1.18,
        opacity: 0.98,
      },
    };
  }

  if (styleMode === "editorial-ink") {
    return {
      sphere: {
        color: brightenColor(color, 0.18),
        scale: Math.max(0.16, atomScale * 0.52 * profile.sphereScale),
        opacity: 1,
      },
      stick: {
        color: inkColor,
        radius: Math.max(0.04, bondRadius * 0.88),
        opacity: 0.92,
      },
      line: {
        color: brightenColor(inkColor, 0.12),
        opacity: 0.22,
      },
    };
  }

  if (styleMode === "spacefill") {
    return {
      sphere: {
        color,
        scale: atomScale * 1.18 * profile.sphereScale,
        opacity: profile.sphereOpacity,
      },
    };
  }

  if (styleMode === "sticks") {
    return {
      stick: {
        color,
        radius: bondRadius * 1.08,
        opacity: profile.stickOpacity,
      },
    };
  }

  if (styleMode === "licorice") {
    return {
      stick: {
        color: deepColor,
        radius: bondRadius * 1.35,
        opacity: Math.min(1, profile.stickOpacity + 0.08),
      },
      sphere: {
        color,
        scale: Math.max(0.18, atomScale * 0.22),
        opacity: 1,
      },
    };
  }

  if (styleMode === "candy") {
    return {
      sphere: {
        color: candyColor,
        scale: atomScale * 0.92 * profile.sphereScale,
        opacity: Math.min(1, profile.sphereOpacity),
      },
      stick: {
        color: brightenColor(color, 0.1),
        radius: bondRadius * 1.12,
        opacity: Math.min(1, profile.stickOpacity + 0.04),
      },
    };
  }

  if (styleMode === "cartoon-pop") {
    return {
      sphere: {
        color: pastelColor,
        scale: atomScale * 1.08 * profile.sphereScale,
        opacity: 1,
      },
      stick: {
        color: brightenColor(color, 0.2),
        radius: bondRadius * 1.25,
        opacity: 0.96,
      },
    };
  }

  if (styleMode === "toybox") {
    return {
      sphere: {
        color: toyColor,
        scale: atomScale * 1.18 * profile.sphereScale,
        opacity: 1,
      },
      stick: {
        color: brightenColor(color, 0.16),
        radius: bondRadius * 1.42,
        opacity: 1,
      },
    };
  }

  if (styleMode === "ghost") {
    return {
      sphere: {
        color: ghostColor,
        scale: atomScale * 1.02 * profile.sphereScale,
        opacity: Math.min(0.48, profile.sphereOpacity * 0.62),
      },
      stick: {
        color: brightenColor(color, 0.36),
        radius: bondRadius * 0.96,
        opacity: Math.min(0.34, profile.stickOpacity * 0.5),
      },
    };
  }

  if (styleMode === "crystal-lattice") {
    return {
      sphere: {
        color,
        scale: Math.max(0.16, atomScale * 0.58 * profile.sphereScale),
        opacity: 1,
      },
      stick: {
        color: brightenColor(color, 0.1),
        radius: Math.max(0.045, bondRadius * 0.72),
        opacity: 0.9,
      },
      line: {
        color: brightenColor(color, 0.14),
        opacity: 0.5,
      },
    };
  }

  if (styleMode === "wire") {
    return {
      stick: {
        color,
        radius: Math.max(0.06, bondRadius * 0.55),
        opacity: 0.82,
      },
      sphere: {
        color,
        scale: Math.max(0.16, atomScale * 0.3),
        opacity: 0.98,
      },
    };
  }

  if (styleMode === "line") {
    return {
      line: {
        color,
      },
    };
  }

  return {
    sphere: {
      color,
      scale: atomScale * profile.sphereScale,
      opacity: profile.sphereOpacity,
    },
    stick: {
      color,
      radius: bondRadius,
      opacity: profile.stickOpacity,
    },
  };
}

function renderElementPalette() {
  const palette = $("elementPalette");
  palette.innerHTML = "";

  if (!state.currentElements.length) {
    palette.innerHTML = '<p class="fine-print">当前没有可编辑的元素颜色。</p>';
    return;
  }

  state.currentElements.forEach((element) => {
    const row = document.createElement("label");
    row.className = "element-color-row";

    const tag = document.createElement("span");
    tag.className = "element-color-tag";
    tag.innerHTML = `<span class="element-swatch" style="background:${state.elementColors[element]}"></span>${element}`;

    const input = document.createElement("input");
    input.type = "color";
    input.value = state.elementColors[element];
    input.setAttribute("aria-label", `${element} color`);
    input.addEventListener("input", (event) => {
      state.elementColors[element] = event.target.value;
      renderStructure(false);
    });

    row.append(tag, input);
    palette.appendChild(row);
  });
}

function updateInfo() {
  const displayAtomCount = state.renderAtomCount || state.atomCount;
  const showingStructuralUnit = showingCifStructuralUnit();
  const cifMetadata = state.format === "cif" ? parseCifMetadata(state.sourceText || state.rawText || "") : null;
  $("currentTitle").textContent = state.fileName;
  $("fileNameInfo").textContent = state.fileName;
  $("fileTypeInfo").textContent = state.format === "sdf" ? "SDF / MOL" : state.format.toUpperCase();
  $("elementsInfo").textContent = state.currentElements.join(", ") || "未识别";
  $("formulaInfo").textContent = getCurrentFormula();
  $("unitCellFormulaInfo").textContent = state.format === "cif"
    ? (cifMetadata?.unitCellFormula || "未提供")
    : "不适用";
  $("spaceGroupInfo").textContent = state.format === "cif"
    ? (cifMetadata?.spaceGroup || "未提供")
    : "不适用";
  $("crystalSystemInfo").textContent = state.format === "cif"
    ? (cifMetadata?.crystalSystem || "未提供")
    : "不适用";
  $("cellParametersInfo").textContent = state.isCrystal
    ? formatCellParameters(state.crystalCell)
    : "不适用";
  $("formatBadge").textContent = state.format === "sdf" ? "SDF/MOL" : state.format.toUpperCase();
  $("structureBadge").textContent = state.isCrystal
    ? (showingStructuralUnit ? "Structural Unit" : "Crystal")
    : "Molecule";
  $("atomCountBadge").textContent = `${displayAtomCount} atoms`;
  $("supercellInfo").textContent = showingStructuralUnit
    ? "结构基元视图固定为 1 × 1 × 1"
    : `${controls.supercellA.value} × ${controls.supercellB.value} × ${controls.supercellC.value}`;
  $("conformerInfo").textContent = state.optimizationSummary;
  $("hydrogenInfo").textContent = !controls.autoAddHydrogens.checked
    ? "已关闭自动补氢"
    : state.generatedHydrogenCount > 0
      ? `自动补氢 +${state.generatedHydrogenCount}`
      : "未检测到需补氢位点";
  $("bondRepairInfo").textContent = state.format !== "cif"
    ? "仅 CIF 启用"
    : !controls.completeCifBonds.checked
      ? "已关闭"
      : state.completedBondCount > 0
        ? `已补全 ${state.completedBondCount} 条`
        : "未发现漏键";
  $("disorderInfo").textContent = state.format === "cif" ? currentDisorderLabel() : "不适用";
  $("selectionInfo").textContent = `${state.pickedAtomIndices.size} selected / ${state.hiddenAtomIndices.size} hidden`;
  $("bondEditInfo").textContent = describeSelectedBondPair();
  if (controls.cifDisplayMode) {
    controls.cifDisplayMode.disabled = state.format !== "cif";
  }
  ["supercellA", "supercellB", "supercellC"].forEach((key) => {
    if (controls[key]) {
      controls[key].disabled = !state.isCrystal || showingStructuralUnit;
    }
  });
  updateStyleHint();
  updateMeasureHint();
  updateDevPoreUI();
  updateUndoUI();
}

function updateAtomInteractionUI() {
  $("selectionHint").textContent = controls.atomSelectionMode.checked
    ? `点选已开启。当前 ${state.pickedAtomIndices.size} 个选中，${state.hiddenAtomIndices.size} 个隐藏。`
    : "点选已关闭。开启后可直接点击原子进行选中，再隐藏选中的原子。";
  $("selectedAppearanceHint").textContent = state.pickedAtomIndices.size
    ? `当前会覆盖 ${state.pickedAtomIndices.size} 个选中原子的样式、材质、尺度、键粗细和颜色。`
    : "先选中原子，再只对选中的原子单独调整样式、材质、尺度、键粗细和颜色。";
  $("selectMoleculeButton").disabled = state.pickedAtomIndices.size === 0;
  $("hideSelectedButton").disabled = state.pickedAtomIndices.size === 0;
  $("clearSelectionButton").disabled = state.pickedAtomIndices.size === 0;
  $("showHiddenAtomsButton").disabled = state.hiddenAtomIndices.size === 0;
  const selectedPair = getSelectedAtomPair();
  const pairReady = Boolean(selectedPair);
  $("setSingleBondButton").disabled = !pairReady;
  $("setDoubleBondButton").disabled = !pairReady;
  $("setTripleBondButton").disabled = !pairReady;
  $("deleteBondButton").disabled = !pairReady;
  $("bondEditHint").textContent = pairReady
    ? `当前已选中 ${describeSelectedBondPair()}，可以直接添加或修改这条键。`
    : "先精确选中两个原子，再添加、删除或修改单键 / 双键 / 三键。";
  if (controls.measureSelectedButton) {
    controls.measureSelectedButton.disabled = state.pickedAtomIndices.size === 0;
  }
}

function canGeneratePoreSurface() {
  return state.format === "cif" && state.isCrystal && !showingCifStructuralUnit() && state.atomCount > 0;
}

function resetDevPoreArtifacts() {
  state.devPore.mesh = null;
  state.devPore.analysisResults = [];
  state.devPore.rawOutput = "";
  state.devPore.legendRange = null;
  state.devPore.cell = null;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatNullable(value, unit = "") {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "—";
  }
  return `${Number(value).toFixed(2)}${unit ? ` ${unit}` : ""}`;
}

function getActivePoreProbeRadius() {
  if (state.devPore.probePreset === "custom") {
    return Number(state.devPore.customProbeRadius) || 1.2;
  }
  const presets = {
    H2: 1.2,
    CO2: 1.65,
    N2: 1.82,
    CH4: 1.9,
  };
  return presets[state.devPore.probePreset] || 1.2;
}

function renderPoreResultsPanel() {
  const host = $("poreResults");
  if (!host) return;
  const results = state.devPore.analysisResults || [];
  if (!results.length) {
    host.innerHTML = "";
    return;
  }

  host.innerHTML = results.map((entry) => {
    if (!entry.ok) {
      return `
        <article class="pore-result-card pore-result-error">
          <header><strong>${entry.probe?.name || "Probe"}</strong><span>分析失败</span></header>
          <p>${escapeHtml(entry.error || "未返回可用结果")}</p>
        </article>
      `;
    }
    const diameter = entry.poreDiameter || {};
    const surface = entry.surfaceArea || {};
    const volume = entry.probeOccupiableVolume || {};
    const warnings = Array.isArray(entry.warnings) && entry.warnings.length
      ? `<p class="pore-result-warning">${entry.warnings.map((warning) => escapeHtml(warning)).join(" · ")}</p>`
      : "";
    const rawOutput = state.devPore.showRawOutput
      ? `<pre class="pore-raw-output">${escapeHtml((entry.rawOutput?.stdout || "") + "\n" + (entry.rawOutput?.stderr || ""))}</pre>`
      : "";
    return `
      <article class="pore-result-card">
        <header>
          <strong>${entry.probe?.name || "Probe"}</strong>
          <span>${Number(entry.probe?.radius || 0).toFixed(2)} Å</span>
        </header>
        <div class="pore-result-grid">
          <span>PLD</span><strong>${formatNullable(entry.poreDiameter?.PLD, "Å")}</strong>
          <span>LCD</span><strong>${formatNullable(entry.poreDiameter?.LCD, "Å")}</strong>
          <span>LFPD</span><strong>${formatNullable(entry.poreDiameter?.LFPD, "Å")}</strong>
          <span>ASA</span><strong>${formatNullable(surface.ASA_m2_g, "m²/g")}</strong>
          <span>AV</span><strong>${formatNullable(volume.AV_cm3_g, "cm³/g")}</strong>
          <span>Dim</span><strong>${entry.dimensionality || "—"}</strong>
        </div>
        <dl class="pore-metric-notes">
          <div><dt>PLD</dt><dd>孔道中连续通路允许通过的最大自由球直径，常用来判断探针是否能真正穿过结构。</dd></div>
          <div><dt>LCD</dt><dd>结构内部能够容纳的最大球直径，反映局部最大空腔尺度。</dd></div>
          <div><dt>LFPD</dt><dd>沿最大自由路径对应的内切球直径，这里作为 Zeo++ res 输出中的第三个几何尺度返回。</dd></div>
          <div><dt>ASA</dt><dd>Accessible Surface Area，可达表面积。当前卡片显示的是按质量归一后的 m²/g。</dd></div>
          <div><dt>AV</dt><dd>Accessible Volume，可达体积。当前卡片显示的是按质量归一后的 cm³/g。</dd></div>
          <div><dt>Dim</dt><dd>孔道维度，表示贯通网络是 1D、2D 还是 3D。</dd></div>
        </dl>
        ${warnings}
        ${rawOutput}
      </article>
    `;
  }).join("");
}

function renderPoreLegend() {
  const legend = $("poreLegend");
  if (!legend) return;
  const range = state.devPore.legendRange;
  if (!range || state.devPore.colorMode !== "diameter" || !state.devPore.mesh?.faces?.length) {
    legend.hidden = true;
    legend.innerHTML = "";
    return;
  }

  legend.hidden = false;
  legend.innerHTML = `
    <div class="pore-legend-bar"></div>
    <div class="pore-legend-values">
      <span>${Number(range.min || 0).toFixed(2)} Å</span>
      <span>${Number(range.max || 0).toFixed(2)} Å</span>
    </div>
  `;
}

function updateDevPoreUI() {
  if (!controls.generatePoreButton) return;
  if (!GENMAT_ENABLE_PORE) {
    controls.generatePoreButton.disabled = true;
    controls.analyzePoreButton.disabled = true;
    controls.clearPoreButton.disabled = !state.devPore.mesh && !state.devPore.analysisResults.length;
    controls.exportPoreObjButton.disabled = !state.devPore.mesh;
    $("poreHint").textContent = "MatGen 内置结构查看器当前不包含孔道 / Zeo++ 模块。";
    renderPoreResultsPanel();
    renderPoreLegend();
    return;
  }
  const canGenerate = canGeneratePoreSurface();
  const serviceReady = state.backendService.status === "online";
  controls.generatePoreButton.disabled = state.devPore.loading || !canGenerate || !serviceReady;
  controls.analyzePoreButton.disabled = state.devPore.loading || !canGenerate || !serviceReady;
  controls.clearPoreButton.disabled = !state.devPore.mesh && !state.devPore.analysisResults.length;
  controls.exportPoreObjButton.disabled = !state.devPore.mesh;
  $("poreHint").textContent = !canGenerate
    ? "当前仅对 CIF 完整晶体视图启用。"
    : state.devPore.loading
      ? "正在计算周期孔道或调用内置 Zeo++，请稍候。"
      : state.devPore.mesh
        ? "已生成基于原胞与周期边界条件的孔道网格。可以继续筛选、着色或导出 OBJ。"
        : state.backendService.status === "online"
          ? "孔道分析会基于原胞与 PBC 计算可及空隙。当前已连接本地服务，可直接使用 Zeo++ 高级分析。"
          : "孔道分析与 Zeo++ 高级分析都需要本地服务。请先启动MatGen 后端，再生成孔道。";
  renderPoreResultsPanel();
  renderPoreLegend();
}

function updateUndoUI() {
  if (!controls.undoButton) return;
  controls.undoButton.disabled = state.undoStack.length === 0;
  $("undoHint").textContent = state.undoStack.length
    ? `当前可撤回 ${state.undoStack.length} 步，最多保留最近 ${UNDO_LIMIT} 步。`
    : `最多保留最近 ${UNDO_LIMIT} 步编辑与实验操作。`;
}

function canOptimizeCurrentStructure() {
  return !state.isCrystal && state.atomCount >= 2 && state.atomCount <= 180 && state.baseModel;
}

function updateOptimizationUI() {
  const canOptimize = canOptimizeCurrentStructure();
  controls.optimizeButton.disabled = state.optimizationRunning || !canOptimize;
  controls.restoreGeometryButton.disabled = state.optimizationRunning || !state.coordinateOverrides;

  if (state.optimizationRunning) {
    controls.optimizeButton.textContent = "优化中...";
    $("optimizeHint").textContent = "正在对小分子执行快速几何松弛，请稍候。";
    return;
  }

  controls.optimizeButton.textContent = "快速优化构象";

  if (state.isCrystal) {
    $("optimizeHint").textContent = "当前载入的是晶体/周期结构。快速优化只针对小分子，不会对 CIF 晶胞启用。";
    return;
  }

  if (state.atomCount > 180) {
    $("optimizeHint").textContent = "当前模型较大。为了保持浏览器内交互流畅，快速优化建议用于 180 个原子以内的小分子。";
    return;
  }

  if (state.atomCount < 2) {
    $("optimizeHint").textContent = "当前结构原子数过少，无法执行构象优化。";
    return;
  }

  if (state.backendService.status === "online") {
    $("optimizeHint").textContent = "适用于小分子。当前已连接本地服务，会优先尝试 RDKit 的 MMFF/UFF；若该次调用失败，再自动回退到浏览器内优化。";
    return;
  }

  $("optimizeHint").textContent = "适用于小分子。当前未连接本地服务，将优先使用浏览器内优化；若要启用 RDKit，请先启动MatGen 后端。";
}

function updateCifBlockUI() {
  const blockControl = $("cifBlockControl");
  const select = $("cifBlockSelect");
  select.innerHTML = "";

  if (state.format !== "cif" || state.cifBlocks.length <= 1) {
    blockControl.classList.remove("is-visible");
    return;
  }

  state.cifBlocks.forEach((block, index) => {
    const option = document.createElement("option");
    option.value = String(index);
    option.textContent = `${index + 1}. ${block.name}`;
    if (index === state.selectedCifBlock) {
      option.selected = true;
    }
    select.appendChild(option);
  });

  blockControl.classList.add("is-visible");
}

function updateCifDisorderUI() {
  const disorderControl = $("cifDisorderControl");
  const select = $("cifDisorderSelect");
  select.innerHTML = "";

  if (state.format !== "cif" || state.cifDisorderOptions.length <= 1) {
    disorderControl.classList.remove("is-visible");
    return;
  }

  state.cifDisorderOptions.forEach((option) => {
    const element = document.createElement("option");
    element.value = option.value;
    element.textContent = option.label;
    if (option.value === state.selectedDisorderMode) {
      element.selected = true;
    }
    select.appendChild(element);
  });

  disorderControl.classList.add("is-visible");
}

function currentDisorderLabel() {
  const option = state.cifDisorderOptions.find((entry) => entry.value === state.selectedDisorderMode);
  return option ? option.label : "显示全部";
}

function canonicalBondKey(indexA, indexB) {
  return indexA < indexB ? `${indexA}-${indexB}` : `${indexB}-${indexA}`;
}

function getSelectedAtomIndices() {
  return [...state.pickedAtomIndices];
}

function getSelectedAtomPair() {
  const indices = getSelectedAtomIndices();
  if (indices.length !== 2) return null;
  return indices;
}

function getAtomByIndex(model, atomIndex) {
  const atoms = model?.selectedAtoms?.({}) || [];
  return atoms.find((atom, index) => Number(atom.index ?? index) === atomIndex) || null;
}

function formatAtomLabel(model, atomIndex) {
  const atom = getAtomByIndex(model || state.baseModel, atomIndex);
  if (!atom) return `#${atomIndex + 1}`;
  const element = normalizeElement(atom.elem || atom.atom) || "X";
  return `${element}${atomIndex + 1}`;
}

function describeSelectedBondPair() {
  const pair = getSelectedAtomPair();
  if (!pair) {
    return state.pickedAtomIndices.size > 2 ? "请只保留两个选中原子" : "请选中两个原子";
  }
  return `${formatAtomLabel(state.baseModel, pair[0])} - ${formatAtomLabel(state.baseModel, pair[1])}`;
}

function rebuildActiveStructureText() {
  let sourceText = state.originalText;
  if (state.format === "cif" && state.cifBlocks.length) {
    const currentBlock = state.cifBlocks[state.selectedCifBlock] || state.cifBlocks[0];
    sourceText = currentBlock.text;
  }

  state.sourceText = sourceText;
  state.cifDisorderOptions = state.format === "cif" ? extractCifDisorderOptions(sourceText) : [];
  if (!state.cifDisorderOptions.some((option) => option.value === state.selectedDisorderMode)) {
    state.selectedDisorderMode = "all";
  }
  const activeText = state.format === "cif" ? applyCifDisorderMode(sourceText, state.selectedDisorderMode) : sourceText;
  state.rawText = state.format === "cif" ? ensureLegacyCifSymmetryLoop(activeText) : activeText;
  state.isCrystal = detectCrystal(state.format, state.rawText);
  state.crystalCell = parseCrystalCell(state.format, state.rawText);
  updateCifDisorderUI();
}

function readModelAtoms(model) {
  const atoms = model.selectedAtoms({});
  const elements = [...new Set(atoms.map((atom) => normalizeElement(atom.elem || atom.atom)))].filter(Boolean).sort();
  state.atomCount = atoms.length;
  state.currentElements = elements;

  elements.forEach((element) => {
    if (!state.elementColors[element]) {
      state.elementColors[element] = getDefaultColor(element);
    }
  });
}

function applyCoordinateOverrides(model) {
  if (!state.coordinateOverrides) return;

  const atomCount = model.selectedAtoms({}).length;
  if (atomCount !== state.coordinateOverrides.length) {
    state.coordinateOverrides = null;
    state.optimizationSummary = "原始导入坐标";
    return;
  }

  model.setCoordinates(state.coordinateOverrides, "array");
}

function getParserOptions() {
  if (state.format === "cif") {
    const showStructuralUnit = controls.cifDisplayMode?.value === "motif";
    return {
      keepH: true,
      assignBonds: true,
      doAssembly: !showStructuralUnit,
      duplicateAssemblyAtoms: !showStructuralUnit,
      normalizeAssembly: !showStructuralUnit,
      dontConnectDuplicatedAtoms: false,
    };
  }

  return {
    keepH: true,
    assignBonds: true,
  };
}

function showingCifStructuralUnit() {
  return state.format === "cif" && controls.cifDisplayMode?.value === "motif";
}

function applyHydrogenVisibility() {
  if (controls.showHydrogens.checked) return;

  viewer.setStyle(
    { elem: "H" },
    {
      sphere: { hidden: true },
      stick: { hidden: true },
      line: { hidden: true },
      cross: { hidden: true },
    },
  );
}

function applyUnitCell(model) {
  if (!state.isCrystal || !controls.showUnitCell.checked) return;

  viewer.addUnitCell(model, {
    box: { color: "#8ea1bc", dashed: true, dashLength: 0.18 },
    astyle: { color: "#ff6b6b", radius: 0.06, midpos: -0.7 },
    bstyle: { color: "#57c878", radius: 0.06, midpos: -0.7 },
    cstyle: { color: "#5498ff", radius: 0.06, midpos: -0.7 },
    alabelstyle: {
      fontColor: "#d85a5a",
      showBackground: false,
      inFront: true,
    },
    blabelstyle: {
      fontColor: "#42a65f",
      showBackground: false,
      inFront: true,
    },
    clabelstyle: {
      fontColor: "#487ff1",
      showBackground: false,
      inFront: true,
    },
  });
}

function normalizeVector(vector) {
  const length = Math.hypot(vector.x, vector.y, vector.z);
  if (length < 1e-8) {
    return { x: 1, y: 0, z: 0 };
  }

  return {
    x: vector.x / length,
    y: vector.y / length,
    z: vector.z / length,
  };
}

function addVectors(a, b) {
  return { x: a.x + b.x, y: a.y + b.y, z: a.z + b.z };
}

function subVectors(a, b) {
  return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
}

function scaleVector(vector, scalar) {
  return { x: vector.x * scalar, y: vector.y * scalar, z: vector.z * scalar };
}

function crossVectors(a, b) {
  return {
    x: a.y * b.z - a.z * b.y,
    y: a.z * b.x - a.x * b.z,
    z: a.x * b.y - a.y * b.x,
  };
}

function pickPerpendicular(vector) {
  const reference = Math.abs(vector.x) < 0.8 ? { x: 1, y: 0, z: 0 } : { x: 0, y: 1, z: 0 };
  return normalizeVector(crossVectors(vector, reference));
}

function effectiveBondOrder(aElement, bElement, distance, explicitOrder = 1) {
  if (explicitOrder && explicitOrder > 1) return explicitOrder;

  const pair = [aElement, bElement].sort().join("-");

  if (pair === "C-C") {
    if (distance < 1.24) return 3;
    if (distance < 1.42) return 1.5;
    return 1;
  }

  if (pair === "C-N") {
    if (distance < 1.22) return 3;
    if (distance < 1.35) return 2;
    return 1;
  }

  if (pair === "C-O") {
    if (distance < 1.30) return 2;
    return 1;
  }

  if (pair === "N-O") {
    if (distance < 1.25) return 2;
    return 1;
  }

  if (pair === "C-S") {
    if (distance < 1.70) return 2;
    return 1;
  }

  if (pair === "O-S") {
    if (distance < 1.55) return 2;
    return 1;
  }

  return explicitOrder || 1;
}

function maxValenceForElement(element) {
  return MAX_COVALENT_VALENCE[element] || 4;
}

function canAutoCompleteCifAtom(element) {
  return Boolean(COVALENT_RADII[element]) || isMetalElement(element);
}

function isLikelyCoordinationPair(leftElement, rightElement) {
  return (
    (isMetalElement(leftElement) && DONOR_ELEMENTS.has(rightElement)) ||
    (isMetalElement(rightElement) && DONOR_ELEMENTS.has(leftElement))
  );
}

function bondCompletionRadius(element) {
  if (isMetalElement(element)) return 1.4;
  return getCovalentRadius(element);
}

function coordinationCap(element) {
  if (isMetalElement(element)) return 8;
  return maxValenceForElement(element);
}

function heavyNeighborCount(atomMap, atom) {
  const refs = Array.isArray(atom.bonds) ? atom.bonds : [];
  let count = 0;
  refs.forEach((ref) => {
    const neighbor = atomMap.get(ref);
    const neighborElement = normalizeElement(neighbor?.elem || neighbor?.atom);
    if (!neighbor || neighborElement === "H") return;
    count += 1;
  });
  return count;
}

function resolvedNeighborBondOrder(element, neighborElement, distance, explicitOrder = 1) {
  const numericOrder = Number(explicitOrder || 0);
  if (state.format !== "cif" && numericOrder > 0) {
    return numericOrder;
  }
  return effectiveBondOrder(element, neighborElement, distance, numericOrder || 1);
}

function approximateCurrentValence(atomMap, atom) {
  const refs = Array.isArray(atom.bonds) ? atom.bonds : [];
  const orders = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];
  let valence = 0;

  refs.forEach((ref, index) => {
    const neighbor = atomMap.get(ref);
    const neighborElement = normalizeElement(neighbor?.elem || neighbor?.atom);
    if (!neighbor || isMetalElement(neighborElement)) return;
    valence += Number(orders[index] || 1);
  });

  return valence;
}

function completeMissingCifBonds(model) {
  state.completedBondCount = 0;
  if (state.format !== "cif" || !controls.completeCifBonds.checked) return;

  const atoms = model.selectedAtoms({});
  const atomMap = new Map();
  const bondedPairs = new Set();

  atoms.forEach((atom, index) => {
    const atomIndex = atom.index ?? index;
    atom.index = atomIndex;
    atom.bonds = Array.isArray(atom.bonds) ? atom.bonds : [];
    atom.bondOrder = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];
    atomMap.set(atomIndex, atom);
  });

  atoms.forEach((atom, index) => {
    const atomIndex = atom.index ?? index;
    atom.bonds.forEach((ref) => {
      const key = atomIndex < ref ? `${atomIndex}-${ref}` : `${ref}-${atomIndex}`;
      bondedPairs.add(key);
    });
  });

  const candidates = [];
  for (let i = 0; i < atoms.length; i += 1) {
    const atomA = atoms[i];
    const elementA = normalizeElement(atomA.elem || atomA.atom);
    if (!canAutoCompleteCifAtom(elementA)) continue;

    for (let j = i + 1; j < atoms.length; j += 1) {
      const atomB = atoms[j];
      const elementB = normalizeElement(atomB.elem || atomB.atom);
      if (!canAutoCompleteCifAtom(elementB)) continue;
      if (isMetalElement(elementA) && isMetalElement(elementB)) continue;
      if (elementA === "H" && elementB === "H") continue;

      const indexA = atomA.index ?? i;
      const indexB = atomB.index ?? j;
      const pairKey = `${indexA}-${indexB}`;
      if (bondedPairs.has(pairKey)) continue;

      const dx = Number(atomA.x || 0) - Number(atomB.x || 0);
      const dy = Number(atomA.y || 0) - Number(atomB.y || 0);
      const dz = Number(atomA.z || 0) - Number(atomB.z || 0);
      const distance = Math.hypot(dx, dy, dz);
      if (distance < 0.55) continue;

      const coordinationLike = isLikelyCoordinationPair(elementA, elementB);
      const limit = coordinationLike
        ? bondCompletionRadius(elementA) + bondCompletionRadius(elementB) + 0.78
        : bondCompletionRadius(elementA) + bondCompletionRadius(elementB) + (elementA === "H" || elementB === "H" ? 0.2 : 0.48);
      const hardCap = coordinationLike ? 2.9 : 2.3;
      if (distance > limit || distance > hardCap) continue;

      candidates.push({
        a: atomA,
        b: atomB,
        key: pairKey,
        order: 1,
        coordinationLike,
        score: distance / limit,
      });
    }
  }

  candidates.sort((left, right) => left.score - right.score);

  candidates.forEach((candidate) => {
    if (bondedPairs.has(candidate.key)) return;

    const elementA = normalizeElement(candidate.a.elem || candidate.a.atom);
    const elementB = normalizeElement(candidate.b.elem || candidate.b.atom);
    const valenceA = approximateCurrentValence(atomMap, candidate.a);
    const valenceB = approximateCurrentValence(atomMap, candidate.b);
    const neighborCountA = heavyNeighborCount(atomMap, candidate.a);
    const neighborCountB = heavyNeighborCount(atomMap, candidate.b);

    if (!candidate.coordinationLike) {
      if (valenceA + candidate.order > maxValenceForElement(elementA) + 0.2) return;
      if (valenceB + candidate.order > maxValenceForElement(elementB) + 0.2) return;
    }

    if (neighborCountA >= coordinationCap(elementA) || neighborCountB >= coordinationCap(elementB)) return;

    candidate.a.bonds.push(candidate.b.index);
    candidate.a.bondOrder.push(candidate.order);
    candidate.b.bonds.push(candidate.a.index);
    candidate.b.bondOrder.push(candidate.order);
    bondedPairs.add(candidate.key);
    state.completedBondCount += 1;
  });
}

function removeBondReference(atom, otherIndex) {
  const refs = Array.isArray(atom.bonds) ? atom.bonds : [];
  const orders = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];
  const nextRefs = [];
  const nextOrders = [];

  refs.forEach((ref, index) => {
    if (Number(ref) === Number(otherIndex)) return;
    nextRefs.push(ref);
    nextOrders.push(Number(orders[index] || 1));
  });

  atom.bonds = nextRefs;
  atom.bondOrder = nextOrders;
}

function setBondOnAtoms(leftAtom, rightAtom, order) {
  removeBondReference(leftAtom, rightAtom.index);
  removeBondReference(rightAtom, leftAtom.index);

  if (order <= 0) return;

  leftAtom.bonds.push(rightAtom.index);
  leftAtom.bondOrder.push(order);
  rightAtom.bonds.push(leftAtom.index);
  rightAtom.bondOrder.push(order);
}

function applyManualBondOverrides(model) {
  if (!state.manualBondOverrides.size) return;

  const atomMap = new Map();
  model.selectedAtoms({}).forEach((atom, index) => {
    const atomIndex = Number(atom.index ?? index);
    atom.index = atomIndex;
    atom.bonds = Array.isArray(atom.bonds) ? [...atom.bonds] : [];
    atom.bondOrder = Array.isArray(atom.bondOrder) ? [...atom.bondOrder] : [];
    atomMap.set(atomIndex, atom);
  });

  state.manualBondOverrides.forEach((order, key) => {
    const [leftIndex, rightIndex] = key.split("-").map(Number);
    const leftAtom = atomMap.get(leftIndex);
    const rightAtom = atomMap.get(rightIndex);
    if (!leftAtom || !rightAtom) return;
    setBondOnAtoms(leftAtom, rightAtom, order);
  });
}

function getCarbonylNeighborProfile(parent, carbonNeighbor, atomMap) {
  const carbon = carbonNeighbor.atom;
  if (!carbon) return null;

  const refs = Array.isArray(carbon.bonds) ? carbon.bonds : [];
  const orders = Array.isArray(carbon.bondOrder) ? carbon.bondOrder : [];
  const oxygenLike = [];

  refs.forEach((ref, index) => {
    const neighbor = atomMap.get(ref);
    if (!neighbor || Number(neighbor.index) === Number(parent.index)) return;
    const element = normalizeElement(neighbor.elem || neighbor.atom);
    if (!["O", "S", "N"].includes(element)) return;
    const delta = subVectors(neighbor, carbon);
    oxygenLike.push({
      atom: neighbor,
      element,
      order: resolvedNeighborBondOrder("C", element, Math.hypot(delta.x, delta.y, delta.z), Number(orders[index] || 1)),
      distance: Math.hypot(delta.x, delta.y, delta.z),
    });
  });

  return oxygenLike.length ? oxygenLike : null;
}

function shouldAttachHydrogenToOxygen(parent, neighbors, atomMap) {
  const heavyNeighbors = neighbors.filter((entry) => entry.element !== "H" && !isMetalElement(entry.element));
  if (heavyNeighbors.length !== 1) return null;

  const carbonNeighbor = heavyNeighbors[0];
  if (carbonNeighbor.element !== "C") return null;
  if (carbonNeighbor.order >= 1.75) return false;

  const profile = getCarbonylNeighborProfile(parent, carbonNeighbor, atomMap);
  if (!profile) return null;

  const sameFamily = profile.filter((entry) => entry.element === "O");
  if (!sameFamily.length) return null;

  if (profile.some((entry) => entry.order >= 1.75)) {
    return true;
  }

  const thisDistance = vectorLength(subVectors(parent, carbonNeighbor.atom));
  const longestDistance = Math.max(...sameFamily.map((entry) => entry.distance));
  if (sameFamily.length >= 2 && thisDistance >= longestDistance - 0.03) {
    return true;
  }

  return false;
}

function computeMissingHydrogenCount(parent, neighbors, atomMap) {
  const element = normalizeElement(parent.elem || parent.atom);
  if (!["C", "N", "O", "S"].includes(element)) return 0;

  const heavyNeighbors = neighbors.filter((entry) => entry.element !== "H");

  if (["N", "O", "S"].includes(element) && heavyNeighbors.some((entry) => isMetalElement(entry.element))) {
    return 0;
  }

  let targetValence = 0;
  if (element === "C") targetValence = 4;
  if (element === "N") targetValence = 3;
  if (element === "O") targetValence = 2;
  if (element === "S") targetValence = 2;

  let valence = 0;
  neighbors.forEach((entry) => {
    if (isMetalElement(entry.element)) return;
    valence += entry.order;
  });

  if (element === "O") {
    const oxygenDecision = shouldAttachHydrogenToOxygen(parent, neighbors, atomMap);
    if (oxygenDecision === false) return 0;
    if (oxygenDecision === true) {
      return valence < 1.6 ? 1 : 0;
    }
  }

  if (element === "N" && valence > 3.2) targetValence = 4;
  if (element === "S" && valence > 2.4) return 0;

  if (element === "C" && heavyNeighbors.length >= 3) {
    const heteroHeavyCount = heavyNeighbors.filter((entry) => ["N", "O", "S"].includes(entry.element)).length;
    if (heteroHeavyCount >= 2) {
      return 0;
    }
  }

  return Math.max(0, Math.min(4, Math.floor(targetValence - valence + 0.12)));
}

function generateHydrogenDirections(existingVectors, count) {
  const normalized = existingVectors.map(normalizeVector);

  if (count === 1) {
    const sum = normalized.reduce((acc, vector) => addVectors(acc, vector), { x: 0, y: 0, z: 0 });
    if (Math.hypot(sum.x, sum.y, sum.z) < 1e-6) {
      if (normalized.length >= 2) {
        return [normalizeVector(crossVectors(normalized[0], normalized[1]))];
      }
      return [{ x: 1, y: 0, z: 0 }];
    }
    return [normalizeVector(scaleVector(sum, -1))];
  }

  if (count === 2) {
    if (normalized.length === 0) {
      return [
        normalizeVector({ x: 1, y: 0.35, z: 0.2 }),
        normalizeVector({ x: -1, y: 0.35, z: -0.2 }),
      ];
    }

    if (normalized.length === 1) {
      const base = normalizeVector(scaleVector(normalized[0], -1));
      const perp = pickPerpendicular(base);
      const theta = 70.5 * Math.PI / 180;
      return [
        normalizeVector(addVectors(scaleVector(base, Math.cos(theta)), scaleVector(perp, Math.sin(theta)))),
        normalizeVector(addVectors(scaleVector(base, Math.cos(theta)), scaleVector(perp, -Math.sin(theta)))),
      ];
    }

    const base = normalizeVector(scaleVector(addVectors(normalized[0], normalized[1]), -1));
    const planeNormal = normalizeVector(crossVectors(normalized[0], normalized[1]));
    const perp = Math.hypot(planeNormal.x, planeNormal.y, planeNormal.z) < 1e-6 ? pickPerpendicular(base) : planeNormal;
    const theta = 38 * Math.PI / 180;
    return [
      normalizeVector(addVectors(scaleVector(base, Math.cos(theta)), scaleVector(perp, Math.sin(theta)))),
      normalizeVector(addVectors(scaleVector(base, Math.cos(theta)), scaleVector(perp, -Math.sin(theta)))),
    ];
  }

  if (count === 3) {
    const axis = normalized.length ? normalizeVector(scaleVector(normalized[0], -1)) : { x: 1, y: 0, z: 0 };
    const perpA = pickPerpendicular(axis);
    const perpB = normalizeVector(crossVectors(axis, perpA));
    const theta = 70.5 * Math.PI / 180;

    return [0, 120, 240].map((degrees) => {
      const radians = degrees * Math.PI / 180;
      const ring = addVectors(
        scaleVector(perpA, Math.cos(radians)),
        scaleVector(perpB, Math.sin(radians)),
      );
      return normalizeVector(addVectors(scaleVector(axis, Math.cos(theta)), scaleVector(ring, Math.sin(theta))));
    });
  }

  return [
    normalizeVector({ x: 1, y: 1, z: 1 }),
    normalizeVector({ x: -1, y: -1, z: 1 }),
    normalizeVector({ x: -1, y: 1, z: -1 }),
    normalizeVector({ x: 1, y: -1, z: -1 }),
  ].slice(0, count);
}

function projectVectorPerpendicular(vector, axis) {
  const axisUnit = normalizeSafe(axis);
  return subVectors(vector, scaleVector(axisUnit, dotVectors(vector, axisUnit)));
}

function generateCarboxylHydrogenDirection(parent, neighbors, atomMap) {
  const element = normalizeElement(parent.elem || parent.atom);
  if (element !== "O") return null;

  const heavyNeighbors = neighbors.filter((entry) => entry.element !== "H" && !isMetalElement(entry.element));
  if (heavyNeighbors.length !== 1) return null;

  const carbonNeighbor = heavyNeighbors[0];
  if (carbonNeighbor.element !== "C" || carbonNeighbor.order >= 1.75) return null;

  const profile = getCarbonylNeighborProfile(parent, carbonNeighbor, atomMap);
  if (!profile?.length) return null;

  const partnerOxygen = profile
    .filter((entry) => entry.element === "O" && Number(entry.atom.index) !== Number(parent.index))
    .sort((left, right) => (right.order - left.order) || (left.distance - right.distance))[0];

  if (!partnerOxygen?.atom) return null;

  const toCarbon = normalizeSafe(subVectors(carbonNeighbor.atom, parent));
  let lateral = projectVectorPerpendicular(subVectors(parent, partnerOxygen.atom), toCarbon);

  if (vectorLength(lateral) < 1e-6) {
    const carbon = carbonNeighbor.atom;
    const carbonRefs = Array.isArray(carbon.bonds) ? carbon.bonds : [];
    carbonRefs.some((ref) => {
      const neighbor = atomMap.get(ref);
      if (!neighbor) return false;
      const neighborIndex = Number(neighbor.index);
      if (neighborIndex === Number(parent.index) || neighborIndex === Number(partnerOxygen.atom.index)) return false;
      lateral = projectVectorPerpendicular(scaleVector(subVectors(neighbor, carbon), -1), toCarbon);
      return vectorLength(lateral) >= 1e-6;
    });
  }

  if (vectorLength(lateral) < 1e-6) {
    lateral = pickPerpendicular(toCarbon);
  } else {
    lateral = normalizeSafe(lateral);
  }

  const targetAngle = 106 * Math.PI / 180;
  const bendOffset = Math.PI - targetAngle;
  return normalizeSafe(
    addVectors(
      scaleVector(toCarbon, -Math.cos(bendOffset)),
      scaleVector(lateral, Math.sin(bendOffset)),
    ),
  );
}

function generateAutoHydrogenDirections(parent, neighbors, existingVectors, atomMap, missingCount) {
  if (missingCount === 1) {
    const carboxylDirection = generateCarboxylHydrogenDirection(parent, neighbors, atomMap);
    if (carboxylDirection) {
      return [carboxylDirection];
    }
  }

  return generateHydrogenDirections(existingVectors, missingCount);
}

function addAutoHydrogens(model, trackState = true) {
  if (!controls.autoAddHydrogens.checked) {
    if (trackState) {
      state.generatedHydrogenCount = 0;
    }
    return;
  }

  const atoms = model.selectedAtoms({});
  const atomMap = new Map();
  const occupiedHydrogenSites = [];
  let maxIndex = atoms.length - 1;

  atoms.forEach((atom, arrayIndex) => {
    const atomIndex = atom.index ?? arrayIndex;
    maxIndex = Math.max(maxIndex, atomIndex);
    atomMap.set(atomIndex, atom);
  });

  const generatedAtoms = [];

  atoms.forEach((atom, arrayIndex) => {
    const element = normalizeElement(atom.elem || atom.atom);
    if (!["C", "N", "O", "S"].includes(element)) return;

    const atomIndex = atom.index ?? arrayIndex;
    const bondRefs = Array.isArray(atom.bonds) ? atom.bonds : [];
    const bondOrders = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];
    const neighbors = [];
    const neighborVectors = [];

    bondRefs.forEach((bondRef, bondIndex) => {
      const neighbor = atomMap.get(bondRef);
      if (!neighbor) return;

      const neighborElement = normalizeElement(neighbor.elem || neighbor.atom);
      const delta = subVectors(neighbor, atom);
      const distance = Math.hypot(delta.x, delta.y, delta.z);
      const effectiveOrder = resolvedNeighborBondOrder(
        element,
        neighborElement,
        distance,
        Number(bondOrders[bondIndex] || 1),
      );

      neighbors.push({
        element: neighborElement,
        order: effectiveOrder,
        atom: neighbor,
      });
      neighborVectors.push(delta);

      if (neighborElement === "H") {
        occupiedHydrogenSites.push({ parent: atomIndex, vector: normalizeVector(delta) });
      }
    });

    const missingCount = computeMissingHydrogenCount(atom, neighbors, atomMap);
    if (!missingCount) return;

    const directions = generateAutoHydrogenDirections(atom, neighbors, neighborVectors, atomMap, missingCount);
    const bondLength = getHydrogenBondLength(element);

    directions.forEach((direction) => {
      const unitDirection = normalizeVector(direction);
      const tooCloseToExistingH = occupiedHydrogenSites.some((site) => {
        if (site.parent !== atomIndex) return false;
        const dot = site.vector.x * unitDirection.x + site.vector.y * unitDirection.y + site.vector.z * unitDirection.z;
        return dot > 0.92;
      });

      if (tooCloseToExistingH) return;

      maxIndex += 1;
      const parentBonds = Array.isArray(atom.bonds) ? atom.bonds : [];
      const parentBondOrders = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];
      atom.bonds = parentBonds;
      atom.bondOrder = parentBondOrders;
      atom.bonds.push(maxIndex);
      atom.bondOrder.push(1);

      generatedAtoms.push({
        elem: "H",
        serial: maxIndex + 1,
        index: maxIndex,
        x: atom.x + unitDirection.x * bondLength,
        y: atom.y + unitDirection.y * bondLength,
        z: atom.z + unitDirection.z * bondLength,
        bonds: [atomIndex],
        bondOrder: [1],
      });

      occupiedHydrogenSites.push({ parent: atomIndex, vector: unitDirection });
    });
  });

  if (generatedAtoms.length) {
    model.addAtoms(generatedAtoms);
  }

  if (trackState) {
    state.generatedHydrogenCount = generatedAtoms.length;
  }
}

function applyModelStyles(model) {
  state.currentElements.forEach((element) => {
    model.setStyle({ elem: element }, buildStyle(state.elementColors[element]));
  });

  const overrideGroups = new Map();
  state.atomAppearanceOverrides.forEach((appearance, atomIndex) => {
    const signature = JSON.stringify(appearance);
    if (!overrideGroups.has(signature)) {
      overrideGroups.set(signature, {
        indices: [],
        appearance,
      });
    }
    overrideGroups.get(signature).indices.push(atomIndex);
  });

  overrideGroups.forEach(({ indices, appearance }) => {
    model.setStyle({ index: indices }, buildStyle(appearance.color, appearance));
  });
}

function applyHydrogenVisibilityToModel(model) {
  if (controls.showHydrogens.checked) return;

  model.setStyle(
    { elem: "H" },
    {
      sphere: { hidden: true },
      stick: { hidden: true },
      line: { hidden: true },
      cross: { hidden: true },
    },
  );
}

function applyAtomInteractionStateToModel(model) {
  if (state.hiddenAtomIndices.size) {
    model.setStyle(
      { index: [...state.hiddenAtomIndices] },
      {
        sphere: { hidden: true },
        stick: { hidden: true },
        line: { hidden: true },
        cross: { hidden: true },
      },
    );
  }
}

function buildAtomAdjacency(model = state.baseModel) {
  const atoms = model?.selectedAtoms?.({}) || [];
  const adjacency = new Map();
  atoms.forEach((atom, index) => {
    const atomIndex = Number(atom.index ?? index);
    adjacency.set(atomIndex, []);
  });

  atoms.forEach((atom, index) => {
    const atomIndex = Number(atom.index ?? index);
    const refs = Array.isArray(atom.bonds) ? atom.bonds : [];
    refs.forEach((ref) => {
      if (adjacency.has(ref)) {
        adjacency.get(atomIndex).push(ref);
      }
    });
  });

  return adjacency;
}

function expandConnectedSelection(seedIndices, adjacency = buildAtomAdjacency()) {
  const queue = [...seedIndices];
  const visited = new Set(queue);
  while (queue.length) {
    const current = queue.shift();
    (adjacency.get(current) || []).forEach((neighbor) => {
      if (visited.has(neighbor)) return;
      visited.add(neighbor);
      queue.push(neighbor);
    });
  }
  return visited;
}

function pickAtomFromVisibleCanvas(clientX, clientY) {
  if (!state.baseModel) return null;

  let scene;
  try {
    scene = buildIllustrationScene();
  } catch (error) {
    return null;
  }

  const rect = $("viewer").getBoundingClientRect();
  const localX = clientX - rect.left;
  const localY = clientY - rect.top;
  let bestAtom = null;
  let bestDistance = Infinity;

  scene.atoms.forEach((atom) => {
    const dx = localX - atom.x;
    const dy = localY - atom.y;
    const distance = Math.hypot(dx, dy);
    const hitRadius = Math.max(8, atom.radius + 5);
    if (distance <= hitRadius && distance < bestDistance) {
      bestDistance = distance;
      bestAtom = atom;
    }
  });

  if (!bestAtom) return null;

  const atoms = state.baseModel.selectedAtoms({});
  return atoms.find((atom, index) => Number(atom.index ?? index) === bestAtom.rawIndex) || null;
}

function togglePickedAtom(atom) {
  if (!controls.atomSelectionMode.checked || !atom) return;
  const atomIndex = Number(atom.index ?? -1);
  if (atomIndex < 0 || state.hiddenAtomIndices.has(atomIndex)) return;

  if (state.pickedAtomIndices.has(atomIndex)) {
    state.pickedAtomIndices.delete(atomIndex);
    setStatus(`已取消选中原子 ${normalizeElement(atom.elem || atom.atom)}${atomIndex + 1}`);
  } else {
    state.pickedAtomIndices.add(atomIndex);
    setStatus(`已选中原子 ${normalizeElement(atom.elem || atom.atom)}${atomIndex + 1}`);
  }

  renderStructure(false);
}

function handleViewerPointerDown(event) {
  state.pointerDownPosition = {
    x: event.clientX,
    y: event.clientY,
  };
}

function handleViewerClick(event) {
  if (!controls.atomSelectionMode.checked) return;

  const down = state.pointerDownPosition;
  if (down) {
    const travel = Math.hypot(event.clientX - down.x, event.clientY - down.y);
    if (travel > 6) {
      state.pointerDownPosition = null;
      return;
    }
  }

  state.pointerDownPosition = null;
  const atom = pickAtomFromVisibleCanvas(event.clientX, event.clientY);
  if (!atom) {
    if (state.pickedAtomIndices.size) {
      clearPickedAtoms();
      setStatus("已取消当前原子选中");
    }
    return;
  }
  togglePickedAtom(atom);
}

function bindAtomPicking() {
  const frameElement = document.querySelector(".viewer-frame");
  if (!frameElement || frameElement.dataset.selectionBound === "true") return;

  frameElement.addEventListener("pointerdown", handleViewerPointerDown, true);
  frameElement.addEventListener("pointerup", handleViewerClick, true);
  frameElement.dataset.selectionBound = "true";
}

function hidePickedAtoms() {
  if (!state.pickedAtomIndices.size) return;
  pushUndoSnapshot("隐藏原子");
  state.pickedAtomIndices.forEach((index) => state.hiddenAtomIndices.add(index));
  const hiddenNow = state.pickedAtomIndices.size;
  state.pickedAtomIndices.clear();
  state.sceneVersion += 1;
  renderStructure(false);
  setStatus(`已隐藏 ${hiddenNow} 个选中原子`);
}

function selectCurrentMolecules() {
  if (!state.baseModel || !state.pickedAtomIndices.size) {
    setStatus("请先选中至少一个原子，再扩展到所在分子");
    return;
  }
  pushUndoSnapshot("选中分子");
  const visited = expandConnectedSelection(state.pickedAtomIndices);

  state.pickedAtomIndices = visited;
  state.sceneVersion += 1;
  renderStructure(false);

  const hiddenWithin = [...visited].filter((index) => state.hiddenAtomIndices.has(index)).length;
  setStatus(hiddenWithin
    ? `已选中所在分子，共 ${visited.size} 个原子，其中 ${hiddenWithin} 个当前处于隐藏状态`
    : `已选中所在分子，共 ${visited.size} 个原子`);
}

function updateMeasureHint() {
  if (!controls.measureHint) return;
  controls.clearMeasureButton.disabled = !state.devBoundingBox;
  controls.measureHint.textContent = state.devBoundingBox
    ? `${state.devBoundingBox.label} · X ${state.devBoundingBox.dimensions.x.toFixed(2)} Å · Y ${state.devBoundingBox.dimensions.y.toFixed(2)} Å · Z ${state.devBoundingBox.dimensions.z.toFixed(2)} Å`
    : "先选中一个或多个原子，再一键用长方体框住对应的小分子，并把边缘原子的原子半径一并计入尺寸。";
}

function measureSelectedMolecule() {
  if (!state.baseModel || !state.pickedAtomIndices.size) {
    setStatus("请先选中原子，再生成尺寸框");
    return;
  }

  pushUndoSnapshot("尺寸框");
  const selectedIndices = expandConnectedSelection(state.pickedAtomIndices);
  const atoms = extractMeasurementAtoms(selectedIndices);

  if (!atoms.length) {
    setStatus("当前没有可测量的分子原子");
    return;
  }

  const tolerance = 1e-4;
  const specialBox = buildSpecialMeasureBox(atoms, tolerance);
  if (specialBox) {
    state.devBoundingBox = specialBox;
    state.sceneVersion += 1;
    renderStructure(false);
    setStatus(`已生成尺寸框：${specialBox.dimensions.x.toFixed(2)} × ${specialBox.dimensions.y.toFixed(2)} × ${specialBox.dimensions.z.toFixed(2)} Å`);
    return;
  }

  const minCoordX = Math.min(...atoms.map((atom) => atom.x));
  const maxCoordX = Math.max(...atoms.map((atom) => atom.x));
  const minCoordY = Math.min(...atoms.map((atom) => atom.y));
  const maxCoordY = Math.max(...atoms.map((atom) => atom.y));
  const minCoordZ = Math.min(...atoms.map((atom) => atom.z));
  const maxCoordZ = Math.max(...atoms.map((atom) => atom.z));

  const boundaryRadius = (axis, target, direction) => atoms
    .filter((atom) => direction === "min"
      ? Math.abs(atom[axis] - target) < tolerance
      : Math.abs(atom[axis] - target) < tolerance)
    .reduce((best, atom) => Math.max(best, getCovalentRadius(atom.element || "C")), 0);

  const minRadiusX = boundaryRadius("x", minCoordX, "min");
  const maxRadiusX = boundaryRadius("x", maxCoordX, "max");
  const minRadiusY = boundaryRadius("y", minCoordY, "min");
  const maxRadiusY = boundaryRadius("y", maxCoordY, "max");
  const minRadiusZ = boundaryRadius("z", minCoordZ, "min");
  const maxRadiusZ = boundaryRadius("z", maxCoordZ, "max");

  const xExtents = {
    min: minCoordX - minRadiusX,
    max: maxCoordX + maxRadiusX,
    dimension: (maxCoordX - minCoordX) + minRadiusX + maxRadiusX,
  };

  const yExtents = {
    min: minCoordY - minRadiusY,
    max: maxCoordY + maxRadiusY,
    dimension: (maxCoordY - minCoordY) + minRadiusY + maxRadiusY,
  };

  const zExtents = {
    min: minCoordZ - minRadiusZ,
    max: maxCoordZ + maxRadiusZ,
    dimension: (maxCoordZ - minCoordZ) + minRadiusZ + maxRadiusZ,
  };

  const min = {
    x: xExtents.min,
    y: yExtents.min,
    z: zExtents.min,
  };
  const max = {
    x: xExtents.max,
    y: yExtents.max,
    z: zExtents.max,
  };
  state.devBoundingBox = {
    min,
    max,
    dimensions: {
      x: xExtents.dimension,
      y: yExtents.dimension,
      z: zExtents.dimension,
    },
    label: `${atoms.length} atoms · atomic radius box`,
  };
  state.sceneVersion += 1;
  renderStructure(false);
  setStatus(`已生成尺寸框：${state.devBoundingBox.dimensions.x.toFixed(2)} × ${state.devBoundingBox.dimensions.y.toFixed(2)} × ${state.devBoundingBox.dimensions.z.toFixed(2)} Å`);
}

function clearMeasureBox() {
  if (!state.devBoundingBox) return;
  pushUndoSnapshot("清除尺寸框");
  state.devBoundingBox = null;
  state.sceneVersion += 1;
  renderStructure(false);
  setStatus("已清除尺寸框");
}

function getPoreRequestAtoms() {
  const structure = buildReplicatedRenderableStructure();
  return structure.atoms.map((atom) => ({
    element: atom.element,
    x: atom.x,
    y: atom.y,
    z: atom.z,
  }));
}

function meshToObj(mesh, objectName = "GenMatViewerMesh") {
  if (!mesh?.vertices?.length || !mesh?.faces?.length) return "";
  const lines = [`o ${objectName}`];
  mesh.vertices.forEach(([x, y, z]) => {
    lines.push(`v ${x.toFixed(6)} ${y.toFixed(6)} ${z.toFixed(6)}`);
  });
  mesh.faces.forEach(([a, b, c]) => {
    lines.push(`f ${a + 1} ${b + 1} ${c + 1}`);
  });
  return `${lines.join("\n")}\n`;
}

async function generatePoreSurface() {
  if (!GENMAT_ENABLE_PORE) {
    setStatus("MatGen 内置结构查看器当前不包含孔道模块");
    return;
  }
  if (!canGeneratePoreSurface()) {
    setStatus("孔道分析当前只对 CIF 完整晶体视图启用");
    return;
  }
  await refreshBackendServiceState();
  if (state.backendService.status !== "online") {
    setStatus("当前未连接本地服务。请先启动MatGen 后端，再生成孔道。");
    return;
  }

  pushUndoSnapshot("孔道网格");
  state.devPore.loading = true;
  updateDevPoreUI();
  setStatus("正在生成周期孔道网格...");

  try {
    const poreApi = `${state.backendService.baseUrl || getBackendBaseCandidates()[0]}/api/pore/render`;
    const response = await fetch(poreApi, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cifText: state.rawText,
        probeRadius: getActivePoreProbeRadius(),
        surfaceMode: state.devPore.surfaceMode,
        componentFilter: state.devPore.componentFilter,
        percolationFilter: state.devPore.percolationFilter,
        colorMode: state.devPore.colorMode,
        smoothing: state.devPore.smoothing,
        supercell: {
          a: Number(controls.supercellA.value || 1),
          b: Number(controls.supercellB.value || 1),
          c: Number(controls.supercellC.value || 1),
        },
      }),
    });
    const result = await response.json();
    if (!response.ok || !result.ok) {
      throw new Error(result.error || "孔道计算失败");
    }

    state.devPore.mesh = result.mesh;
    state.devPore.legendRange = result.legendRange || null;
    state.devPore.cell = result.cell || null;
    state.sceneVersion += 1;
    renderStructure(false);
    setStatus("已生成周期孔道网格");
  } catch (error) {
    console.error(error);
    setStatus(`孔道生成失败：${error.message}`);
  } finally {
    state.devPore.loading = false;
    updateDevPoreUI();
  }
}

async function analyzePoreWithZeopp() {
  if (!GENMAT_ENABLE_PORE) {
    setStatus("MatGen 内置结构查看器当前不包含 Zeo++ 高级分析");
    return;
  }
  if (!canGeneratePoreSurface()) {
    setStatus("高级分析当前只对 CIF 完整晶体视图启用");
    return;
  }
  await refreshBackendServiceState();
  if (state.backendService.status !== "online") {
    setStatus("当前未连接本地服务。请先启动MatGen 后端，再使用 Zeo++ 高级分析。");
    return;
  }

  pushUndoSnapshot("孔道高级分析");
  state.devPore.loading = true;
  updateDevPoreUI();
  setStatus("正在运行内置 Zeo++ 分析...");

  try {
    const poreApi = `${state.backendService.baseUrl}/api/zeopp/analyze`;
    const response = await fetch(poreApi, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cifText: state.rawText,
        mode: "one_click",
        probes: ["H2", "CO2", "N2", "CH4"],
        highAccuracy: state.devPore.highAccuracy,
      }),
    });
    const result = await response.json();
    if (!response.ok || !result.ok) {
      throw new Error(result.error || "Zeo++ 分析失败");
    }
    state.devPore.analysisResults = result.results || [];
    updateDevPoreUI();
    setStatus("Zeo++ 分析完成");
  } catch (error) {
    console.error(error);
    const message = String(error.message || "");
    state.devPore.analysisResults = [{
      ok: false,
      probe: { name: "Zeo++" },
      error: message.includes("重新安装") ? "内置 Zeo++ 后端缺失，请重新安装 MatGen。" : message,
    }];
    updateDevPoreUI();
    setStatus(`高级分析失败：${message}`);
  } finally {
    state.devPore.loading = false;
    updateDevPoreUI();
  }
}

function clearPoreSurface() {
  if (!state.devPore.mesh && !state.devPore.analysisResults.length) return;
  pushUndoSnapshot("清除孔道");
  resetDevPoreArtifacts();
  state.sceneVersion += 1;
  renderStructure(false);
  setStatus("已清除孔道分析结果");
}

function exportPoreObj() {
  if (!state.devPore.mesh) {
    setStatus("当前没有可导出的孔道网格");
    return;
  }

  const obj = meshToObj(state.devPore.mesh, "GenMatViewerPore");
  const blob = new Blob([obj], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${state.fileName.replace(/\.[^.]+$/, "")}-pore.obj`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  setStatus("孔道 OBJ 已导出");
}

function applyBondEdit(order) {
  const pair = getSelectedAtomPair();
  if (!pair) {
    setStatus("请先精确选中两个原子再编辑化学键");
    return;
  }

  pushUndoSnapshot(order > 0 ? "编辑化学键" : "删除化学键");
  const [leftIndex, rightIndex] = pair;
  const key = canonicalBondKey(leftIndex, rightIndex);
  state.manualBondOverrides.set(key, order);
  state.generatedHydrogenCount = 0;
  state.coordinateOverrides = null;
  state.optimizationSummary = "原始导入坐标";
  state.sceneVersion += 1;
  renderStructure(false);

  if (order > 0) {
    const label = order === 1 ? "单键" : order === 2 ? "双键" : "三键";
    setStatus(`已将 ${describeSelectedBondPair()} 设为${label}`);
  } else {
    setStatus(`已删除 ${describeSelectedBondPair()} 之间的化学键`);
  }
}

function clearPickedAtoms() {
  if (!state.pickedAtomIndices.size) return;
  state.pickedAtomIndices.clear();
  state.sceneVersion += 1;
  renderStructure(false);
  setStatus("已清除原子选中状态");
}

function showAllHiddenAtoms() {
  if (!state.hiddenAtomIndices.size) return;
  pushUndoSnapshot("恢复隐藏原子");
  state.hiddenAtomIndices.clear();
  state.pickedAtomIndices.clear();
  state.sceneVersion += 1;
  renderStructure(false);
  setStatus("已恢复全部隐藏原子");
}

function renderStructure(resetView = true) {
  if (!viewer || !state.rawText) return;

  try {
    viewer.removeAllModels();
    viewer.removeAllShapes();
    viewer.removeAllLabels();
    viewer.removeAllSurfaces();

    viewer.setProjection(controls.projection.value);
    applyLightingRig();

    const model = viewer.addModel(state.rawText, state.format, getParserOptions());
    state.baseModel = model;
    state.sourceAtomCount = model.selectedAtoms({}).length;
    applyCoordinateOverrides(model);

    completeMissingCifBonds(model);
    applyManualBondOverrides(model);
    addAutoHydrogens(model);

    readModelAtoms(model);
    applyModelStyles(model);
    applyHydrogenVisibilityToModel(model);
    applyAtomInteractionStateToModel(model);

    if (resetView) {
      viewer.zoomTo();
    }

    viewer.render();
    viewer.resize();
    viewer.spin(Boolean(controls.spinEnabled.checked));
    bindAtomPicking();

    state.sceneVersion += 1;
    state.illustrationSignature = "";
    renderElementPalette();
    updateInfo();
    updateOptimizationUI();
    updateAtomInteractionUI();
    renderIllustrationCanvas(true);
  } catch (error) {
    console.error(error);
    setStatus(`解析失败：${error.message}`);
  }
}

function showWorkbenchEmptyState() {
  if (viewer) {
    viewer.removeAllModels();
    viewer.removeAllShapes();
    viewer.removeAllLabels();
    viewer.removeAllSurfaces();
    viewer.render();
  }
  state.rawText = "";
  state.sourceText = "";
  state.originalText = "";
  state.fileName = t("emptyTitle");
  state.format = "unknown";
  state.isCrystal = false;
  state.atomCount = 0;
  state.renderAtomCount = 0;
  state.sourceAtomCount = 0;
  state.currentElements = [];
  state.pickedAtomIndices.clear();
  state.hiddenAtomIndices.clear();
  updateInfo();
  renderElementPalette();
  setStatus(t("emptyStatus"));
}

function loadStructure(text, format, fileName, sourceLabel, options = {}) {
  if (!options.keepMatGenContext) {
    state.structureId = "";
  }
  state.baseFileName = fileName;
  state.originalText = text;
  state.format = format;
  state.cifBlocks = format === "cif" ? splitCifBlocks(text) : [];
  state.selectedCifBlock = 0;
  state.selectedDisorderMode = "all";
  state.fileName = state.cifBlocks.length > 1 ? `${fileName} · ${state.cifBlocks[0].name}` : fileName;
  state.coordinateOverrides = null;
  state.baseModel = null;
  state.sourceAtomCount = 0;
  state.optimizationSummary = "原始导入坐标";
  state.generatedHydrogenCount = 0;
  state.completedBondCount = 0;
  state.manualBondOverrides.clear();
  state.atomAppearanceOverrides.clear();
  state.devBoundingBox = null;
  state.devPore = getDefaultDevPoreState();
  state.pickedAtomIndices.clear();
  state.hiddenAtomIndices.clear();
  state.undoStack = [];
  state.renderAtomCount = 0;
  state.sceneVersion += 1;
  resetSelectionAppearance(false);
  syncDevPoreControls();
  updateCifBlockUI();
  rebuildActiveStructureText();
  setStatus(sourceLabel);
  renderStructure(true);
}

async function handleFile(file) {
  throw new Error("导入已禁用。请在 MatGen 工作台中导入文件。");
}

async function loadStructureFromQuery() {
  applyQueryContext();
  const params = new URLSearchParams(window.location.search);
  const structureUrl = params.get("structureUrl");
  const inlineContent = params.get("content");
  const filename = params.get("fileName") || params.get("filename") || "matgen-structure.cif";

  if (inlineContent) {
    const text = decodeURIComponent(inlineContent);
    loadStructure(text, inferFormat(filename), filename, `${t("serviceReady")} · ${filename}`, { keepMatGenContext: true });
    return true;
  }

  if (!structureUrl) {
    showWorkbenchEmptyState();
    return false;
  }

  try {
    const response = await fetch(structureUrl, { method: "GET" });
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    const contentType = response.headers.get("content-type") || "";
    let text = "";
    let name = filename;
    if (contentType.includes("application/json")) {
      const payload = await response.json();
      text = String(payload.content || payload.cif || "");
      name = String(payload.filename || payload.fileName || filename);
    } else {
      text = await response.text();
    }
    if (!text.trim()) throw new Error("empty structure content");
    loadStructure(text, inferFormat(name), name, `${t("serviceReady")} · ${name}`, { keepMatGenContext: true });
    return true;
  } catch (error) {
    console.error(error);
    setStatus(`从 MatGen 载入结构失败：${error.message}`);
    return false;
  }
}

function downloadSnapshot() {
  try {
    const canvas = $("illustrationCanvas");
    renderIllustrationCanvas(true);
    const uri = canvas.toDataURL("image/png");
    const link = document.createElement("a");
    link.href = uri;
    link.download = `${state.fileName.replace(/\.[^.]+$/, "")}.png`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setStatus("PNG 已导出");
  } catch (error) {
    console.error(error);
    setStatus(`PNG 导出失败：${error.message}`);
  }
}

function getCurrentViewState() {
  const view = viewer?.getView?.() || [0, 0, 0, 0, 0, 0, 0, 1];
  return {
    modelPosition: {
      x: Number(view[0] || 0),
      y: Number(view[1] || 0),
      z: Number(view[2] || 0),
    },
    distance: Math.max(8, viewer?.getPerceivedDistance?.() || 28),
    quaternion: {
      x: Number(view[4] || 0),
      y: Number(view[5] || 0),
      z: Number(view[6] || 0),
      w: Number(view[7] || 1),
    },
  };
}

function getCurrentQuaternion() {
  return getCurrentViewState().quaternion;
}

function quaternionFromRotationMatrix(matrix) {
  const trace = matrix[0][0] + matrix[1][1] + matrix[2][2];
  if (trace > 0) {
    const s = Math.sqrt(trace + 1) * 2;
    return {
      w: 0.25 * s,
      x: (matrix[2][1] - matrix[1][2]) / s,
      y: (matrix[0][2] - matrix[2][0]) / s,
      z: (matrix[1][0] - matrix[0][1]) / s,
    };
  }

  if (matrix[0][0] > matrix[1][1] && matrix[0][0] > matrix[2][2]) {
    const s = Math.sqrt(1 + matrix[0][0] - matrix[1][1] - matrix[2][2]) * 2;
    return {
      w: (matrix[2][1] - matrix[1][2]) / s,
      x: 0.25 * s,
      y: (matrix[0][1] + matrix[1][0]) / s,
      z: (matrix[0][2] + matrix[2][0]) / s,
    };
  }

  if (matrix[1][1] > matrix[2][2]) {
    const s = Math.sqrt(1 + matrix[1][1] - matrix[0][0] - matrix[2][2]) * 2;
    return {
      w: (matrix[0][2] - matrix[2][0]) / s,
      x: (matrix[0][1] + matrix[1][0]) / s,
      y: 0.25 * s,
      z: (matrix[1][2] + matrix[2][1]) / s,
    };
  }

  const s = Math.sqrt(1 + matrix[2][2] - matrix[0][0] - matrix[1][1]) * 2;
  return {
    w: (matrix[1][0] - matrix[0][1]) / s,
    x: (matrix[0][2] + matrix[2][0]) / s,
    y: (matrix[1][2] + matrix[2][1]) / s,
    z: 0.25 * s,
  };
}

function buildViewQuaternion(forward, upReference = { x: 0, y: 1, z: 0 }) {
  const forwardUnit = normalizeSafe(forward);
  let upUnit = normalizeSafe(upReference);
  if (Math.abs(dotVectors(forwardUnit, upUnit)) > 0.92) {
    upUnit = Math.abs(forwardUnit.z) < 0.92 ? { x: 0, y: 0, z: 1 } : { x: 0, y: 1, z: 0 };
  }

  const rightUnit = normalizeSafe(crossVectors(upUnit, forwardUnit));
  const adjustedUp = normalizeSafe(crossVectors(forwardUnit, rightUnit));

  return quaternionFromRotationMatrix([
    [rightUnit.x, rightUnit.y, rightUnit.z],
    [adjustedUp.x, adjustedUp.y, adjustedUp.z],
    [forwardUnit.x, forwardUnit.y, forwardUnit.z],
  ]);
}

function applyViewQuaternion(quaternion, statusMessage) {
  if (!viewer?.setView || !viewer?.getView) return;

  let view = viewer.getView() || [0, 0, 0, 0, 0, 0, 0, 1];
  view[4] = quaternion.x;
  view[5] = quaternion.y;
  view[6] = quaternion.z;
  view[7] = quaternion.w;
  viewer.setView(view);
  viewer.zoomTo();
  view = viewer.getView() || view;
  view[4] = quaternion.x;
  view[5] = quaternion.y;
  view[6] = quaternion.z;
  view[7] = quaternion.w;
  viewer.setView(view);
  viewer.render();
  state.illustrationSignature = "";
  renderIllustrationCanvas(true);
  if (statusMessage) {
    setStatus(statusMessage);
  }
}

function setAxisView(axis) {
  const directions = {
    x: { forward: { x: 1, y: 0, z: 0 }, up: { x: 0, y: 0, z: 1 }, label: "X" },
    y: { forward: { x: 0, y: 1, z: 0 }, up: { x: 0, y: 0, z: 1 }, label: "Y" },
    z: { forward: { x: 0, y: 0, z: 1 }, up: { x: 0, y: 1, z: 0 }, label: "Z" },
  };
  const config = directions[axis];
  if (!config) return;
  applyViewQuaternion(buildViewQuaternion(config.forward, config.up), `已切换到 ${config.label} 轴视角`);
}

function reciprocalCellVectors(cell) {
  const [aVector, bVector, cVector] = cell.vectors;
  const volume = dotVectors(aVector, crossVectors(bVector, cVector));
  if (Math.abs(volume) < 1e-8) {
    return null;
  }

  return {
    aStar: scaleVector(crossVectors(bVector, cVector), 1 / volume),
    bStar: scaleVector(crossVectors(cVector, aVector), 1 / volume),
    cStar: scaleVector(crossVectors(aVector, bVector), 1 / volume),
  };
}

function applyMillerView() {
  if (!state.crystalCell) {
    setStatus("当前不是晶体结构，无法按 hkl 晶面切换视角");
    return;
  }

  const h = Number($("millerH").value || 0);
  const k = Number($("millerK").value || 0);
  const l = Number($("millerL").value || 0);
  if (Math.abs(h) + Math.abs(k) + Math.abs(l) < 1e-8) {
    setStatus("hkl 不能同时为 0");
    return;
  }

  const reciprocal = reciprocalCellVectors(state.crystalCell);
  if (!reciprocal) {
    setStatus("晶胞参数异常，无法计算 hkl 法向");
    return;
  }

  const normal = addVectors(
    addVectors(scaleVector(reciprocal.aStar, h), scaleVector(reciprocal.bStar, k)),
    scaleVector(reciprocal.cStar, l),
  );
  const upReference = Math.abs(dotVectors(normalizeSafe(normal), normalizeSafe(state.crystalCell.vectors[2]))) > 0.92
    ? state.crystalCell.vectors[1]
    : state.crystalCell.vectors[2];
  applyViewQuaternion(buildViewQuaternion(normal, upReference), `已切换到垂直于 (${h}${k}${l}) 晶面的视角`);
}

function getIllustrationLightRig() {
  const strength = Number(controls.aoStrength.value);
  const radius = Number(controls.aoRadius.value);
  const baseColor = controls.backgroundColor.value;
  const shadowDepth = 0.1 + strength * 0.17;
  const softness = 0.5 + radius * 0.045;

  switch (controls.lightingPreset.value) {
    case "northern":
      return {
        lightVector: normalizeVector({ x: -0.58, y: 0.82, z: 0.64 }),
        ambient: 0.44,
        shadowDepth,
        softness,
        backdropTop: brightenColor(baseColor, 0.18),
        backdropBottom: brightenColor(baseColor, 0.05),
        glowLeft: "#f1fbff",
        glowRight: "#d7ebff",
        cellColor: withAlpha("#8aa8c8", 0.72),
      };
    case "museum":
      return {
        lightVector: normalizeVector({ x: -0.42, y: 0.65, z: 0.52 }),
        ambient: 0.22,
        shadowDepth: shadowDepth + 0.08,
        softness: softness + 0.08,
        backdropTop: deepenColor(baseColor, 0.8),
        backdropBottom: deepenColor(baseColor, 0.92),
        glowLeft: "#4d627c",
        glowRight: "#111a25",
        cellColor: withAlpha("#fff0dc", 0.62),
      };
    case "sunset":
      return {
        lightVector: normalizeVector({ x: -0.7, y: 0.36, z: 0.58 }),
        ambient: 0.34,
        shadowDepth: shadowDepth + 0.03,
        softness,
        backdropTop: brightenColor(baseColor, 0.16),
        backdropBottom: mixColors(baseColor, "#f3d0bb", 0.4),
        glowLeft: "#ffe5cb",
        glowRight: "#ffd6df",
        cellColor: withAlpha("#f0bf9b", 0.72),
      };
    case "blueprint":
      return {
        lightVector: normalizeVector({ x: -0.55, y: 0.76, z: 0.78 }),
        ambient: 0.36,
        shadowDepth: shadowDepth + 0.02,
        softness: softness + 0.04,
        backdropTop: "#edf8ff",
        backdropBottom: "#dbefff",
        glowLeft: "#ffffff",
        glowRight: "#d3ebff",
        cellColor: withAlpha("#76a8ca", 0.8),
      };
    case "studio":
    default:
      return {
        lightVector: normalizeVector({ x: -0.48, y: 0.78, z: 0.72 }),
        ambient: 0.38,
        shadowDepth,
        softness,
        backdropTop: brightenColor(baseColor, 0.12),
        backdropBottom: brightenColor(baseColor, 0.02),
        glowLeft: "#ffffff",
        glowRight: "#dce8fb",
        cellColor: withAlpha("#8ea1bc", 0.72),
      };
  }
}

function getAtomIllustrationProfile(element, overrides = null) {
  const baseColor = overrides?.color || state.elementColors[element] || getDefaultColor(element);
  const style = buildStyle(baseColor, overrides || {});
  return {
    element,
    baseColor,
    sphere: style.sphere
      ? {
          color: style.sphere.color || baseColor,
          scale: Number(style.sphere.scale || 0),
          opacity: Number(style.sphere.opacity ?? 1),
        }
      : null,
    stick: style.stick
      ? {
          color: style.stick.color || baseColor,
          radius: Number(style.stick.radius || 0),
          opacity: Number(style.stick.opacity ?? 1),
        }
      : null,
    line: style.line
      ? {
          color: style.line.color || baseColor,
          opacity: Number(style.line.opacity ?? 1),
        }
      : null,
  };
}

function extractRenderableBaseAtoms() {
  if (!state.baseModel) return [];
  const sourceAtoms = state.baseModel.selectedAtoms({});
  return sourceAtoms
    .map((atom, index) => ({
      rawIndex: atom.index ?? index,
      element: normalizeElement(atom.elem || atom.atom),
      x: Number(atom.x || 0),
      y: Number(atom.y || 0),
      z: Number(atom.z || 0),
      bonds: Array.isArray(atom.bonds) ? [...atom.bonds] : [],
      bondOrder: Array.isArray(atom.bondOrder) ? [...atom.bondOrder] : [],
    }))
    .filter((atom) => atom.element && !state.hiddenAtomIndices.has(atom.rawIndex) && (controls.showHydrogens.checked || atom.element !== "H"))
    .map((atom) => ({
      ...atom,
      selected: state.pickedAtomIndices.has(atom.rawIndex),
      overrideAppearance: state.atomAppearanceOverrides.get(atom.rawIndex) || null,
    }));
}

function extractRenderableBaseBonds(baseAtoms) {
  const indexLookup = new Map(baseAtoms.map((atom, index) => [atom.rawIndex, index]));
  const seen = new Set();
  const bonds = [];

  baseAtoms.forEach((atom, atomIndex) => {
    atom.bonds.forEach((ref, bondIndex) => {
      const otherIndex = indexLookup.get(ref);
      if (otherIndex === undefined || otherIndex === atomIndex) return;

      const key = atomIndex < otherIndex ? `${atomIndex}-${otherIndex}` : `${otherIndex}-${atomIndex}`;
      if (seen.has(key)) return;
      seen.add(key);

      bonds.push({
        a: atomIndex,
        b: otherIndex,
        order: Number(atom.bondOrder[bondIndex] || 1),
      });
    });
  });

  return bonds;
}

function fractToCartesian(fract, cell) {
  const [aVector, bVector, cVector] = cell.vectors;
  return addVectors(
    addVectors(scaleVector(aVector, fract[0]), scaleVector(bVector, fract[1])),
    scaleVector(cVector, fract[2]),
  );
}

function buildUnitCellGeometry(cell, repeatA, repeatB, repeatC) {
  const cornerFracts = [
    [0, 0, 0],
    [repeatA, 0, 0],
    [repeatA, repeatB, 0],
    [0, repeatB, 0],
    [0, 0, repeatC],
    [repeatA, 0, repeatC],
    [repeatA, repeatB, repeatC],
    [0, repeatB, repeatC],
  ];
  const corners = cornerFracts.map((fract) => fractToCartesian(fract, cell));
  const edgePairs = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]];
  const edges = edgePairs.map(([start, end]) => ({ start: corners[start], end: corners[end] }));
  const axes = [
    { label: "a", color: "#ff6b6b", start: corners[0], end: fractToCartesian([1, 0, 0], cell) },
    { label: "b", color: "#57c878", start: corners[0], end: fractToCartesian([0, 1, 0], cell) },
    { label: "c", color: "#5498ff", start: corners[0], end: fractToCartesian([0, 0, 1], cell) },
  ];
  return { edges, axes };
}

function buildReplicatedRenderableStructure() {
  const baseAtoms = extractRenderableBaseAtoms();
  if (!baseAtoms.length) {
    return { atoms: [], bonds: [], unitCell: null };
  }

  const baseBonds = extractRenderableBaseBonds(baseAtoms);
  const cell = state.isCrystal ? state.crystalCell : null;
  const showingStructuralUnit = showingCifStructuralUnit();
  const repeatA = cell ? (showingStructuralUnit ? 1 : Math.max(1, Number(controls.supercellA.value) || 1)) : 1;
  const repeatB = cell ? (showingStructuralUnit ? 1 : Math.max(1, Number(controls.supercellB.value) || 1)) : 1;
  const repeatC = cell ? (showingStructuralUnit ? 1 : Math.max(1, Number(controls.supercellC.value) || 1)) : 1;
  const atoms = [];
  const bonds = [];

  for (let ia = 0; ia < repeatA; ia += 1) {
    for (let ib = 0; ib < repeatB; ib += 1) {
      for (let ic = 0; ic < repeatC; ic += 1) {
        const offset = cell
          ? fractToCartesian([ia, ib, ic], cell)
          : { x: 0, y: 0, z: 0 };
        const atomIndexMap = new Map();

        baseAtoms.forEach((atom, baseIndex) => {
          const renderIndex = atoms.length;
          atomIndexMap.set(baseIndex, renderIndex);
          atoms.push({
            renderIndex,
            rawIndex: atom.rawIndex,
            element: atom.element,
            x: atom.x + offset.x,
            y: atom.y + offset.y,
            z: atom.z + offset.z,
            baseColor: state.elementColors[atom.element] || getDefaultColor(atom.element),
            selected: atom.selected,
            overrideAppearance: atom.overrideAppearance,
          });
        });

        baseBonds.forEach((bond) => {
          bonds.push({
            a: atomIndexMap.get(bond.a),
            b: atomIndexMap.get(bond.b),
            order: bond.order,
          });
        });
      }
    }
  }

  return {
    atoms,
    bonds,
    unitCell: cell && controls.showUnitCell.checked ? buildUnitCellGeometry(cell, repeatA, repeatB, repeatC) : null,
  };
}

function getProjectedPoint(point, viewState, scale, width, height) {
  const transformed = {
    x: point.x + viewState.modelPosition.x,
    y: point.y + viewState.modelPosition.y,
    z: point.z + viewState.modelPosition.z,
  };
  const rotated = rotateVectorByQuaternion(transformed, viewState.quaternion);
  const perspective = controls.projection.value === "perspective"
    ? viewState.distance / Math.max(2.4, viewState.distance - rotated.z)
    : 1;

  return {
    x: width / 2 + rotated.x * scale * perspective,
    y: height / 2 - rotated.y * scale * perspective,
    z: rotated.z,
    perspective,
  };
}

function getBondComponents(order) {
  if (order >= 2.5) return [-1.18, 0, 1.18];
  if (order >= 1.5) return [-0.68, 0.68];
  return [0];
}

function buildMeasureBoxGeometry(box) {
  if (!box) return null;
  if (box.edges && box.labels) {
    return box;
  }
  const corners = [
    { x: box.min.x, y: box.min.y, z: box.min.z },
    { x: box.max.x, y: box.min.y, z: box.min.z },
    { x: box.max.x, y: box.max.y, z: box.min.z },
    { x: box.min.x, y: box.max.y, z: box.min.z },
    { x: box.min.x, y: box.min.y, z: box.max.z },
    { x: box.max.x, y: box.min.y, z: box.max.z },
    { x: box.max.x, y: box.max.y, z: box.max.z },
    { x: box.min.x, y: box.max.y, z: box.max.z },
  ];
  const edgePairs = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]];
  return {
    corners,
    edges: edgePairs.map(([start, end]) => ({ start: corners[start], end: corners[end] })),
    labels: [
      {
        text: `X ${box.dimensions.x.toFixed(2)} Å`,
        point: { x: (box.min.x + box.max.x) / 2, y: box.min.y, z: box.min.z },
      },
      {
        text: `Y ${box.dimensions.y.toFixed(2)} Å`,
        point: { x: box.max.x, y: (box.min.y + box.max.y) / 2, z: box.min.z },
      },
      {
        text: `Z ${box.dimensions.z.toFixed(2)} Å`,
        point: { x: box.min.x, y: box.min.y, z: (box.min.z + box.max.z) / 2 },
      },
    ],
  };
}

function getPoreMeshCopies(mesh) {
  if (!mesh?.vertices?.length) return [];
  const cell = state.crystalCell;
  const showingStructuralUnit = showingCifStructuralUnit();
  const repeatA = cell ? (showingStructuralUnit ? 1 : Math.max(1, Number(controls.supercellA.value) || 1)) : 1;
  const repeatB = cell ? (showingStructuralUnit ? 1 : Math.max(1, Number(controls.supercellB.value) || 1)) : 1;
  const repeatC = cell ? (showingStructuralUnit ? 1 : Math.max(1, Number(controls.supercellC.value) || 1)) : 1;

  const copies = [];
  for (let ia = 0; ia < repeatA; ia += 1) {
    for (let ib = 0; ib < repeatB; ib += 1) {
      for (let ic = 0; ic < repeatC; ic += 1) {
        const offset = cell
          ? fractToCartesian([ia, ib, ic], cell)
          : { x: 0, y: 0, z: 0 };
        copies.push(offset);
      }
    }
  }
  return copies;
}

function projectMeshScene(mesh, viewState, scale, width, height, color, opacity, rig, kind) {
  if (!mesh?.vertices?.length || !mesh?.faces?.length) return null;

  const copies = getPoreMeshCopies(mesh);
  const triangles = [];

  copies.forEach((offset) => {
    const transformedVertices = mesh.vertices.map(([x, y, z]) => {
      const world = { x: x + offset.x, y: y + offset.y, z: z + offset.z };
      const transformed = {
        x: world.x + viewState.modelPosition.x,
        y: world.y + viewState.modelPosition.y,
        z: world.z + viewState.modelPosition.z,
      };
      const rotated = rotateVectorByQuaternion(transformed, viewState.quaternion);
      const perspective = controls.projection.value === "perspective"
        ? viewState.distance / Math.max(2.4, viewState.distance - rotated.z)
        : 1;
      return {
        world,
        rotated,
        perspective,
        x: width / 2 + rotated.x * scale * perspective,
        y: height / 2 - rotated.y * scale * perspective,
        z: rotated.z,
      };
    });

    mesh.faces.forEach((face, faceIndex) => {
      const a = transformedVertices[face[0]];
      const b = transformedVertices[face[1]];
      const c = transformedVertices[face[2]];
      if (!a || !b || !c) return;

      const ab = {
        x: b.rotated.x - a.rotated.x,
        y: b.rotated.y - a.rotated.y,
        z: b.rotated.z - a.rotated.z,
      };
      const ac = {
        x: c.rotated.x - a.rotated.x,
        y: c.rotated.y - a.rotated.y,
        z: c.rotated.z - a.rotated.z,
      };
      const normal = normalizeSafe(crossVectors(ab, ac));
      const light = Math.max(0, dotVectors(normal, rig.lightVector));
      const shade = rig.ambient + light * 0.64;
      const faceColor = state.devPore.colorMode === "solid"
        ? color
        : (mesh.faceColors?.[faceIndex] || color);
      const fill = mixColors(deepenColor(faceColor, 0.12), brightenColor(faceColor, 0.18), Math.min(1, shade));

      triangles.push({
        points: [a, b, c],
        depth: (a.z + b.z + c.z) / 3,
        fill,
        opacity,
        kind,
      });
    });
  });

  return { triangles: triangles.sort((left, right) => left.depth - right.depth) };
}

function buildIllustrationScene() {
  const structure = buildReplicatedRenderableStructure();
  if (!structure.atoms.length) {
    throw new Error("当前没有可渲染的结构。");
  }

  const width = $("viewer").clientWidth || 1200;
  const height = $("viewer").clientHeight || 860;
  const rig = getIllustrationLightRig();
  const viewState = getCurrentViewState();
  const scale = Math.min(width, height) * 0.84 / viewState.distance;

  const projectedAtomsRaw = structure.atoms.map((atom) => {
    const projected = getProjectedPoint(atom, viewState, scale, width, height);
    const visual = getAtomIllustrationProfile(atom.element, atom.overrideAppearance);
    const radius = visual.sphere
      ? Math.max(2, getCovalentRadius(atom.element) * visual.sphere.scale * scale * projected.perspective)
      : 0;
    return {
      ...atom,
      ...projected,
      radius,
      visual,
    };
  });

  const atomLookup = new Map(projectedAtomsRaw.map((atom) => [atom.renderIndex, atom]));
  const projectedBonds = structure.bonds
    .map((bond, index) => {
      const atomA = atomLookup.get(bond.a);
      const atomB = atomLookup.get(bond.b);
      if (!atomA || !atomB) return null;

      const dx = atomB.x - atomA.x;
      const dy = atomB.y - atomA.y;
      const length = Math.hypot(dx, dy) || 1;
      const normal = { x: -dy / length, y: dx / length };
      const stickA = atomA.visual.stick;
      const stickB = atomB.visual.stick;
      const hasCylinder = Boolean(stickA || stickB);
      const hasLine = Boolean(atomA.visual.line || atomB.visual.line);
      if (!hasCylinder && !hasLine) return null;
      const widthPx = hasCylinder
        ? Math.max(1.35, ((stickA?.radius || stickB?.radius || Number(controls.bondRadius.value)) * scale) * ((atomA.perspective + atomB.perspective) / 2))
        : Math.max(1.1, Number(controls.bondRadius.value) * scale * 0.55);

      return {
        id: index,
        a: atomA,
        b: atomB,
        order: bond.order,
        mode: hasCylinder ? "cylinder" : "line",
        width: widthPx,
        depth: (atomA.z + atomB.z) / 2,
        normal,
        components: getBondComponents(bond.order),
      };
    })
    .filter(Boolean)
    .sort((left, right) => left.depth - right.depth);

  const projectedUnitCell = structure.unitCell
    ? {
        edges: structure.unitCell.edges
          .map((edge) => ({
            start: getProjectedPoint(edge.start, viewState, scale, width, height),
            end: getProjectedPoint(edge.end, viewState, scale, width, height),
          }))
          .sort((left, right) => ((left.start.z + left.end.z) / 2) - ((right.start.z + right.end.z) / 2)),
        axes: structure.unitCell.axes
          .map((axis) => ({
            label: axis.label,
            color: axis.color,
            start: getProjectedPoint(axis.start, viewState, scale, width, height),
            end: getProjectedPoint(axis.end, viewState, scale, width, height),
          }))
          .sort((left, right) => ((left.start.z + left.end.z) / 2) - ((right.start.z + right.end.z) / 2)),
      }
    : null;

  const projectedMeasureBox = state.devBoundingBox
    ? (() => {
        const geometry = buildMeasureBoxGeometry(state.devBoundingBox);
        return {
          edges: geometry.edges.map((edge) => ({
            start: getProjectedPoint(edge.start, viewState, scale, width, height),
            end: getProjectedPoint(edge.end, viewState, scale, width, height),
          })),
          labels: geometry.labels.map((label) => ({
            text: label.text,
            point: getProjectedPoint(label.point, viewState, scale, width, height),
          })),
        };
      })()
    : null;

  const projectedPoreMeshes = [
    canGeneratePoreSurface()
      ? projectMeshScene(
          state.devPore.mesh,
          viewState,
          scale,
          width,
          height,
          state.devPore.solidColor,
          state.devPore.opacity,
          rig,
          "pore",
        )
      : null,
  ].filter(Boolean);

  state.renderAtomCount = projectedAtomsRaw.length;

  return {
    width,
    height,
    rig,
    atoms: [...projectedAtomsRaw].sort((left, right) => left.z - right.z),
    bonds: projectedBonds,
    unitCell: projectedUnitCell,
    measureBox: projectedMeasureBox,
    poreMeshes: projectedPoreMeshes,
  };
}

function drawIllustrationBackground(ctx, scene) {
  const gradient = ctx.createLinearGradient(0, 0, 0, scene.height);
  gradient.addColorStop(0, scene.rig.backdropTop);
  gradient.addColorStop(1, scene.rig.backdropBottom);
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, scene.width, scene.height);

  const leftGlow = ctx.createRadialGradient(scene.width * 0.18, scene.height * 0.16, 0, scene.width * 0.18, scene.height * 0.16, scene.width * 0.42);
  leftGlow.addColorStop(0, withAlpha(scene.rig.glowLeft, 0.52));
  leftGlow.addColorStop(1, withAlpha(scene.rig.glowLeft, 0));
  ctx.fillStyle = leftGlow;
  ctx.fillRect(0, 0, scene.width, scene.height);

  const rightGlow = ctx.createRadialGradient(scene.width * 0.84, scene.height * 0.12, 0, scene.width * 0.84, scene.height * 0.12, scene.width * 0.34);
  rightGlow.addColorStop(0, withAlpha(scene.rig.glowRight, 0.42));
  rightGlow.addColorStop(1, withAlpha(scene.rig.glowRight, 0));
  ctx.fillStyle = rightGlow;
  ctx.fillRect(0, 0, scene.width, scene.height);
}

function drawUnitCellCanvas(ctx, scene) {
  if (!scene.unitCell) return;

  ctx.save();
  ctx.setLineDash([8, 6]);
  ctx.lineCap = "round";
  ctx.strokeStyle = scene.rig.cellColor;
  ctx.lineWidth = 1.35;
  scene.unitCell.edges.forEach((edge) => {
    ctx.beginPath();
    ctx.moveTo(edge.start.x, edge.start.y);
    ctx.lineTo(edge.end.x, edge.end.y);
    ctx.stroke();
  });
  ctx.restore();

  ctx.save();
  ctx.font = '600 14px "Instrument Sans", sans-serif';
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  scene.unitCell.axes.forEach((axis) => {
    ctx.strokeStyle = axis.color;
    ctx.lineWidth = 1.9;
    ctx.beginPath();
    ctx.moveTo(axis.start.x, axis.start.y);
    ctx.lineTo(axis.end.x, axis.end.y);
    ctx.stroke();
    ctx.fillStyle = axis.color;
    ctx.fillText(axis.label, axis.end.x, axis.end.y);
  });
  ctx.restore();
}

function drawMeasureBoxCanvas(ctx, scene) {
  if (!scene.measureBox) return;

  ctx.save();
  ctx.setLineDash([6, 5]);
  ctx.strokeStyle = withAlpha("#ffb347", 0.88);
  ctx.lineWidth = 1.5;
  scene.measureBox.edges.forEach((edge) => {
    ctx.beginPath();
    ctx.moveTo(edge.start.x, edge.start.y);
    ctx.lineTo(edge.end.x, edge.end.y);
    ctx.stroke();
  });
  ctx.restore();

  ctx.save();
  ctx.font = '600 13px "SF Pro Display", sans-serif';
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  scene.measureBox.labels.forEach((label) => {
    const paddingX = 8;
    const boxHeight = 24;
    const metrics = ctx.measureText(label.text);
    const boxWidth = metrics.width + paddingX * 2;
    ctx.fillStyle = "rgba(255,255,255,0.86)";
    ctx.strokeStyle = "rgba(255,179,71,0.72)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(label.point.x - boxWidth / 2, label.point.y - boxHeight / 2, boxWidth, boxHeight, 12);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#825114";
    ctx.fillText(label.text, label.point.x, label.point.y + 0.5);
  });
  ctx.restore();
}

function drawPoreMeshesCanvas(ctx, scene) {
  if (!scene.poreMeshes?.length) return;
  const triangles = scene.poreMeshes.flatMap((mesh) => mesh.triangles).sort((left, right) => left.depth - right.depth);
  triangles.forEach((triangle) => {
    ctx.save();
    ctx.globalAlpha = triangle.opacity;
    ctx.fillStyle = triangle.fill;
    ctx.beginPath();
    ctx.moveTo(triangle.points[0].x, triangle.points[0].y);
    ctx.lineTo(triangle.points[1].x, triangle.points[1].y);
    ctx.lineTo(triangle.points[2].x, triangle.points[2].y);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  });
}

function drawBondCanvas(ctx, bond, rig) {
  const softness = rig.softness;
  const edgeRatio = Math.min(0.38, 0.2 + softness * 0.09);
  const width = bond.mode === "cylinder" ? bond.width : Math.max(1.1, bond.width * 0.8);

  bond.components.forEach((componentOffset) => {
    const offsetX = bond.normal.x * componentOffset * width * 0.9;
    const offsetY = bond.normal.y * componentOffset * width * 0.9;
    const startX = bond.a.x + offsetX;
    const startY = bond.a.y + offsetY;
    const endX = bond.b.x + offsetX;
    const endY = bond.b.y + offsetY;

    const gradient = bond.mode === "cylinder"
      ? ctx.createLinearGradient(
          (startX + endX) / 2 - bond.normal.x * width,
          (startY + endY) / 2 - bond.normal.y * width,
          (startX + endX) / 2 + bond.normal.x * width,
          (startY + endY) / 2 + bond.normal.y * width,
        )
      : ctx.createLinearGradient(startX, startY, endX, endY);

    const edgeA = deepenColor(bond.a.visual.stick?.color || bond.a.visual.baseColor, 0.08 + rig.shadowDepth);
    const edgeB = deepenColor(bond.b.visual.stick?.color || bond.b.visual.baseColor, 0.08 + rig.shadowDepth);
    const coreA = brightenColor(bond.a.visual.stick?.color || bond.a.visual.baseColor, 0.06 + softness * 0.06);
    const coreB = brightenColor(bond.b.visual.stick?.color || bond.b.visual.baseColor, 0.06 + softness * 0.06);

    if (bond.mode === "cylinder") {
      gradient.addColorStop(0, edgeA);
      gradient.addColorStop(edgeRatio, coreA);
      gradient.addColorStop(0.5, brightenColor(mixColors(coreA, coreB, 0.5), 0.18));
      gradient.addColorStop(1 - edgeRatio, coreB);
      gradient.addColorStop(1, edgeB);
    } else {
      gradient.addColorStop(0, coreA);
      gradient.addColorStop(1, coreB);
    }

    ctx.save();
    ctx.globalAlpha = bond.mode === "cylinder"
      ? Math.min(1, ((bond.a.visual.stick?.opacity || 0.94) + (bond.b.visual.stick?.opacity || 0.94)) / 2)
      : Math.min(1, ((bond.a.visual.line?.opacity || 0.94) + (bond.b.visual.line?.opacity || 0.94)) / 2);
    ctx.strokeStyle = gradient;
    ctx.lineCap = "round";
    ctx.lineWidth = width * (bond.components.length > 1 ? 0.84 : 1);
    ctx.beginPath();
    ctx.moveTo(startX, startY);
    ctx.lineTo(endX, endY);
    ctx.stroke();
    ctx.restore();
  });
}

function drawAtomCanvas(ctx, atom, rig) {
  if (!atom.visual.sphere || atom.radius <= 0) return;

  const light = rig.lightVector;
  const highlightX = atom.x - light.x * atom.radius * 0.42;
  const highlightY = atom.y - light.y * atom.radius * 0.42;
  const highlightRadius = atom.radius * Math.max(0.12, 0.2 + rig.softness * 0.05);
  const gradient = ctx.createRadialGradient(highlightX, highlightY, highlightRadius, atom.x, atom.y, atom.radius * 1.04);
  const highlight = brightenColor(atom.visual.sphere.color, 0.3 + rig.softness * 0.08);
  const midtone = mixColors(atom.visual.sphere.color, deepenColor(atom.visual.sphere.color, 0.05 + rig.shadowDepth * 0.3), 0.24);
  const edge = deepenColor(atom.visual.sphere.color, 0.12 + rig.shadowDepth);

  gradient.addColorStop(0, highlight);
  gradient.addColorStop(0.42, midtone);
  gradient.addColorStop(1, edge);

  ctx.save();
  ctx.globalAlpha = atom.visual.sphere.opacity;
  ctx.fillStyle = gradient;
  ctx.beginPath();
  ctx.arc(atom.x, atom.y, atom.radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.lineWidth = Math.max(0.8, atom.radius * 0.08);
  ctx.strokeStyle = withAlpha(brightenColor(edge, 0.08), 0.82);
  ctx.stroke();

  if (atom.selected) {
    ctx.lineWidth = Math.max(1.8, atom.radius * 0.14);
    ctx.strokeStyle = withAlpha(brightenColor(atom.overrideAppearance?.color || state.selectionAppearance.color, 0.08), 0.94);
    ctx.beginPath();
    ctx.arc(atom.x, atom.y, atom.radius + Math.max(3, atom.radius * 0.18), 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();
}

function resizeIllustrationCanvas(canvas, width, height) {
  const dpr = Math.max(1, window.devicePixelRatio || 1);
  const targetWidth = Math.round(width * dpr);
  const targetHeight = Math.round(height * dpr);

  if (canvas.width !== targetWidth || canvas.height !== targetHeight) {
    canvas.width = targetWidth;
    canvas.height = targetHeight;
  }

  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
}

function renderIllustrationCanvas(force = false) {
  const canvas = $("illustrationCanvas");
  if (!canvas || !state.baseModel) return;

  try {
    const scene = buildIllustrationScene();
    const nextSignature = `${state.sceneVersion}|${scene.width}|${scene.height}|${controls.stylePreset.value}|${controls.materialPreset.value}|${controls.backgroundColor.value}|${controls.projection.value}|${controls.showHydrogens.checked}|${controls.showUnitCell.checked}|${controls.supercellA.value}|${controls.supercellB.value}|${controls.supercellC.value}|${controls.lightingPreset.value}|${controls.aoStrength.value}|${controls.aoRadius.value}|${state.selectedDisorderMode}|${[...state.pickedAtomIndices].join(",")}|${[...state.hiddenAtomIndices].join(",")}|${JSON.stringify(state.selectionAppearance)}|${serializeAppearanceOverrides()}|${JSON.stringify(viewer?.getView?.() || [])}`;
    if (!force && nextSignature === state.illustrationSignature) return;

    resizeIllustrationCanvas(canvas, scene.width, scene.height);
    const ctx = canvas.getContext("2d");
    const dpr = Math.max(1, window.devicePixelRatio || 1);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, scene.width, scene.height);

    drawIllustrationBackground(ctx, scene);
    drawPoreMeshesCanvas(ctx, scene);
    drawUnitCellCanvas(ctx, scene);
    drawMeasureBoxCanvas(ctx, scene);
    scene.bonds.forEach((bond) => drawBondCanvas(ctx, bond, scene.rig));
    scene.atoms.forEach((atom) => drawAtomCanvas(ctx, atom, scene.rig));

    state.illustrationSignature = nextSignature;
    updateInfo();
  } catch (error) {
    console.error(error);
  }
}

function buildSvgMarkup() {
  const scene = buildIllustrationScene();
  const defs = [];
  const unitCellNodes = [];
  const poreNodes = [];
  const measureNodes = [];
  const bondNodes = [];
  const atomNodes = [];
  const svgNumber = (value) => Number(value).toFixed(2);

  defs.push(`
    <linearGradient id="bg-linear" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="${scene.rig.backdropTop}"/>
      <stop offset="100%" stop-color="${scene.rig.backdropBottom}"/>
    </linearGradient>
    <radialGradient id="bg-glow-left" cx="18%" cy="16%" r="42%">
      <stop offset="0%" stop-color="${withAlpha(scene.rig.glowLeft, 0.52)}"/>
      <stop offset="100%" stop-color="${withAlpha(scene.rig.glowLeft, 0)}"/>
    </radialGradient>
    <radialGradient id="bg-glow-right" cx="84%" cy="12%" r="34%">
      <stop offset="0%" stop-color="${withAlpha(scene.rig.glowRight, 0.42)}"/>
      <stop offset="100%" stop-color="${withAlpha(scene.rig.glowRight, 0)}"/>
    </radialGradient>
  `);

  if (scene.unitCell) {
    scene.unitCell.edges.forEach((edge, index) => {
      unitCellNodes.push(`
        <line
          x1="${svgNumber(edge.start.x)}"
          y1="${svgNumber(edge.start.y)}"
          x2="${svgNumber(edge.end.x)}"
          y2="${svgNumber(edge.end.y)}"
          stroke="${scene.rig.cellColor}"
          stroke-width="1.35"
          stroke-dasharray="8 6"
          stroke-linecap="round"
        />
      `);
    });

    scene.unitCell.axes.forEach((axis) => {
      unitCellNodes.push(`
        <line
          x1="${svgNumber(axis.start.x)}"
          y1="${svgNumber(axis.start.y)}"
          x2="${svgNumber(axis.end.x)}"
          y2="${svgNumber(axis.end.y)}"
          stroke="${axis.color}"
          stroke-width="1.9"
          stroke-linecap="round"
        />
        <text
          x="${svgNumber(axis.end.x)}"
          y="${svgNumber(axis.end.y)}"
          fill="${axis.color}"
          font-family="Instrument Sans, Helvetica Neue, sans-serif"
          font-size="14"
          font-weight="600"
          text-anchor="middle"
          dominant-baseline="middle"
        >${axis.label}</text>
      `);
    });
  }

  if (scene.poreMeshes?.length) {
    scene.poreMeshes
      .flatMap((mesh) => mesh.triangles)
      .sort((left, right) => left.depth - right.depth)
      .forEach((triangle) => {
        poreNodes.push(`
          <polygon
            points="${triangle.points.map((point) => `${svgNumber(point.x)},${svgNumber(point.y)}`).join(" ")}"
            fill="${triangle.fill}"
            opacity="${svgNumber(triangle.opacity)}"
          />
        `);
      });
  }

  if (scene.measureBox) {
    scene.measureBox.edges.forEach((edge) => {
      measureNodes.push(`
        <line
          x1="${svgNumber(edge.start.x)}"
          y1="${svgNumber(edge.start.y)}"
          x2="${svgNumber(edge.end.x)}"
          y2="${svgNumber(edge.end.y)}"
          stroke="${withAlpha("#ffb347", 0.88)}"
          stroke-width="1.5"
          stroke-dasharray="6 5"
          stroke-linecap="round"
        />
      `);
    });

    scene.measureBox.labels.forEach((label, index) => {
      const width = Math.max(74, label.text.length * 8.2 + 16);
      const height = 24;
      const x = label.point.x - width / 2;
      const y = label.point.y - height / 2;
      measureNodes.push(`
        <rect
          x="${svgNumber(x)}"
          y="${svgNumber(y)}"
          width="${svgNumber(width)}"
          height="${svgNumber(height)}"
          rx="12"
          fill="rgba(255,255,255,0.86)"
          stroke="rgba(255,179,71,0.72)"
          stroke-width="1"
        />
        <text
          x="${svgNumber(label.point.x)}"
          y="${svgNumber(label.point.y)}"
          fill="#825114"
          font-family="SF Pro Display, Helvetica Neue, sans-serif"
          font-size="13"
          font-weight="600"
          text-anchor="middle"
          dominant-baseline="middle"
        >${label.text}</text>
      `);
    });
  }

  scene.bonds.forEach((bond) => {
    const width = bond.mode === "cylinder" ? bond.width : Math.max(1.1, bond.width * 0.8);
    const edgeRatio = Math.min(0.38, 0.2 + scene.rig.softness * 0.09);

    bond.components.forEach((componentOffset, componentIndex) => {
      const offsetX = bond.normal.x * componentOffset * width * 0.9;
      const offsetY = bond.normal.y * componentOffset * width * 0.9;
      const startX = bond.a.x + offsetX;
      const startY = bond.a.y + offsetY;
      const endX = bond.b.x + offsetX;
      const endY = bond.b.y + offsetY;
      const gradientId = `bond-grad-${bond.id}-${componentIndex}`;
      const edgeA = deepenColor(bond.a.visual.stick?.color || bond.a.visual.baseColor, 0.08 + scene.rig.shadowDepth);
      const edgeB = deepenColor(bond.b.visual.stick?.color || bond.b.visual.baseColor, 0.08 + scene.rig.shadowDepth);
      const coreA = brightenColor(bond.a.visual.stick?.color || bond.a.visual.baseColor, 0.06 + scene.rig.softness * 0.06);
      const coreB = brightenColor(bond.b.visual.stick?.color || bond.b.visual.baseColor, 0.06 + scene.rig.softness * 0.06);

      defs.push(bond.mode === "cylinder"
        ? `
          <linearGradient
            id="${gradientId}"
            gradientUnits="userSpaceOnUse"
            x1="${svgNumber((startX + endX) / 2 - bond.normal.x * width)}"
            y1="${svgNumber((startY + endY) / 2 - bond.normal.y * width)}"
            x2="${svgNumber((startX + endX) / 2 + bond.normal.x * width)}"
            y2="${svgNumber((startY + endY) / 2 + bond.normal.y * width)}"
          >
            <stop offset="0%" stop-color="${edgeA}"/>
            <stop offset="${svgNumber(edgeRatio * 100)}%" stop-color="${coreA}"/>
            <stop offset="50%" stop-color="${brightenColor(mixColors(coreA, coreB, 0.5), 0.18)}"/>
            <stop offset="${svgNumber((1 - edgeRatio) * 100)}%" stop-color="${coreB}"/>
            <stop offset="100%" stop-color="${edgeB}"/>
          </linearGradient>
        `
        : `
          <linearGradient
            id="${gradientId}"
            gradientUnits="userSpaceOnUse"
            x1="${svgNumber(startX)}"
            y1="${svgNumber(startY)}"
            x2="${svgNumber(endX)}"
            y2="${svgNumber(endY)}"
          >
            <stop offset="0%" stop-color="${coreA}"/>
            <stop offset="100%" stop-color="${coreB}"/>
          </linearGradient>
        `);

      bondNodes.push(`
        <line
          x1="${svgNumber(startX)}"
          y1="${svgNumber(startY)}"
          x2="${svgNumber(endX)}"
          y2="${svgNumber(endY)}"
          stroke="url(#${gradientId})"
          stroke-width="${svgNumber(width * (bond.components.length > 1 ? 0.84 : 1))}"
          stroke-linecap="round"
          opacity="${svgNumber(bond.mode === "cylinder"
            ? Math.min(1, ((bond.a.visual.stick?.opacity || 0.94) + (bond.b.visual.stick?.opacity || 0.94)) / 2)
            : Math.min(1, ((bond.a.visual.line?.opacity || 0.94) + (bond.b.visual.line?.opacity || 0.94)) / 2))}"
        />
      `);
    });
  });

  scene.atoms.forEach((atom, index) => {
    if (!atom.visual.sphere || atom.radius <= 0) return;

    const light = scene.rig.lightVector;
    const highlightX = atom.x - light.x * atom.radius * 0.42;
    const highlightY = atom.y - light.y * atom.radius * 0.42;
    const highlightRadius = atom.radius * Math.max(0.12, 0.2 + scene.rig.softness * 0.05);
    const gradientId = `atom-grad-${index}`;

    defs.push(`
      <radialGradient
        id="${gradientId}"
        gradientUnits="userSpaceOnUse"
        cx="${svgNumber(highlightX)}"
        cy="${svgNumber(highlightY)}"
        r="${svgNumber(atom.radius * 1.04)}"
        fx="${svgNumber(highlightX)}"
        fy="${svgNumber(highlightY)}"
      >
        <stop offset="0%" stop-color="${brightenColor(atom.visual.sphere.color, 0.3 + scene.rig.softness * 0.08)}"/>
        <stop offset="42%" stop-color="${mixColors(atom.visual.sphere.color, deepenColor(atom.visual.sphere.color, 0.05 + scene.rig.shadowDepth * 0.3), 0.24)}"/>
        <stop offset="100%" stop-color="${deepenColor(atom.visual.sphere.color, 0.12 + scene.rig.shadowDepth)}"/>
      </radialGradient>
    `);

    atomNodes.push(`
      <circle
        cx="${svgNumber(atom.x)}"
        cy="${svgNumber(atom.y)}"
        r="${svgNumber(atom.radius)}"
        fill="url(#${gradientId})"
        stroke="${withAlpha(brightenColor(deepenColor(atom.visual.sphere.color, 0.12 + scene.rig.shadowDepth), 0.08), 0.82)}"
        stroke-width="${svgNumber(Math.max(0.8, atom.radius * 0.08))}"
        opacity="${svgNumber(atom.visual.sphere.opacity)}"
      />
      ${atom.selected ? `
        <circle
          cx="${svgNumber(atom.x)}"
          cy="${svgNumber(atom.y)}"
          r="${svgNumber(atom.radius + Math.max(3, atom.radius * 0.18))}"
          fill="none"
          stroke="${withAlpha(brightenColor(atom.overrideAppearance?.color || state.selectionAppearance.color, 0.08), 0.94)}"
          stroke-width="${svgNumber(Math.max(1.8, atom.radius * 0.14))}"
        />
      ` : ""}
    `);
  });

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${scene.width}" height="${scene.height}" viewBox="0 0 ${scene.width} ${scene.height}">
  <defs>
    ${defs.join("\n")}
  </defs>
  <rect width="100%" height="100%" fill="url(#bg-linear)"/>
  <rect width="100%" height="100%" fill="url(#bg-glow-left)"/>
  <rect width="100%" height="100%" fill="url(#bg-glow-right)"/>
  ${poreNodes.join("\n")}
  ${unitCellNodes.join("\n")}
  ${measureNodes.join("\n")}
  ${bondNodes.join("\n")}
  ${atomNodes.join("\n")}
</svg>`;
}

function downloadSvg() {
  try {
    const markup = buildSvgMarkup();
    const blob = new Blob([markup], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${state.fileName.replace(/\.[^.]+$/, "")}.svg`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setStatus("SVG 已导出");
  } catch (error) {
    console.error(error);
    setStatus(`SVG 导出失败：${error.message}`);
  }
}

function startIllustrationLoop() {
  const tick = () => {
    if (state.baseModel) {
      renderIllustrationCanvas();
    }
    window.requestAnimationFrame(tick);
  };

  window.requestAnimationFrame(tick);
}

function getOptimizationApiCandidates() {
  return getBackendBaseCandidates().map((baseUrl) => `${baseUrl}/api/optimize`);
}

function getExportAtoms() {
  if (!state.baseModel) return [];
  return state.baseModel.selectedAtoms({})
    .filter((atom) => Number(atom.index ?? -1) < state.sourceAtomCount)
    .filter((atom) => !state.hiddenAtomIndices.has(Number(atom.index ?? -1)))
    .sort((left, right) => (left.index ?? 0) - (right.index ?? 0));
}

function formatStructureNumber(value, digits = 8) {
  const number = Number(value || 0);
  if (!Number.isFinite(number)) return "0";
  return number.toFixed(digits).replace(/\.?0+$/, "");
}

function invert3x3(matrix) {
  const [a, b, c] = matrix;
  const m00 = a.x; const m01 = b.x; const m02 = c.x;
  const m10 = a.y; const m11 = b.y; const m12 = c.y;
  const m20 = a.z; const m21 = b.z; const m22 = c.z;
  const det = (
    m00 * (m11 * m22 - m12 * m21)
    - m01 * (m10 * m22 - m12 * m20)
    + m02 * (m10 * m21 - m11 * m20)
  );
  if (Math.abs(det) < 1e-10) return null;
  const invDet = 1 / det;
  return [
    [(m11 * m22 - m12 * m21) * invDet, (m02 * m21 - m01 * m22) * invDet, (m01 * m12 - m02 * m11) * invDet],
    [(m12 * m20 - m10 * m22) * invDet, (m00 * m22 - m02 * m20) * invDet, (m02 * m10 - m00 * m12) * invDet],
    [(m10 * m21 - m11 * m20) * invDet, (m01 * m20 - m00 * m21) * invDet, (m00 * m11 - m01 * m10) * invDet],
  ];
}

function cartesianToFractional(atom, cell) {
  const inverse = cell?.vectors ? invert3x3(cell.vectors) : null;
  if (!inverse) return null;
  return {
    x: inverse[0][0] * atom.x + inverse[0][1] * atom.y + inverse[0][2] * atom.z,
    y: inverse[1][0] * atom.x + inverse[1][1] * atom.y + inverse[1][2] * atom.z,
    z: inverse[2][0] * atom.x + inverse[2][1] * atom.y + inverse[2][2] * atom.z,
  };
}

function buildCurrentXyzText() {
  const atoms = getExportAtoms();
  if (!atoms.length) throw new Error("当前没有可保存的原子。");
  const lines = [
    String(atoms.length),
    `${state.fileName || "MatGen structure"} - exported from MatGen`,
  ];
  atoms.forEach((atom) => {
    const element = normalizeElement(atom.elem || atom.atom) || "X";
    lines.push([
      element,
      formatStructureNumber(atom.x, 8),
      formatStructureNumber(atom.y, 8),
      formatStructureNumber(atom.z, 8),
    ].join(" "));
  });
  return lines.join("\n");
}

function buildCurrentCifText() {
  const atoms = getExportAtoms();
  if (!atoms.length) throw new Error("当前没有可保存的原子。");
  if (!state.crystalCell) return buildCurrentXyzText();

  const safeName = (state.fileName || "genmat_structure")
    .replace(/\.[^.]+$/, "")
    .replace(/[^A-Za-z0-9_]+/g, "_")
    .replace(/^_+|_+$/g, "") || "genmat_structure";
  const lines = [
    `data_${safeName}`,
    "_symmetry_space_group_name_H-M 'P 1'",
    "_cell_length_a " + formatStructureNumber(state.crystalCell.a, 6),
    "_cell_length_b " + formatStructureNumber(state.crystalCell.b, 6),
    "_cell_length_c " + formatStructureNumber(state.crystalCell.c, 6),
    "_cell_angle_alpha " + formatStructureNumber(state.crystalCell.alpha, 6),
    "_cell_angle_beta " + formatStructureNumber(state.crystalCell.beta, 6),
    "_cell_angle_gamma " + formatStructureNumber(state.crystalCell.gamma, 6),
    "",
    "loop_",
    "_space_group_symop_id",
    "_space_group_symop_operation_xyz",
    "1 x,y,z",
    "",
    "loop_",
    "_atom_site_label",
    "_atom_site_type_symbol",
    "_atom_site_fract_x",
    "_atom_site_fract_y",
    "_atom_site_fract_z",
  ];

  const elementCounts = new Map();
  atoms.forEach((atom) => {
    const element = normalizeElement(atom.elem || atom.atom) || "X";
    const count = (elementCounts.get(element) || 0) + 1;
    elementCounts.set(element, count);
    const fractional = cartesianToFractional(atom, state.crystalCell);
    if (!fractional) throw new Error("晶胞矩阵不可逆，无法导出 CIF。");
    lines.push([
      `${element}${count}`,
      element,
      formatStructureNumber(fractional.x, 8),
      formatStructureNumber(fractional.y, 8),
      formatStructureNumber(fractional.z, 8),
    ].join(" "));
  });

  return `${lines.join("\n")}\n`;
}

function buildCurrentStructureText() {
  return state.isCrystal && state.crystalCell ? buildCurrentCifText() : buildCurrentXyzText();
}

async function saveCurrentStructureToMatGen(options = {}) {
  if (state.savingToWorkbench) return null;
  state.savingToWorkbench = true;
  if (controls.saveToWorkbenchButton) controls.saveToWorkbenchButton.disabled = true;

  try {
    await refreshBackendServiceState();
    const content = buildCurrentStructureText();
    const isCif = state.isCrystal && state.crystalCell;
    const filenameBase = (state.fileName || "genmat-structure").replace(/\.[^.]+$/, "");
    const filename = `${filenameBase}.genmat.${isCif ? "cif" : "xyz"}`;
    const body = {
      content,
      filename,
      projectId: state.projectId || "default",
      operation: "genmat_viewer_save",
      summary: state.optimizationSummary || "Viewer edited structure",
    };
    const endpoint = state.structureId
      ? apiPath(`/api/structures/${encodeURIComponent(state.structureId)}/versions`)
      : apiPath("/api/structures/import");
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || `${response.status} ${response.statusText}`);
    }
    const structure = await response.json();
    state.structureId = structure.structureId || state.structureId;
    state.projectId = structure.projectId || state.projectId || "default";
    state.fileName = structure.name || state.fileName;
    notifyWorkbenchStructureSaved(structure);
    if (!options.silent) setStatus(`已保存为工作台结构版本：${structure.name || state.structureId}`);
    return structure;
  } catch (error) {
    console.error(error);
    if (!options.silent) setStatus(`保存到工作台失败：${error.message}`);
    return null;
  } finally {
    state.savingToWorkbench = false;
    if (controls.saveToWorkbenchButton) controls.saveToWorkbenchButton.disabled = false;
  }
}

function padMolInt(value, width = 3) {
  return String(Math.trunc(value)).padStart(width, " ");
}

function formatMolFloat(value) {
  return Number(value || 0).toFixed(4).padStart(10, " ");
}

function molBondType(order) {
  if (order >= 2.5) return 3;
  if (order >= 1.75) return 2;
  if (order >= 1.4) return 4;
  return 1;
}

function buildCurrentMolBlock() {
  if (!state.baseModel || !state.sourceAtomCount) {
    throw new Error("当前没有可导出的分子结构。");
  }

  const allAtoms = state.baseModel.selectedAtoms({});
  const sourceAtoms = allAtoms
    .filter((atom) => Number(atom.index ?? -1) < state.sourceAtomCount)
    .sort((left, right) => (left.index ?? 0) - (right.index ?? 0));

  if (!sourceAtoms.length) {
    throw new Error("当前分子没有可用于优化的原始原子。");
  }

  const atomMap = new Map();
  sourceAtoms.forEach((atom, index) => {
    atomMap.set(atom.index ?? index, index);
  });

  const bonds = [];
  const seen = new Set();

  sourceAtoms.forEach((atom, atomIndex) => {
    const refs = Array.isArray(atom.bonds) ? atom.bonds : [];
    const orders = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];

    refs.forEach((ref, bondIndex) => {
      const otherIndex = atomMap.get(ref);
      if (otherIndex === undefined || otherIndex === atomIndex) return;

      const key = atomIndex < otherIndex ? `${atomIndex}-${otherIndex}` : `${otherIndex}-${atomIndex}`;
      if (seen.has(key)) return;
      seen.add(key);

      bonds.push({
        a: atomIndex,
        b: otherIndex,
        type: molBondType(Number(orders[bondIndex] || 1)),
      });
    });
  });

  const header = [
    state.fileName.replace(/\.[^.]+$/, "").slice(0, 80) || "MatGen structure",
    "  GenMatViewer RDKit",
    "",
  ];
  const counts = `${padMolInt(sourceAtoms.length)}${padMolInt(bonds.length)}  0  0  0  0            999 V2000`;

  const atomLines = sourceAtoms.map((atom) => {
    const element = normalizeElement(atom.elem || atom.atom) || "C";
    return `${formatMolFloat(atom.x)}${formatMolFloat(atom.y)}${formatMolFloat(atom.z)} ${element.padEnd(3, " ")} 0  0  0  0  0  0  0  0  0  0  0  0`;
  });

  const bondLines = bonds.map((bond) => (
    `${padMolInt(bond.a + 1)}${padMolInt(bond.b + 1)}${padMolInt(bond.type)}  0  0  0  0`
  ));

  return [...header, counts, ...atomLines, ...bondLines, "M  END"].join("\n");
}

async function optimizeWithLocalRDKit(atoms, steps) {
  if (state.isCrystal) {
    throw new Error("RDKit 本地优化仅适用于小分子。");
  }
  await refreshBackendServiceState();

  const molblock = buildCurrentMolBlock();
  const payload = {
    molblock,
    method: "AUTO",
    maxIters: Math.max(240, steps * 3),
  };
  const candidates = getOptimizationApiCandidates();
  let lastError = null;

  for (const endpoint of candidates) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 20000);

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const result = await response.json();
      if (!result.ok) {
        throw new Error(result.error || "RDKit 优化失败");
      }

      const coordinates = result.coordinates;
      if (!Array.isArray(coordinates) || coordinates.length !== atoms.length) {
        throw new Error("RDKit 返回的坐标数量不匹配");
      }

      window.clearTimeout(timer);
      return {
        coordinates,
        bondRmsd: 0,
        angleRmsd: 0,
        method: result.method || "RDKit",
        energy: result.energy,
        reembedded: Boolean(result.reembedded),
      };
    } catch (error) {
      window.clearTimeout(timer);
      lastError = error;
    }
  }

  if (state.backendService.status !== "online") {
    throw new Error("当前未连接本地服务。请先启动MatGen 后端，再使用 RDKit 优化。");
  }

  throw lastError || new Error("无法连接本地 RDKit 服务");
}

function extractOptimizationGraph(atoms) {
  const lookup = new Map();
  const edges = [];
  const seen = new Set();

  atoms.forEach((atom, index) => {
    lookup.set(index, index);
    if (atom.index !== undefined) lookup.set(atom.index, index);
    if (atom.serial !== undefined) lookup.set(atom.serial, index);
  });

  atoms.forEach((atom, index) => {
    const bonds = Array.isArray(atom.bonds) ? atom.bonds : [];
    const bondOrders = Array.isArray(atom.bondOrder) ? atom.bondOrder : [];

    bonds.forEach((ref, bondIndex) => {
      const otherIndex = lookup.get(ref);
      if (otherIndex === undefined || otherIndex === index) return;

      const key = index < otherIndex ? `${index}-${otherIndex}` : `${otherIndex}-${index}`;
      if (seen.has(key)) return;

      seen.add(key);
      edges.push({
        a: index,
        b: otherIndex,
        order: Number(bondOrders[bondIndex] || 1),
      });
    });
  });

  return edges;
}

function targetBondLength(elementA, elementB, order) {
  const base = getCovalentRadius(elementA) + getCovalentRadius(elementB);
  if (order >= 2.5) return base * 0.82;
  if (order >= 1.5) return base * 0.9;
  return base;
}

function dotVectors(a, b) {
  return a.x * b.x + a.y * b.y + a.z * b.z;
}

function vectorLength(vector) {
  return Math.hypot(vector.x, vector.y, vector.z);
}

function normalizeSafe(vector) {
  const length = vectorLength(vector);
  if (length < 1e-8) {
    return { x: 0, y: 0, z: 1 };
  }
  return {
    x: vector.x / length,
    y: vector.y / length,
    z: vector.z / length,
  };
}

function cloneCoordinates(atoms) {
  return atoms.map((atom) => ({
    x: Number(atom.x || 0),
    y: Number(atom.y || 0),
    z: Number(atom.z || 0),
    vx: 0,
    vy: 0,
    vz: 0,
    element: normalizeElement(atom.elem || atom.atom),
  }));
}

function buildNeighborEntries(count, edges) {
  const neighborMap = Array.from({ length: count }, () => []);
  const bondedPairs = new Set();

  edges.forEach((edge, edgeIndex) => {
    neighborMap[edge.a].push({ index: edge.b, order: edge.order, edgeIndex });
    neighborMap[edge.b].push({ index: edge.a, order: edge.order, edgeIndex });
    bondedPairs.add(`${edge.a}-${edge.b}`);
    bondedPairs.add(`${edge.b}-${edge.a}`);
  });

  return { neighborMap, bondedPairs };
}

function canonicalizeCycle(cycle) {
  const sequence = [...cycle];
  const reversed = [...cycle].reverse();
  const candidates = [];

  [sequence, reversed].forEach((variant) => {
    for (let i = 0; i < variant.length; i += 1) {
      const rotated = [...variant.slice(i), ...variant.slice(0, i)];
      candidates.push(rotated.join("-"));
    }
  });

  candidates.sort();
  return candidates[0];
}

function findSmallCycles(neighborMap, maxSize = 8) {
  const cycles = [];
  const seen = new Set();

  function dfs(start, current, path, visited) {
    if (path.length > maxSize) return;

    neighborMap[current].forEach(({ index: next }) => {
      if (next === start && path.length >= 3) {
        const cycle = [...path];
        const key = canonicalizeCycle(cycle);
        if (!seen.has(key)) {
          seen.add(key);
          cycles.push(cycle);
        }
        return;
      }

      if (visited.has(next) || next < start || path.length >= maxSize) return;

      visited.add(next);
      path.push(next);
      dfs(start, next, path, visited);
      path.pop();
      visited.delete(next);
    });
  }

  for (let start = 0; start < neighborMap.length; start += 1) {
    const visited = new Set([start]);
    dfs(start, start, [start], visited);
  }

  return cycles;
}

function getRingMetadata(points, edges, neighborMap) {
  const cycles = findSmallCycles(neighborMap, 8);
  const ringAtoms = new Set();
  const aromaticAtoms = new Set();
  const aromaticCycles = [];
  const edgeLookup = new Map();

  edges.forEach((edge) => {
    edgeLookup.set(`${edge.a}-${edge.b}`, edge);
    edgeLookup.set(`${edge.b}-${edge.a}`, edge);
  });

  cycles.forEach((cycle) => {
    cycle.forEach((index) => ringAtoms.add(index));

    const cycleEdges = cycle.map((atomIndex, index) => {
      const nextIndex = cycle[(index + 1) % cycle.length];
      return edgeLookup.get(`${atomIndex}-${nextIndex}`);
    }).filter(Boolean);

    const aromatic = cycle.length >= 5
      && cycle.length <= 7
      && cycle.every((index) => ["C", "N", "O", "S"].includes(points[index].element))
      && cycleEdges.length === cycle.length
      && cycleEdges.every((edge) => edge.order >= 1.4);

    if (aromatic) {
      cycle.forEach((index) => aromaticAtoms.add(index));
      aromaticCycles.push(cycle);
    }
  });

  return { cycles, ringAtoms, aromaticAtoms, aromaticCycles };
}

function inferAtomGeometry(points, neighborMap, ringInfo) {
  return points.map((point, index) => {
    const neighbors = neighborMap[index];
    const orders = neighbors.map((entry) => entry.order);
    const maxOrder = orders.length ? Math.max(...orders) : 0;
    const valence = orders.reduce((sum, value) => sum + value, 0);
    const element = point.element;
    const aromatic = ringInfo.aromaticAtoms.has(index);
    const inRing = ringInfo.ringAtoms.has(index);

    let geometry = "sp3";
    let targetAngleDeg = 109.5;
    let planar = false;

    if (maxOrder >= 2.5) {
      geometry = "sp";
      targetAngleDeg = 180;
      planar = true;
    } else if (aromatic || maxOrder >= 1.5) {
      geometry = "sp2";
      targetAngleDeg = 120;
      planar = true;
    } else if (neighbors.length <= 1) {
      geometry = "terminal";
      targetAngleDeg = 180;
      planar = false;
    } else if (element === "O") {
      geometry = inRing ? "sp2" : "sp3";
      targetAngleDeg = inRing ? 120 : 104.5;
      planar = inRing;
    } else if (element === "N") {
      if (neighbors.length === 2 && valence <= 2.2) {
        geometry = "sp2";
        targetAngleDeg = 120;
        planar = true;
      } else if (neighbors.length === 3 && valence < 3.4) {
        geometry = "sp3";
        targetAngleDeg = 107;
      } else if (neighbors.length >= 3) {
        geometry = "sp3";
        targetAngleDeg = 109.5;
      }
    } else if (neighbors.length === 2) {
      geometry = "sp3";
      targetAngleDeg = 109.5;
    } else if (neighbors.length >= 3) {
      geometry = "sp3";
      targetAngleDeg = 109.5;
    }

    if (element === "C" && neighbors.length === 2 && maxOrder < 1.4) {
      geometry = "sp3";
      targetAngleDeg = 112;
    }

    return {
      geometry,
      targetAngleDeg,
      targetAngleCos: Math.cos((targetAngleDeg * Math.PI) / 180),
      planar,
      aromatic,
      valence,
      neighborCount: neighbors.length,
    };
  });
}

function createPlanarityGroups(edges, neighborMap, geometryInfo, ringInfo) {
  const groups = [];
  const seen = new Set();

  const addGroup = (items) => {
    const unique = [...new Set(items)].sort((a, b) => a - b);
    if (unique.length < 3) return;
    const key = unique.join("-");
    if (seen.has(key)) return;
    seen.add(key);
    groups.push(unique);
  };

  ringInfo.aromaticCycles.forEach((cycle) => addGroup(cycle));

  geometryInfo.forEach((info, index) => {
    if (!info.planar) return;
    addGroup([index, ...neighborMap[index].map((entry) => entry.index)]);
  });

  edges.forEach((edge) => {
    if (edge.order < 1.5) return;
    addGroup([
      edge.a,
      edge.b,
      ...neighborMap[edge.a].map((entry) => entry.index).filter((index) => index !== edge.b),
      ...neighborMap[edge.b].map((entry) => entry.index).filter((index) => index !== edge.a),
    ]);
  });

  return groups;
}

function buildExcludedPairMap(neighborMap) {
  return neighborMap.map((neighbors, index) => {
    const excluded = new Set([index]);
    neighbors.forEach((entry) => {
      excluded.add(entry.index);
      neighborMap[entry.index].forEach((entry2) => excluded.add(entry2.index));
    });
    return excluded;
  });
}

function seedInitialGeometry(points, neighborMap, geometryInfo, seedIndex) {
  const zValues = points.map((point) => point.z);
  const zSpread = Math.max(...zValues) - Math.min(...zValues);
  const nearFlat = zSpread < 0.12;

  if (!nearFlat) return;

  points.forEach((point, index) => {
    const info = geometryInfo[index];
    const neighbors = neighborMap[index];

    if (info.planar) {
      point.z *= 0.12;
      return;
    }

    if (info.geometry === "sp3" && neighbors.length >= 2) {
      const vecA = subVectors(points[neighbors[0].index], point);
      const vecB = subVectors(points[neighbors[1].index], point);
      const normal = normalizeSafe(crossVectors(vecA, vecB));
      const sign = ((index + seedIndex) % 2 === 0) ? 1 : -1;
      const lift = 0.26 + (neighbors.length - 2) * 0.05;
      point.x += normal.x * lift * 0.08 * sign;
      point.y += normal.y * lift * 0.08 * sign;
      point.z += normal.z * lift * sign;
      return;
    }

    point.z += (((index + seedIndex) % 3) - 1) * 0.12;
  });
}

function computeBondRmsd(points, edges) {
  if (!edges.length) return 0;

  let total = 0;
  edges.forEach((edge) => {
    const a = points[edge.a];
    const b = points[edge.b];
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const dz = b.z - a.z;
    const distance = Math.hypot(dx, dy, dz);
    const delta = distance - targetBondLength(a.element, b.element, edge.order);
    total += delta * delta;
  });

  return Math.sqrt(total / edges.length);
}

function computeAngleRmsd(points, neighborMap, geometryInfo) {
  let total = 0;
  let count = 0;

  neighborMap.forEach((neighbors, centerIndex) => {
    if (neighbors.length < 2) return;

    const target = geometryInfo[centerIndex].targetAngleDeg;
    const center = points[centerIndex];

    for (let i = 0; i < neighbors.length; i += 1) {
      for (let j = i + 1; j < neighbors.length; j += 1) {
        const atomA = points[neighbors[i].index];
        const atomB = points[neighbors[j].index];
        const va = subVectors(atomA, center);
        const vb = subVectors(atomB, center);
        const lenA = vectorLength(va);
        const lenB = vectorLength(vb);
        if (lenA < 1e-5 || lenB < 1e-5) continue;

        const cosTheta = clamp(dotVectors(va, vb) / (lenA * lenB), -1, 1);
        const angle = Math.acos(cosTheta) * 180 / Math.PI;
        total += (angle - target) ** 2;
        count += 1;
      }
    }
  });

  return count ? Math.sqrt(total / count) : 0;
}

function computeClashScore(points, excludedPairs) {
  let penalty = 0;

  for (let i = 0; i < points.length; i += 1) {
    for (let j = i + 1; j < points.length; j += 1) {
      if (excludedPairs[i].has(j)) continue;

      const a = points[i];
      const b = points[j];
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dz = b.z - a.z;
      const distance = Math.hypot(dx, dy, dz);
      const minDistance = (getCovalentRadius(a.element) + getCovalentRadius(b.element)) * 1.28;
      if (distance < minDistance) {
        penalty += (minDistance - distance) ** 2;
      }
    }
  }

  return penalty;
}

function computePlanarityScore(points, planarityGroups) {
  let penalty = 0;

  planarityGroups.forEach((group) => {
    const centroid = group.reduce((acc, index) => addVectors(acc, points[index]), { x: 0, y: 0, z: 0 });
    centroid.x /= group.length;
    centroid.y /= group.length;
    centroid.z /= group.length;

    let normal = { x: 0, y: 0, z: 0 };
    for (let i = 0; i < group.length; i += 1) {
      const current = subVectors(points[group[i]], centroid);
      const next = subVectors(points[group[(i + 1) % group.length]], centroid);
      normal = addVectors(normal, crossVectors(current, next));
    }
    normal = normalizeSafe(normal);

    group.forEach((index) => {
      const dist = dotVectors(subVectors(points[index], centroid), normal);
      penalty += dist * dist;
    });
  });

  return penalty;
}

function scoreOptimization(points, edges, neighborMap, geometryInfo, excludedPairs, planarityGroups) {
  const bondRmsd = computeBondRmsd(points, edges);
  const angleRmsd = computeAngleRmsd(points, neighborMap, geometryInfo);
  const clashPenalty = computeClashScore(points, excludedPairs);
  const planarityPenalty = computePlanarityScore(points, planarityGroups);

  return {
    bondRmsd,
    angleRmsd,
    clashPenalty,
    planarityPenalty,
    totalScore: bondRmsd * 3.4 + angleRmsd * 0.018 + clashPenalty * 0.6 + planarityPenalty * 0.42,
  };
}

function runSingleOptimization(points, edges, neighborMap, geometryInfo, planarityGroups, excludedPairs, steps) {
  const bondK = 0.24;
  const angleK = 0.06;
  const planarityK = 0.11;
  const repulsionK = 0.085;
  const damping = 0.78;

  for (let iteration = 0; iteration < steps; iteration += 1) {
    const cooling = 1 - (iteration / Math.max(steps, 1)) * 0.42;
    const stepSize = 0.16 * cooling;
    const forces = points.map(() => ({ x: 0, y: 0, z: 0 }));

    edges.forEach((edge) => {
      const a = points[edge.a];
      const b = points[edge.b];
      let dx = b.x - a.x;
      let dy = b.y - a.y;
      let dz = b.z - a.z;
      let distance = Math.hypot(dx, dy, dz);

      if (distance < 1e-6) {
        dx = 0.02 * (edge.a + 1);
        dy = -0.02 * (edge.b + 1);
        dz = 0.015 * (((edge.a + edge.b) % 5) - 2);
        distance = Math.hypot(dx, dy, dz);
      }

      const target = targetBondLength(a.element, b.element, edge.order);
      const scale = (bondK * (distance - target)) / distance;
      const fx = dx * scale;
      const fy = dy * scale;
      const fz = dz * scale;

      forces[edge.a].x += fx;
      forces[edge.a].y += fy;
      forces[edge.a].z += fz;
      forces[edge.b].x -= fx;
      forces[edge.b].y -= fy;
      forces[edge.b].z -= fz;
    });

    neighborMap.forEach((neighbors, centerIndex) => {
      if (neighbors.length < 2) return;

      const center = points[centerIndex];
      const targetCos = geometryInfo[centerIndex].targetAngleCos;
      const centerWeight = geometryInfo[centerIndex].geometry === "sp" ? 0.45 : 0.22;

      for (let i = 0; i < neighbors.length; i += 1) {
        for (let j = i + 1; j < neighbors.length; j += 1) {
          const atomA = points[neighbors[i].index];
          const atomB = points[neighbors[j].index];
          const va = subVectors(atomA, center);
          const vb = subVectors(atomB, center);
          const lenA = vectorLength(va);
          const lenB = vectorLength(vb);
          if (lenA < 1e-6 || lenB < 1e-6) continue;

          const cosTheta = clamp(dotVectors(va, vb) / (lenA * lenB), -1, 1);
          const scale = angleK * (cosTheta - targetCos);
          const ax = ((va.x / lenA) - (vb.x / lenB)) * scale;
          const ay = ((va.y / lenA) - (vb.y / lenB)) * scale;
          const az = ((va.z / lenA) - (vb.z / lenB)) * scale;
          const bx = ((vb.x / lenB) - (va.x / lenA)) * scale;
          const by = ((vb.y / lenB) - (va.y / lenA)) * scale;
          const bz = ((vb.z / lenB) - (va.z / lenA)) * scale;

          forces[neighbors[i].index].x += ax;
          forces[neighbors[i].index].y += ay;
          forces[neighbors[i].index].z += az;
          forces[neighbors[j].index].x += bx;
          forces[neighbors[j].index].y += by;
          forces[neighbors[j].index].z += bz;
          forces[centerIndex].x -= (ax + bx) * centerWeight;
          forces[centerIndex].y -= (ay + by) * centerWeight;
          forces[centerIndex].z -= (az + bz) * centerWeight;
        }
      }
    });

    planarityGroups.forEach((group) => {
      const centroid = group.reduce((acc, index) => addVectors(acc, points[index]), { x: 0, y: 0, z: 0 });
      centroid.x /= group.length;
      centroid.y /= group.length;
      centroid.z /= group.length;

      let normal = { x: 0, y: 0, z: 0 };
      for (let i = 0; i < group.length; i += 1) {
        const current = subVectors(points[group[i]], centroid);
        const next = subVectors(points[group[(i + 1) % group.length]], centroid);
        normal = addVectors(normal, crossVectors(current, next));
      }
      normal = normalizeSafe(normal);

      group.forEach((index) => {
        const dist = dotVectors(subVectors(points[index], centroid), normal);
        forces[index].x -= normal.x * dist * planarityK;
        forces[index].y -= normal.y * dist * planarityK;
        forces[index].z -= normal.z * dist * planarityK;
      });
    });

    for (let i = 0; i < points.length; i += 1) {
      for (let j = i + 1; j < points.length; j += 1) {
        if (excludedPairs[i].has(j)) continue;

        const a = points[i];
        const b = points[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let dz = b.z - a.z;
        let distance = Math.hypot(dx, dy, dz);

        if (distance < 1e-6) {
          dx = 0.025;
          dy = -0.015;
          dz = 0.02;
          distance = Math.hypot(dx, dy, dz);
        }

        const minDistance = (getCovalentRadius(a.element) + getCovalentRadius(b.element)) * 1.28;
        if (distance >= minDistance) continue;

        const scale = (repulsionK * (minDistance - distance)) / distance;
        const fx = dx * scale;
        const fy = dy * scale;
        const fz = dz * scale;

        forces[i].x -= fx;
        forces[i].y -= fy;
        forces[i].z -= fz;
        forces[j].x += fx;
        forces[j].y += fy;
        forces[j].z += fz;
      }
    }

    let meanX = 0;
    let meanY = 0;
    let meanZ = 0;

    points.forEach((point, index) => {
      point.vx = (point.vx + forces[index].x * stepSize) * damping;
      point.vy = (point.vy + forces[index].y * stepSize) * damping;
      point.vz = (point.vz + forces[index].z * stepSize) * damping;
      point.x += point.vx;
      point.y += point.vy;
      point.z += point.vz;
      meanX += point.x;
      meanY += point.y;
      meanZ += point.z;
    });

    meanX /= points.length;
    meanY /= points.length;
    meanZ /= points.length;

    points.forEach((point) => {
      point.x -= meanX;
      point.y -= meanY;
      point.z -= meanZ;
    });
  }
}

function runQuickOptimization(atoms, steps) {
  const edges = extractOptimizationGraph(atoms);
  if (!edges.length) {
    throw new Error("当前结构没有可识别的键，无法执行快速优化。");
  }

  const basePoints = cloneCoordinates(atoms);
  const { neighborMap } = buildNeighborEntries(basePoints.length, edges);
  const ringInfo = getRingMetadata(basePoints, edges, neighborMap);
  const geometryInfo = inferAtomGeometry(basePoints, neighborMap, ringInfo);
  const planarityGroups = createPlanarityGroups(edges, neighborMap, geometryInfo, ringInfo);
  const excludedPairs = buildExcludedPairMap(neighborMap);
  const initialZSpread = Math.max(...basePoints.map((point) => point.z)) - Math.min(...basePoints.map((point) => point.z));
  const seedCount = initialZSpread < 0.12 ? 5 : 3;
  let bestResult = null;

  for (let seedIndex = 0; seedIndex < seedCount; seedIndex += 1) {
    const points = basePoints.map((point) => ({ ...point }));
    seedInitialGeometry(points, neighborMap, geometryInfo, seedIndex);
    runSingleOptimization(points, edges, neighborMap, geometryInfo, planarityGroups, excludedPairs, steps);
    const metrics = scoreOptimization(points, edges, neighborMap, geometryInfo, excludedPairs, planarityGroups);

    if (!bestResult || metrics.totalScore < bestResult.totalScore) {
      bestResult = {
        ...metrics,
        coordinates: points.map((point) => [point.x, point.y, point.z]),
      };
    }
  }

  return bestResult;
}

async function optimizeCurrentStructure() {
  if (!canOptimizeCurrentStructure() || state.optimizationRunning) return;

  pushUndoSnapshot("构象优化");
  state.optimizationRunning = true;
  updateOptimizationUI();
  setStatus("正在执行小分子快速优化...");

  await new Promise((resolve) => window.setTimeout(resolve, 20));

  try {
    const atoms = state.baseModel.selectedAtoms({})
      .filter((atom) => Number(atom.index ?? -1) < state.sourceAtomCount)
      .sort((left, right) => (left.index ?? 0) - (right.index ?? 0));
    const steps = Number(controls.optimizeSteps.value);
    let result;

    try {
      result = await optimizeWithLocalRDKit(atoms, steps);
    } catch (rdkitError) {
      console.warn("Local RDKit optimization unavailable, falling back to browser optimizer.", rdkitError);
      result = runQuickOptimization(atoms, steps);
      result.method = "Browser FF";
    }

    state.coordinateOverrides = result.coordinates;
    renderStructure(false);
    if (result.method === "Browser FF") {
      state.optimizationSummary = "已优化（浏览器回退）";
      setStatus(`优化完成：键长偏差约 ${result.bondRmsd.toFixed(3)} Å，键角偏差约 ${result.angleRmsd.toFixed(1)}°`);
    } else {
      state.optimizationSummary = `已优化（${result.method}）`;
      const energyText = Number.isFinite(result.energy) ? `，能量 ${result.energy.toFixed(2)}` : "";
      const embedText = result.reembedded ? "，已重新嵌入构象" : "";
      setStatus(`优化完成：${result.method}${energyText}${embedText}`);
    }
    void saveCurrentStructureToMatGen({ silent: true }).then((structure) => {
      if (structure) {
        setStatus(`优化完成，并已同步为工作台新结构：${structure.name || structure.structureId}`);
      }
    });
  } catch (error) {
    console.error(error);
    setStatus(`优化失败：${error.message}`);
  } finally {
    state.optimizationRunning = false;
    updateOptimizationUI();
    updateInfo();
  }
}

function restoreOriginalGeometry() {
  pushUndoSnapshot("恢复原始坐标");
  state.coordinateOverrides = null;
  state.optimizationSummary = "原始导入坐标";
  renderStructure(false);
  setStatus("已恢复原始导入坐标");
}

function appendViewerAgentMessage(role, text) {
  if (!controls.viewerAgentLog) return;
  const node = document.createElement("div");
  node.className = `viewer-agent-message ${role}`;
  node.textContent = text;
  controls.viewerAgentLog.appendChild(node);
  controls.viewerAgentLog.scrollTop = controls.viewerAgentLog.scrollHeight;
}

function extractStructureFromToolResult(event) {
  const result = event?.result || event?.data || event?.payload || {};
  const candidates = [
    result,
    result.result,
    result.artifact,
    event,
  ].filter(Boolean);
  for (const candidate of candidates) {
    const structureId = candidate.new_structure_id || candidate.newStructureId || candidate.structureId || candidate.structure_id;
    if (structureId) {
      return {
        structureId,
        projectId: candidate.projectId || candidate.project_id || state.projectId || "default",
        name: candidate.name || candidate.filename || "Edited structure",
      };
    }
  }
  return null;
}

async function runViewerAgent() {
  const prompt = String(controls.viewerAgentInput?.value || "").trim();
  if (!prompt || state.agentRunning) return;
  if (!state.rawText) {
    appendViewerAgentMessage("system", t("noStructureAgent"));
    return;
  }

  state.agentRunning = true;
  controls.viewerAgentSendButton.disabled = true;
  controls.viewerAgentInput.value = "";
  appendViewerAgentMessage("user", prompt);

  if (!state.structureId) {
    appendViewerAgentMessage("system", t("agentSaving"));
    await saveCurrentStructureToMatGen({ silent: true });
  }

  try {
    await refreshBackendServiceState();
    const response = await fetch(apiPath("/api/agent/run"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sessionId: state.sessionId || `viewer-${Date.now()}`,
        message: prompt,
        context: {
          projectId: state.projectId || "default",
          structureId: state.structureId,
          locale: state.locale || "zh-CN",
          activeSkill: "cif-editing",
          selectedAtomIndices: [...state.pickedAtomIndices],
          source: "genmat-viewer",
        },
      }),
    });
    if (!response.ok || !response.body) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || `${response.status} ${response.statusText}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let assistantBuffer = "";
    const flushAssistant = () => {
      if (!assistantBuffer.trim()) return;
      appendViewerAgentMessage("assistant", assistantBuffer.trim());
      assistantBuffer = "";
    };

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const chunks = buffer.split(/\n\n/);
      buffer = chunks.pop() || "";
      for (const chunk of chunks) {
        const dataLine = chunk.split(/\n/).find((line) => line.startsWith("data:"));
        if (!dataLine) continue;
        const raw = dataLine.replace(/^data:\s*/, "");
        if (!raw || raw === "[DONE]") continue;
        let event;
        try {
          event = JSON.parse(raw);
        } catch {
          continue;
        }
        const type = event.type || event.event || event.kind;
        if (type === "text_delta" || type === "reasoning_delta") {
          assistantBuffer += String(event.text || event.delta || "");
        } else if (type === "tool_call") {
          flushAssistant();
          const name = event.name || event.tool_name || event.toolName || "tool";
          appendViewerAgentMessage("system", `${t("toolCall")}${name}`);
        } else if (type === "tool_result") {
          flushAssistant();
          const structure = extractStructureFromToolResult(event);
          if (structure?.structureId) {
            state.structureId = structure.structureId;
            state.projectId = structure.projectId || state.projectId;
            notifyWorkbenchStructureSaved(structure);
            appendViewerAgentMessage("system", `${t("newStructure")}${structure.name || structure.structureId}`);
          }
        } else if (type === "confirmation_required") {
          flushAssistant();
          appendViewerAgentMessage("system", t("confirmation"));
        } else if (type === "error") {
          flushAssistant();
          appendViewerAgentMessage("system", `${t("agentError")}${event.message || event.error || "unknown error"}`);
        }
      }
    }
    flushAssistant();
  } catch (error) {
    console.error(error);
    appendViewerAgentMessage("system", `${t("sendFailed")}${error.message}`);
  } finally {
    state.agentRunning = false;
    controls.viewerAgentSendButton.disabled = false;
  }
}

function bindControls() {
  controls.stylePreset = $("stylePreset");
  controls.materialPreset = $("materialPreset");
  controls.atomScale = $("atomScale");
  controls.bondRadius = $("bondRadius");
  controls.showHydrogens = $("showHydrogens");
  controls.autoAddHydrogens = $("autoAddHydrogens");
  controls.cifDisplayMode = $("cifDisplayMode");
  controls.showUnitCell = $("showUnitCell");
  controls.completeCifBonds = $("completeCifBonds");
  controls.supercellA = $("supercellA");
  controls.supercellB = $("supercellB");
  controls.supercellC = $("supercellC");
  controls.lightingPreset = $("lightingPreset");
  controls.aoStrength = $("aoStrength");
  controls.aoRadius = $("aoRadius");
  controls.backgroundColor = $("backgroundColor");
  controls.projection = $("projection");
  controls.spinEnabled = $("spinEnabled");
  controls.viewAxisX = $("viewAxisX");
  controls.viewAxisY = $("viewAxisY");
  controls.viewAxisZ = $("viewAxisZ");
  controls.millerH = $("millerH");
  controls.millerK = $("millerK");
  controls.millerL = $("millerL");
  controls.applyMillerViewButton = $("applyMillerViewButton");
  controls.optimizeSteps = $("optimizeSteps");
  controls.optimizeButton = $("optimizeButton");
  controls.restoreGeometryButton = $("restoreGeometryButton");
  controls.atomSelectionMode = $("atomSelectionMode");
  controls.selectMoleculeButton = $("selectMoleculeButton");
  controls.selectedStylePreset = $("selectedStylePreset");
  controls.selectedMaterialPreset = $("selectedMaterialPreset");
  controls.selectedAtomScale = $("selectedAtomScale");
  controls.selectedBondRadius = $("selectedBondRadius");
  controls.selectedAtomColor = $("selectedAtomColor");
  controls.resetSelectedAppearanceButton = $("resetSelectedAppearanceButton");
  controls.setSingleBondButton = $("setSingleBondButton");
  controls.setDoubleBondButton = $("setDoubleBondButton");
  controls.setTripleBondButton = $("setTripleBondButton");
  controls.deleteBondButton = $("deleteBondButton");
  controls.saveToWorkbenchButton = $("saveToWorkbenchButton");
  controls.viewerAgentForm = $("viewerAgentForm");
  controls.viewerAgentInput = $("viewerAgentInput");
  controls.viewerAgentLog = $("viewerAgentLog");
  controls.viewerAgentSendButton = $("viewerAgentSendButton");
  controls.measureSelectedButton = $("measureSelectedButton");
  controls.clearMeasureButton = $("clearMeasureButton");
  controls.measureHint = $("measureHint");
  controls.poreProbePreset = $("poreProbePreset");
  controls.poreCustomProbeRadius = $("poreCustomProbeRadius");
  controls.poreSurfaceMode = $("poreSurfaceMode");
  controls.poreComponentFilter = $("poreComponentFilter");
  controls.porePercolationFilter = $("porePercolationFilter");
  controls.poreColorMode = $("poreColorMode");
  controls.poreSolidColor = $("poreSolidColor");
  controls.poreOpacity = $("poreOpacity");
  controls.poreSmooth = $("poreSmooth");
  controls.poreHighAccuracy = $("poreHighAccuracy");
  controls.poreShowRaw = $("poreShowRaw");
  controls.generatePoreButton = $("generatePoreButton");
  controls.analyzePoreButton = $("analyzePoreButton");
  controls.clearPoreButton = $("clearPoreButton");
  controls.exportPoreObjButton = $("exportPoreObjButton");
  controls.undoButton = $("undoButton");

  [
    "stylePreset",
    "materialPreset",
    "showHydrogens",
    "autoAddHydrogens",
    "showUnitCell",
    "completeCifBonds",
    "supercellA",
    "supercellB",
    "supercellC",
    "lightingPreset",
    "backgroundColor",
    "spinEnabled",
  ].forEach((key) => {
    armUndoCapture(controls[key], "界面参数");
    controls[key].addEventListener("change", () => renderStructure(false));
  });

  controls.cifDisplayMode.addEventListener("change", () => {
    resetDevPoreArtifacts();
    renderStructure(true);
    setStatus(
      controls.cifDisplayMode.value === "motif"
        ? "已切换到 CIF 结构基元视图"
        : "已切换到 CIF 完整晶体视图",
    );
  });
  armUndoCapture(controls.cifDisplayMode, "CIF 视图");

  controls.atomScale.addEventListener("input", () => {
    setRangeValue("atomScaleValue", controls.atomScale.value);
    renderStructure(false);
  });
  armUndoCapture(controls.atomScale, "原子尺度");

  controls.bondRadius.addEventListener("input", () => {
    setRangeValue("bondRadiusValue", controls.bondRadius.value);
    renderStructure(false);
  });
  armUndoCapture(controls.bondRadius, "键半径");

  controls.selectedAtomScale.addEventListener("input", () => {
    setRangeValue("selectedAtomScaleValue", controls.selectedAtomScale.value);
    updateSelectionAppearanceFromControls();
    renderStructure(false);
  });
  armUndoCapture(controls.selectedAtomScale, "选中原子尺度");

  controls.selectedBondRadius.addEventListener("input", () => {
    setRangeValue("selectedBondRadiusValue", controls.selectedBondRadius.value);
    updateSelectionAppearanceFromControls();
    renderStructure(false);
  });
  armUndoCapture(controls.selectedBondRadius, "选中键半径");

  ["selectedStylePreset", "selectedMaterialPreset"].forEach((key) => {
    armUndoCapture(controls[key], "选中原子表达");
    controls[key].addEventListener("change", () => {
    updateSelectionAppearanceFromControls();
    renderStructure(false);
    });
  });

  controls.selectedAtomColor.addEventListener("input", () => {
    updateSelectionAppearanceFromControls();
    renderStructure(false);
  });
  armUndoCapture(controls.selectedAtomColor, "选中原子颜色");

  controls.poreProbePreset.addEventListener("change", () => {
    state.devPore.probePreset = controls.poreProbePreset.value;
    updateDevPoreUI();
  });
  armUndoCapture(controls.poreProbePreset, "孔道探针");

  controls.poreCustomProbeRadius.addEventListener("input", () => {
    setRangeValue("poreCustomProbeRadiusValue", controls.poreCustomProbeRadius.value);
    state.devPore.customProbeRadius = Number(controls.poreCustomProbeRadius.value);
  });
  armUndoCapture(controls.poreCustomProbeRadius, "自定义探针半径");

  ["poreSurfaceMode", "poreComponentFilter", "porePercolationFilter", "poreColorMode"].forEach((key) => {
    controls[key].addEventListener("change", () => {
      if (key === "poreSurfaceMode") state.devPore.surfaceMode = controls[key].value;
      if (key === "poreComponentFilter") state.devPore.componentFilter = controls[key].value;
      if (key === "porePercolationFilter") state.devPore.percolationFilter = controls[key].value;
      if (key === "poreColorMode") state.devPore.colorMode = controls[key].value;
      renderStructure(false);
      updateDevPoreUI();
    });
    armUndoCapture(controls[key], "孔道分析参数");
  });

  controls.poreOpacity.addEventListener("input", () => {
    setRangeValue("poreOpacityValue", controls.poreOpacity.value);
    state.devPore.opacity = Number(controls.poreOpacity.value);
    renderStructure(false);
  });
  armUndoCapture(controls.poreOpacity, "孔道透明度");

  controls.poreSmooth.addEventListener("input", () => {
    setRangeValue("poreSmoothValue", controls.poreSmooth.value);
    state.devPore.smoothing = Number(controls.poreSmooth.value);
  });
  armUndoCapture(controls.poreSmooth, "孔道平滑度");

  controls.poreSolidColor.addEventListener("input", () => {
    state.devPore.solidColor = controls.poreSolidColor.value;
    renderStructure(false);
  });
  armUndoCapture(controls.poreSolidColor, "孔道单色");

  controls.poreHighAccuracy.addEventListener("change", () => {
    state.devPore.highAccuracy = controls.poreHighAccuracy.checked;
  });
  armUndoCapture(controls.poreHighAccuracy, "孔道分析精度");

  controls.poreShowRaw.addEventListener("change", () => {
    state.devPore.showRawOutput = controls.poreShowRaw.checked;
    updateDevPoreUI();
  });
  armUndoCapture(controls.poreShowRaw, "显示 raw 输出");

  controls.aoStrength.addEventListener("input", () => {
    setRangeValue("aoStrengthValue", controls.aoStrength.value);
    renderStructure(false);
  });
  armUndoCapture(controls.aoStrength, "阴影强度");

  controls.aoRadius.addEventListener("input", () => {
    setRangeValue("aoRadiusValue", controls.aoRadius.value);
    renderStructure(false);
  });
  armUndoCapture(controls.aoRadius, "阴影半径");

  controls.projection.addEventListener("change", () => {
    renderStructure(false);
    setStatus(
      controls.projection.value === "perspective"
        ? "已切换为透视投影"
        : "已切换为正交投影（无透视）",
    );
  });
  armUndoCapture(controls.projection, "投影视图");

  controls.optimizeSteps.addEventListener("input", () => {
    setRangeValue("optimizeStepsValue", controls.optimizeSteps.value);
  });

  $("resetViewButton").addEventListener("click", () => {
    viewer.zoomTo();
    viewer.render();
    setStatus(t("viewReset"));
  });
  const backBtn = $("backToWorkbenchButton");
  if (backBtn) {
    backBtn.addEventListener("click", () => {
      try { window.close(); } catch (e) { /* ignore */ }
    });
  }
  $("snapshotButton").addEventListener("click", downloadSnapshot);
  $("exportSvgButton").addEventListener("click", downloadSvg);
  controls.saveToWorkbenchButton.addEventListener("click", () => {
    if (!state.rawText) {
      setStatus(t("noStructureSave"));
      return;
    }
    void saveCurrentStructureToMatGen();
  });
  controls.viewerAgentForm.addEventListener("submit", (event) => {
    event.preventDefault();
    void runViewerAgent();
  });
  controls.optimizeButton.addEventListener("click", optimizeCurrentStructure);
  controls.restoreGeometryButton.addEventListener("click", restoreOriginalGeometry);
  armUndoCapture($("cifBlockSelect"), "切换 CIF 结构块");
  $("cifBlockSelect").addEventListener("change", (event) => {
    const nextIndex = Number(event.target.value);
    const nextBlock = state.cifBlocks[nextIndex];
    if (!nextBlock) return;

    state.selectedCifBlock = nextIndex;
    state.coordinateOverrides = null;
    state.optimizationSummary = "原始导入坐标";
    state.generatedHydrogenCount = 0;
    state.completedBondCount = 0;
    state.manualBondOverrides.clear();
    resetDevPoreArtifacts();
    state.selectedDisorderMode = "all";
    state.pickedAtomIndices.clear();
    state.hiddenAtomIndices.clear();
    state.fileName = `${state.baseFileName} · ${nextBlock.name}`;
    state.renderAtomCount = 0;
    state.sceneVersion += 1;
    rebuildActiveStructureText();
    setStatus(`已切换到 CIF 结构块 ${nextBlock.name}`);
    renderStructure(true);
  });

  armUndoCapture($("cifDisorderSelect"), "切换无序模式");
  $("cifDisorderSelect").addEventListener("change", (event) => {
    state.selectedDisorderMode = event.target.value || "all";
    state.coordinateOverrides = null;
    state.optimizationSummary = "原始导入坐标";
    state.generatedHydrogenCount = 0;
    state.completedBondCount = 0;
    state.manualBondOverrides.clear();
    resetDevPoreArtifacts();
    state.pickedAtomIndices.clear();
    state.hiddenAtomIndices.clear();
    state.renderAtomCount = 0;
    state.sceneVersion += 1;
    rebuildActiveStructureText();
    setStatus(`已切换为 ${currentDisorderLabel()}`);
    renderStructure(true);
  });

  $("hideSelectedButton").addEventListener("click", hidePickedAtoms);
  $("clearSelectionButton").addEventListener("click", clearPickedAtoms);
  $("showHiddenAtomsButton").addEventListener("click", showAllHiddenAtoms);
  controls.selectMoleculeButton.addEventListener("click", selectCurrentMolecules);
  controls.measureSelectedButton.addEventListener("click", measureSelectedMolecule);
  controls.clearMeasureButton.addEventListener("click", clearMeasureBox);
  controls.resetSelectedAppearanceButton.addEventListener("click", () => {
    resetSelectionAppearance();
    setStatus("选中原子表达已恢复为跟随全局");
  });
  controls.generatePoreButton.addEventListener("click", generatePoreSurface);
  controls.analyzePoreButton.addEventListener("click", analyzePoreWithZeopp);
  controls.clearPoreButton.addEventListener("click", clearPoreSurface);
  controls.exportPoreObjButton.addEventListener("click", exportPoreObj);
  controls.undoButton.addEventListener("click", undoLastAction);
  controls.setSingleBondButton.addEventListener("click", () => applyBondEdit(1));
  controls.setDoubleBondButton.addEventListener("click", () => applyBondEdit(2));
  controls.setTripleBondButton.addEventListener("click", () => applyBondEdit(3));
  controls.deleteBondButton.addEventListener("click", () => applyBondEdit(0));
  controls.viewAxisX.addEventListener("click", () => setAxisView("x"));
  controls.viewAxisY.addEventListener("click", () => setAxisView("y"));
  controls.viewAxisZ.addEventListener("click", () => setAxisView("z"));
  controls.applyMillerViewButton.addEventListener("click", applyMillerView);
  controls.atomSelectionMode.addEventListener("change", () => {
    updateAtomInteractionUI();
    setStatus(controls.atomSelectionMode.checked ? "已开启原子点选" : "已关闭原子点选");
  });

  syncSelectedAppearanceControls();
  syncDevPoreControls();

  window.addEventListener("resize", () => {
    viewer.resize();
    state.illustrationSignature = "";
    renderIllustrationCanvas(true);
  });
}

function init() {
  if (!window.$3Dmol) {
    setStatus("3Dmol.js 未加载成功，请检查网络连接。");
    return;
  }

  viewer = window.$3Dmol.createViewer("viewer", {
    backgroundColor: controls.backgroundColor.value,
    antialias: true,
    id: "genmat-viewer",
  });

  startIllustrationLoop();
  refreshBackendServiceState();
  window.setInterval(() => {
    refreshBackendServiceState();
  }, 15000);

  void loadStructureFromQuery();
}

document.addEventListener("DOMContentLoaded", () => {
  bindControls();
  updateServiceMeta();
  setRangeValue("atomScaleValue", $("atomScale").value);
  setRangeValue("bondRadiusValue", $("bondRadius").value);
  setRangeValue("aoStrengthValue", $("aoStrength").value);
  setRangeValue("aoRadiusValue", $("aoRadius").value);
  setRangeValue("optimizeStepsValue", $("optimizeSteps").value);
  setRangeValue("poreCustomProbeRadiusValue", $("poreCustomProbeRadius").value);
  setRangeValue("poreOpacityValue", $("poreOpacity").value);
  setRangeValue("poreSmoothValue", $("poreSmooth").value);
  updateStyleHint();
  updateLightHint();
  updateAtomInteractionUI();
  updateUndoUI();
  init();
});
