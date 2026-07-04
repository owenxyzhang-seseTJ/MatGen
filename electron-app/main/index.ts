/**
 * Electron Main Process — MatGen Urania Runtime Bridge
 *
 * Responsibilities:
 * 1. Manage BrowserWindow (single workspace window)
 * 2. Spawn / monitor Python FastAPI backend
 * 3. Connect to Urania runtime (local binary or RPC)
 * 4. Translate raw Urania events → stable frontend events via IPC
 * 5. Handle file dialogs, app lifecycle
 */
import {
  app,
  BrowserWindow,
  ipcMain,
  dialog,
  shell,
} from 'electron';
import { spawn, ChildProcess } from 'child_process';
import path from 'path';
import fs from 'fs';
import os from 'os';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ─── Types ───

interface BackendState {
  status: 'stopped' | 'starting' | 'running' | 'error';
  process?: ChildProcess;
  port: number;
  error?: string;
}

interface UraniaState {
  status: 'offline' | 'starting' | 'online' | 'error';
  models: Array<{ id: string; name: string; provider: string }>;
  activeModel?: string;
}

// ─── State ───

let mainWindow: BrowserWindow | null = null;
let genmatViewerWindow: BrowserWindow | null = null;

const backendState: BackendState = {
  status: 'stopped',
  port: 8000,
};

const uraniaState: UraniaState = {
  status: 'offline',
  models: [],
};

// ─── App Lifecycle ───

app.whenReady().then(() => {
  createWindow();
  // Auto-start backend
  startBackend();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow();
  }
});

app.on('before-quit', () => {
  stopBackend();
});

// ─── Window ───

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1100,
    minHeight: 700,
    title: 'MatGen',
    titleBarStyle: hiddenInsetOnMac(),
    webPreferences: {
      preload: path.join(__dirname, '../preload/index.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
    backgroundColor: '#f5f5f5',
  });

  const devServerUrl = process.env.MATGEN_DEV_SERVER_URL;
  if (devServerUrl) {
    mainWindow.loadURL(devServerUrl);
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  } else {
    mainWindow.loadFile(getRendererIndexPath());
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

function hiddenInsetOnMac(): 'hiddenInset' | 'default' {
  return process.platform === 'darwin' ? 'hiddenInset' : 'default';
}

// ─── Backend Management ───

function startBackend(): void {
  if (backendState.status === 'running' || backendState.status === 'starting') return;

  backendState.status = 'starting';
  broadcastBackendStatus();

  fetch(`http://127.0.0.1:${backendState.port}/api/health`)
    .then((r) => {
      if (r.ok) {
        backendState.status = 'running';
        backendState.error = undefined;
        broadcastBackendStatus();
        return;
      }
      spawnBackendProcess();
    })
    .catch(() => {
      spawnBackendProcess();
    });
}

function spawnBackendProcess(): void {
  if (backendState.process) return;

  // Use bundled Python first, then explicit override, then system Python.
  const pythonBin =
    getBundledPythonCommand() ||
    process.env.MATGEN_PYTHON ||
    (process.platform === 'win32' ? 'python' : 'python3');
  const bundledUraniaCommand = getBundledUraniaCommand();
  const uraniaCommand =
    process.env.MATGEN_URANIA_COMMAND ||
    process.env.LEGACY_MATGEN_URANIA_RPC_COMMAND ||
    bundledUraniaCommand ||
    '';
  const uraniaExtension = process.env.MATGEN_URANIA_EXTENSION || getBundledUraniaExtension();
  const raspa3Command = process.env.MATGEN_RASPA3_COMMAND || getBundledRaspa3Command();
  const pythonPath = extendPythonPath(process.env.PYTHONPATH, getBundledPacmofPythonPath());

  const child = spawn(pythonBin, ['-m', 'uvicorn', 'app.main:app', '--http', 'h11', '--port', String(backendState.port)], {
    cwd: getBackendPath(),
    env: {
      ...process.env,
      MATGEN_DATA_DIR: process.env.MATGEN_DATA_DIR || path.join(os.homedir(), '.matgen', 'data'),
      MATGEN_BACKEND_URL: `http://127.0.0.1:${backendState.port}`,
      ...(uraniaCommand ? { MATGEN_URANIA_COMMAND: uraniaCommand } : {}),
      ...(uraniaExtension ? { MATGEN_URANIA_EXTENSION: uraniaExtension } : {}),
      ...(raspa3Command ? { MATGEN_RASPA3_COMMAND: raspa3Command } : {}),
      ...(pythonPath ? { PYTHONPATH: pythonPath } : {}),
      MATGEN_THEORY_WORKFLOW_DIR: getBundledTheoryWorkflowPath() || '',
    },
    stdio: ['pipe', 'pipe', 'pipe'],
    detached: false,
  });

  backendState.process = child;

  child.stdout?.on('data', (data: Buffer) => {
    if (process.env.MATGEN_DEBUG_BACKEND === '1') {
      console.log('[backend]', data.toString().trim());
    }
    if (!data.toString().includes('Uvicorn running') && backendState.status === 'starting') {
      // Check for startup completion after short delay
      setTimeout(checkBackendReady, 500);
    }
  });

  child.stderr?.on('data', (data: Buffer) => {
    const msg = data.toString().trim();
    console.error('[backend:err]', msg);

    if (msg.includes('Uvicorn running on')) {
      backendState.status = 'running';
      backendState.error = undefined;
      broadcastBackendStatus();
    }
  });

  child.on('exit', (code) => {
    const prevStatus = backendState.status;
    backendState.status = 'stopped';
    backendState.process = undefined;
    if (prevStatus !== 'stopped') {
      backendState.error = code !== 0 ? `Backend exited with code ${code}` : undefined;
      broadcastBackendStatus();
    }
  });

  child.on('error', (err) => {
    backendState.status = 'error';
    backendState.error = err.message;
    broadcastBackendStatus();
  });
}

function checkBackendReady(): void {
  fetch(`http://127.0.0.1:${backendState.port}/api/health`)
    .then((r) => {
      if (r.ok) {
        backendState.status = 'running';
        backendState.error = undefined;
        broadcastBackendStatus();
      }
    })
    .catch(() => {
      // Still starting, retry later
      if (backendState.status === 'starting') {
        setTimeout(checkBackendReady, 1000);
      }
    });
}

function stopBackend(): void {
  if (backendState.process) {
    backendState.process.kill('SIGTERM');
    backendState.process = undefined;
  }
  backendState.status = 'stopped';
  broadcastBackendStatus();
}

function getBackendPath(): string {
  if (!app.isPackaged) {
    return path.join(app.getAppPath(), 'backend');
  }
  return path.join(process.resourcesPath, 'backend');
}

function getRendererIndexPath(): string {
  if (!app.isPackaged) {
    return path.join(app.getAppPath(), 'dist-renderer', 'index.html');
  }
  return path.join(process.resourcesPath, 'dist-renderer', 'index.html');
}

function getGenmatViewerIndexPath(): string {
  if (!app.isPackaged) {
    return path.join(app.getAppPath(), 'public', 'lattice-studio', 'index.html');
  }
  return path.join(process.resourcesPath, 'dist-renderer', 'lattice-studio', 'index.html');
}

function getBundledPythonCommand(): string | undefined {
  const root = app.isPackaged
    ? path.join(process.resourcesPath, 'python')
    : path.join(app.getAppPath(), 'vendor', 'python-runtime');
  const candidates = process.platform === 'win32'
    ? [path.join('Scripts', 'python.exe'), 'python.exe']
    : [path.join('bin', 'python3'), path.join('bin', 'python'), 'python3', 'python'];
  return firstExistingFile(root, candidates);
}

function getBundledUraniaCommand(): string | undefined {
  const uraniaRoot = app.isPackaged
    ? path.join(process.resourcesPath, 'urania')
    : path.join(app.getAppPath(), 'vendor', 'urania');
  const candidates = process.platform === 'win32'
    ? ['urania.exe', path.join('bin', 'urania.exe')]
    : [
        'urania',
        path.join('bin', 'urania'),
        process.platform === 'darwin' ? 'urania-darwin-arm64' : 'urania-linux-x64',
        process.platform === 'darwin' ? 'urania-macos-arm64' : 'urania-linux-amd64',
      ];

  return firstExistingFile(uraniaRoot, candidates);
}

function getBundledUraniaExtension(): string | undefined {
  const root = app.isPackaged
    ? path.join(process.resourcesPath, 'urania-extensions')
    : path.join(app.getAppPath(), 'urania-extensions');
  return firstExistingFile(root, ['urania-tools.js', 'urania-tools.ts']);
}

function getBundledRaspa3Command(): string | undefined {
  const root = app.isPackaged
    ? path.join(process.resourcesPath, 'raspa3')
    : path.join(app.getAppPath(), 'vendor', 'raspa3');
  const candidates = process.platform === 'win32'
    ? [path.join('bin', 'raspa3.exe'), 'raspa3.exe']
    : [path.join('bin', 'raspa3'), 'raspa3'];
  return firstExistingFile(root, candidates);
}

function getBundledPacmofPythonPath(): string | undefined {
  const root = app.isPackaged ? process.resourcesPath : path.join(app.getAppPath(), 'vendor');
  const pkg = path.join(root, 'pacmof');
  try {
    if (fs.existsSync(path.join(pkg, '__init__.py')) || fs.existsSync(path.join(pkg, 'pacmof.py'))) {
      return root;
    }
  } catch {
    // Ignore unreadable candidates.
  }
  return undefined;
}

function getBundledTheoryWorkflowPath(): string | undefined {
  const root = app.isPackaged
    ? path.join(process.resourcesPath, 'theory-workflow')
    : path.join(app.getAppPath(), 'vendor', 'theory-workflow');
  try {
    return fs.existsSync(root) ? root : undefined;
  } catch {
    return undefined;
  }
}

function firstExistingFile(root: string, candidates: string[]): string | undefined {
  for (const candidate of candidates) {
    const command = path.join(root, candidate);
    try {
      if (fs.existsSync(command) && fs.statSync(command).isFile()) {
        return command;
      }
    } catch {
      // Ignore unreadable candidates and continue.
    }
  }
  return undefined;
}

function extendPythonPath(existing: string | undefined, extra: string | undefined): string | undefined {
  if (!extra) return existing;
  if (!existing) return extra;
  return existing.split(path.delimiter).includes(extra) ? existing : `${extra}${path.delimiter}${existing}`;
}

function broadcastBackendStatus(): void {
  mainWindow?.webContents.send('backend:status-change', backendState.status);
}

async function waitForBackendReady(timeoutMs: number): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const resp = await fetch(`http://127.0.0.1:${backendState.port}/api/health`);
      if (resp.ok) {
        backendState.status = 'running';
        backendState.error = undefined;
        broadcastBackendStatus();
        return;
      }
    } catch {
      // Backend is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 300));
  }
  throw new Error(`Backend did not become ready within ${Math.round(timeoutMs / 1000)}s`);
}

// ─── IPC Handlers ───

ipcMain.handle('file:open-dialog', async (_, options) => {
  const result = await dialog.showOpenDialog(mainWindow!, options);
  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle('file:save-dialog', async (_, options) => {
  const result = await dialog.showSaveDialog(mainWindow!, options);
  return result.canceled ? null : result.filePath;
});

ipcMain.handle('file:read-text', async (_, filePath: string) => {
  const buffer = await fs.promises.readFile(filePath);
  return buffer.toString('utf-8');
});

ipcMain.handle('file:write-text', async (_, filePath: string, content: string) => {
  await fs.promises.writeFile(filePath, content, 'utf-8');
});

ipcMain.handle('backend:status', () => backendState.status);

ipcMain.handle('backend:start', () => {
  startBackend();
});

ipcMain.handle('backend:stop', () => {
  stopBackend();
});

ipcMain.handle('app:version', () => app.getVersion());

ipcMain.handle('app:quit', () => {
  app.quit();
});

type GenMatViewerPayload = {
  structureId?: string;
  projectId?: string;
  fileName?: string;
  sessionId?: string;
  locale?: 'zh-CN' | 'en-US' | 'ja-JP';
  themeMode?: 'light' | 'dark' | 'auto';
  resolvedTheme?: 'light' | 'dark';
};

ipcMain.handle('viewer:open-genmat', async (_e, payload?: GenMatViewerPayload) => {
  if (backendState.status !== 'running') {
    startBackend();
    await waitForBackendReady(15000);
  }

  const query = new URLSearchParams();
  if (payload?.structureId) {
    query.set('structureUrl', `http://127.0.0.1:${backendState.port}/api/structures/${encodeURIComponent(payload.structureId)}/cif`);
    query.set('structureId', payload.structureId);
  }
  if (payload?.projectId) {
    query.set('projectId', payload.projectId);
  }
  if (payload?.fileName) {
    query.set('fileName', payload.fileName);
  }
  if (payload?.sessionId) {
    query.set('sessionId', payload.sessionId);
  }
  if (payload?.locale) {
    query.set('locale', payload.locale);
  }
  if (payload?.themeMode) {
    query.set('themeMode', payload.themeMode);
  }
  if (payload?.resolvedTheme) {
    query.set('resolvedTheme', payload.resolvedTheme);
  }
  query.set('backendBase', `http://127.0.0.1:${backendState.port}`);
  const isDarkViewer = payload?.resolvedTheme === 'dark';

  if (genmatViewerWindow && !genmatViewerWindow.isDestroyed()) {
    genmatViewerWindow.focus();
  } else {
    genmatViewerWindow = new BrowserWindow({
      width: 1440,
      height: 960,
      minWidth: 1100,
      minHeight: 760,
      title: 'GenMat Viewer',
      titleBarStyle: hiddenInsetOnMac(),
      titleBarOverlay: process.platform === 'darwin' ? {
        height: 28,
        color: '#00000000',
        symbolColor: isDarkViewer ? '#f5f7fb' : '#171b25',
      } : undefined,
      webPreferences: {
        contextIsolation: true,
        nodeIntegration: false,
        sandbox: true,
      },
      backgroundColor: isDarkViewer ? '#101216' : '#f6f7f9',
    });
    genmatViewerWindow.on('closed', () => {
      genmatViewerWindow = null;
    });
  }

  await genmatViewerWindow.loadFile(getGenmatViewerIndexPath(), {
    query: Object.fromEntries(query.entries()),
  });
  return true;
});

// ─── Urania Runtime IPC ───

ipcMain.handle('urania:sync-models', async (_e, providers: Record<string, unknown>, _modelsPath?: string) => {
  uraniaState.status = 'starting';

  // Sync model list from backend
  try {
    if (backendState.status !== 'running') {
      startBackend();
      await waitForBackendReady(15000);
    }
    const resp = await fetch(`http://127.0.0.1:${backendState.port}/api/agent/models`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ providers }),
    });
    if (resp.ok) {
      const data = await resp.json();
      uraniaState.models = data.models || [];
      uraniaState.status = 'online';
    } else {
      uraniaState.status = 'error';
    }
  } catch {
    uraniaState.status = 'error';
  }

  return uraniaState.models;
});

/**
 * Core: Run a Urania agent session.
 *
 * The main process receives a run request, forwards it to the backend,
 * then streams events back to the frontend through translated, stable events.
 */
ipcMain.handle('urania:run', async (_e, request: { sessionId: string; message: string; context: Record<string, unknown> }) => {
  try {
    if (backendState.status !== 'running') {
      startBackend();
      await waitForBackendReady(15000);
    }

    const resp = await fetch(`http://127.0.0.1:${backendState.port}/api/agent/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });

    if (!resp.ok || !resp.body) {
      mainWindow?.webContents.send('urania:event', {
        type: 'error',
        payload: { code: 'RUN_FAILED', message: `Urania run failed: ${resp.statusText}` },
      });
      return;
    }

    // Stream SSE-style events from backend
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let sawSessionDone = false;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (!line.trim() || !line.startsWith('data:')) continue;
        try {
          const rawEvent = JSON.parse(line.slice(5).trim());
          const frontendEvent = translateUraniaEvent(rawEvent);
          if (frontendEvent) {
            if (frontendEvent.type === 'session-done') sawSessionDone = true;
            mainWindow?.webContents.send('urania:event', frontendEvent);
          }
        } catch {
          // Skip malformed event lines
        }
      }
    }

    if (!sawSessionDone) {
      mainWindow?.webContents.send('urania:event', {
        type: 'session-done',
        payload: { sessionId: request.sessionId, summary: 'Session completed' },
      });
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : 'Unknown error';
    mainWindow?.webContents.send('urania:event', {
      type: 'error',
      payload: { code: 'PI_ERROR', message: msg },
    });
  }
});

/**
 * Translate raw Urania/backend events into stable frontend-facing events.
 *
 * This is THE critical adapter layer. Frontend never sees raw Urania events.
 */
function translateUraniaEvent(raw: Record<string, unknown>): UraniaFrontendEvent | null {
  const eventType = raw.type as string;

  switch (eventType) {
    case 'text_delta':
      return {
        type: 'text-delta',
        payload: {
          text: (raw.text as string) || '',
          messageId: (raw.message_id as string) || '',
        },
      };

    case 'text_done':
      return {
        type: 'text-done',
        payload: { messageId: (raw.message_id as string) || '' },
      };

    case 'reasoning_delta':
      return {
        type: 'reasoning-delta',
        payload: {
          text: (raw.text as string) || '',
          messageId: (raw.message_id as string) || '',
        },
      };

    case 'reasoning_done':
      return {
        type: 'reasoning-done',
        payload: { messageId: (raw.message_id as string) || '' },
      };

    case 'tool_call':
      return {
        type: 'tool-call',
        payload: {
          callId: (raw.call_id as string) || '',
          toolName: (raw.tool_name as string) || 'unknown',
          params: (raw.params as Record<string, unknown>) || {},
          status: (raw.requires_confirmation ? 'waiting_confirmation' : 'preparing'),
          riskLevel: ((raw.risk_level as string) || 'safe') as 'safe' | 'medium' | 'high',
          requiresConfirmation: Boolean(raw.requires_confirmation),
        },
      };

    case 'tool_result':
      return {
        type: 'tool-result',
        payload: {
          callId: (raw.call_id as string) || '',
          toolName: (raw.tool_name as string) || '',
          status: ((raw.status as string) || 'completed') as 'completed' | 'failed' | 'rejected',
          result: raw.result,
          error: (raw.error as string) || undefined,
          artifact: raw.artifact as ArtifactInfo | undefined,
          durationMs: (raw.duration_ms as number) || 0,
        },
      };

    case 'workflow_patch':
      return {
        type: 'workflow-patch',
        payload: {
          workflowId: (raw.workflow_id as string) || '',
          stepId: (raw.step_id as string) || '',
          stepName: (raw.step_name as string) || '',
          status: ((raw.status as string) || 'waiting') as 'waiting' | 'running' | 'completed' | 'needs_confirmation' | 'failed',
          progress: (raw.progress as number) ?? undefined,
          detail: (raw.detail as string) || undefined,
        },
      };

    case 'loop_patch':
      return {
        type: 'loop-patch',
        payload: {
          sessionId: (raw.session_id as string) || '',
          phase: (raw.phase as string) || 'plan',
          iteration: Number(raw.iteration ?? 0),
          cycle: raw.cycle === undefined || raw.cycle === null ? undefined : Number(raw.cycle),
          budget: (raw.budget as Record<string, unknown>) || {},
          pendingAction: (raw.pending_action as string) || undefined,
          stopReason: (raw.stop_reason as string) || undefined,
          detail: (raw.detail as string) || undefined,
        },
      };

    case 'memory_write':
      return {
        type: 'memory-write',
        payload: {
          memoryId: (raw.memory_id as string) || '',
          memoryType: (raw.memory_type as string) || '',
          title: (raw.title as string) || '',
          status: (raw.status as string) || 'created',
          reversible: raw.reversible !== false,
        },
      };

    case 'confirmation_required':
      return {
        type: 'confirmation-required',
        payload: {
          callId: (raw.call_id as string) || '',
          toolName: (raw.tool_name as string) || '',
          description: (raw.description as string) || '',
          riskLevel: ((raw.risk_level as string) || 'medium') as 'medium' | 'high',
          params: (raw.params as Record<string, unknown>) || {},
          timeoutSec: (raw.timeout_sec as number) || undefined,
        },
      };

    case 'agent_error':
    case 'subagent_result':
      return {
        type: 'subagent-result',
        payload: {
          callId: (raw.call_id as string) || '',
          subagentName: (raw.subagent_name as string) || '',
          status: ((raw.status as string) || 'completed') as 'completed' | 'failed',
          result: raw.result as Record<string, unknown> | undefined,
          error: (raw.error as string) || undefined,
          durationMs: (raw.duration_ms as number) || 0,
        },
      };

    case 'error':
      return {
        type: 'error',
        payload: {
          code: (raw.code as string) || 'PI_ERROR',
          message: (raw.message as string) || (raw.error as string) || 'Unknown error',
        },
      };

    case 'session_done':
      return {
        type: 'session-done',
        payload: {
          sessionId: (raw.session_id as string) || '',
          summary: (raw.summary as string) || '',
        },
      };

    default:
      console.warn('[urania:bridge] Unhandled raw event type:', eventType);
      return null;
  }
}

// Reuse ArtifactInfo from the type definitions above
interface ArtifactInfo {
  id: string;
  name: string;
  type: string;
  size: number;
  path: string;
  modifiedAt: number;
}

interface UraniaFrontendEvent {
  type: string;
  payload: Record<string, unknown>;
}

// ─── Confirmation Flow ───

ipcMain.handle('urania:confirm', async (_e, callId: string, action: 'approved' | 'rejected') => {
  try {
    const resp = await fetch(`http://127.0.0.1:${backendState.port}/api/tools/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ callId, action }),
    });
    return resp.ok ? await resp.json() : false;
  } catch {
    return false;
  }
});

// ─── Events Broadcast ───

ipcMain.handle('events:broadcast', async (_e, event: Record<string, unknown>) => {
  mainWindow?.webContents.send('matgen:event', event);
});
