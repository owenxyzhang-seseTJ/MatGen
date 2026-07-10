# MatGen

MatGen is a computational materials workbench with a React interface, an Electron desktop shell, a FastAPI backend, and the Urania harness for tool-driven materials workflows.

## Design Methodology

MatGen is designed around a practical idea: computational materials research is rarely a single command. It is a chain of structure preparation, parameter selection, input generation, remote execution, log inspection, result parsing, and scientific judgment. The Urania harness treats this chain as an auditable workflow instead of a one-shot chat response.

The core methodology has six parts:

- Domain-first harness: the agent is wrapped by materials-specific tools, schemas, risk policies, and workflow templates, so model output is converted into inspectable actions.
- Backend as source of truth: FastAPI owns tool execution, confirmations, persistence, artifact paths, project state, and security-sensitive operations.
- Artifact-first computation: CIF edits, simulation inputs, job packages, parsed tables, and reports are saved as files or database records rather than hidden inside chat text.
- Human-in-the-loop risk control: SSH, Slurm submission, destructive edits, high-cost calculations, and private credentials are routed through backend checks and confirmation flows.
- Multi-engine workflow design: RASPA3, VASP, CP2K, LAMMPS, Gaussian, PACMOF, Packmol, and HPC utilities are exposed through a unified project workflow.
- Portable public setup: startup scripts prepare Node and Python dependencies, while runtime paths can be overridden through environment variables on macOS, Linux, and Windows.

## Detailed Functions

- Structure workspace: import CIF files, parse structures, inspect unit cells, edit atoms, create versioned CIF outputs, and open the GenMat Viewer for interactive visualization.
- Structure generation: build crystals, amorphous cells, slabs, molecules, interfaces, and packed host-guest systems.
- Urania agent workflow: route natural-language requests into tool calls, track session events, collect artifacts, and summarize next steps without inventing computational results.
- Computational preparation: generate editable inputs for RASPA3 adsorption, VASP adsorption-energy workflows, CP2K periodic calculations, LAMMPS simulations, and Gaussian jobs.
- Local utilities: assign PACMOF charges, prepare packing resources, parse output files, calculate adsorption energies, and package reproducible job folders.
- HPC operation: configure SSH hosts, test connections, submit Slurm jobs, poll status, cancel jobs, and fetch remote outputs.
- Literature and recipe extraction: import PDFs, extract computational parameters, convert literature methods into reusable compute recipes, and attach them to projects.
- Project memory: store project notes, generated recipes, plans, artifacts, and reusable decisions so later sessions can reuse prior context.
- Model/provider settings: register OpenAI-compatible providers, choose model defaults, encrypt API keys at rest, and keep model configuration outside source control.
- Observability and safety: record workflow events, enforce activation and body-size limits, and keep local secrets in ignored configuration files.

## 设计方法论

MatGen 的设计出发点是：计算材料研究不是一句提示词，也不是一个黑箱按钮，而是一条可检查、可复用、可回溯的计算链。Urania harness 的作用，是把模型的推理能力约束在材料计算工具、风险策略、结构文件和工作流产物之内。

核心方法论包括：

- 领域优先的 harness：先定义材料计算任务、工具 schema、风险等级和工作流模板，再让模型在这些边界内调度工具。
- 后端作为事实源：FastAPI 统一负责工具执行、确认机制、持久化、文件路径、项目状态和敏感操作。
- 产物优先：CIF 修改、输入文件、HPC 作业包、解析表格和报告都落成可追踪产物，而不是只停留在聊天记录里。
- 人在回路中：SSH、Slurm 提交、覆盖性编辑、高成本计算和私密凭据相关操作都进入确认和风险检查流程。
- 多计算引擎统一：RASPA3、VASP、CP2K、LAMMPS、Gaussian、PACMOF、Packmol 与 HPC 工具被组织成统一项目工作流。
- 可下载运行：macOS/Linux/Windows 都提供启动路径；缺失 Python backend 环境时脚本会自动创建 `.venv`。

## 详细功能

- 结构工作台：导入 CIF、解析晶胞、查看结构、选择/编辑原子、生成版本化 CIF，并打开 GenMat Viewer 做交互式可视化。
- 结构构建：生成晶体、非晶胞、slab、分子、界面模型，以及 host-guest packing 体系。
- Urania agent 工作流：把自然语言需求转成工具调用，追踪 session 事件，收集 artifacts，并基于真实返回结果给出下一步建议。
- 计算输入准备：生成 RASPA3 吸附、VASP 吸附能、CP2K 周期计算、LAMMPS 模拟、Gaussian 任务的可编辑输入。
- 本地计算工具：PACMOF 电荷分配、Packmol packing、输出文件解析、吸附能计算、可复现作业目录打包。
- HPC 操作：配置 SSH 主机、测试连接、提交 Slurm、轮询任务、取消任务、拉取输出。
- 文献与 recipe：导入 PDF，提取计算参数，把文献方法转成可复用 compute recipe，并关联到项目。
- 项目记忆：保存项目 notes、recipes、plans、artifacts 和可复用决策，让后续 session 能继承上下文。
- 模型配置：支持 OpenAI-compatible provider，设置默认模型，加密保存 API key，并避免密钥进入源码仓库。
- 可观测与安全：记录工作流事件，限制请求体大小，启用 activation 机制，并通过 `.gitignore` 排除本地私密配置。

## 設計思想

MatGen は、材料計算を一回限りのチャットではなく、構造準備、入力生成、ジョブ実行、ログ確認、結果解析、研究者判断からなる追跡可能なワークフローとして扱います。Urania harness は、モデルの出力を材料計算用のツール、スキーマ、確認フロー、成果物に接続するための実行層です。

主な設計方針：

- ドメイン優先の harness: 材料計算タスク、ツール schema、リスク分類、ワークフローテンプレートを先に定義し、その範囲でモデルに実行させます。
- バックエンドを信頼できる状態管理層にする: FastAPI がツール実行、確認、永続化、ファイルパス、プロジェクト状態、機密操作を管理します。
- 成果物中心: CIF 編集、入力ファイル、HPC ジョブパッケージ、解析テーブル、レポートを追跡可能なファイルまたは DB レコードとして保存します。
- Human-in-the-loop: SSH、Slurm 投稿、破壊的編集、高コスト計算、秘密情報に関わる操作は確認フローを通します。
- 複数エンジン統合: RASPA3、VASP、CP2K、LAMMPS、Gaussian、PACMOF、Packmol、HPC ユーティリティを一つのプロジェクトワークフローにまとめます。
- ダウンロード後に動く構成: macOS/Linux/Windows 用の起動スクリプトを用意し、Python backend が不足する場合は `.venv` を自動作成します。

## 詳細機能

- 構造ワークスペース: CIF のインポート、構造解析、単位格子表示、原子編集、バージョン付き CIF 出力、GenMat Viewer による可視化。
- 構造生成: 結晶、アモルファスセル、slab、分子、界面、host-guest packing モデルの作成。
- Urania agent ワークフロー: 自然言語要求をツール呼び出しへ変換し、session event、artifact、次のステップを管理します。
- 計算入力作成: RASPA3 吸着、VASP 吸着エネルギー、CP2K 周期計算、LAMMPS、Gaussian の入力を生成します。
- ローカル計算補助: PACMOF 電荷、Packmol packing、出力解析、吸着エネルギー計算、再現可能なジョブフォルダ作成。
- HPC 操作: SSH ホスト設定、接続テスト、Slurm 投稿、状態監視、キャンセル、結果取得。
- 文献と recipe: PDF をインポートし、計算条件を抽出し、文献手法を再利用可能な compute recipe に変換します。
- プロジェクト記憶: notes、recipes、plans、artifacts、再利用可能な判断を保存し、後続 session で利用できます。
- モデル設定: OpenAI-compatible provider、デフォルトモデル、API key の暗号化保存に対応します。
- 安全性と観測性: workflow event、activation、body-size limit、ローカル秘密情報の除外を扱います。

## Agent Core Architecture

MatGen's agent core is a turn-based, event-driven system where the backend owns tool execution, confirmation, persistence, and memory — while the planner (LLM, Pi, Urania, or mock) owns only planning.

### Unified Planner Interface

All planners implement `UraniaPlanner` with three async generator methods:

- `plan(session_id, user_message, context)` — initial planning for a turn
- `continue_after_tools(session_id, user_message, context, tool_results)` — continue the loop after tool observations (default: reconstructs continuation prompt and calls `plan`)
- `summarize_tool_results(session_id, user_message, context, tool_results)` — terminal summary when budget is exhausted

Runtime selection via `MATGEN_AGENT_RUNTIME=auto|pi|urania|llm|mock` with auto-detection order and legacy env var aliases (`MATGEN_URANIA_COMMAND`, `TCLAW_PI_COMMAND`, etc.).

### Plan-Act-Observe Loop (`_run_loop`)

The shared `_run_loop` method encapsulates the entire bounded loop:

1. **Plan**: Call planner (`plan` or `continue_after_tools`) → stream `ToolCallEvent` / `TextDeltaEvent` / `SessionDoneEvent`
2. **Act**: For each `ToolCallEvent` — check budget, execute tool (with retry, timeout, risk assessment), emit `ToolResultEvent` or `ConfirmationRequiredEvent`
3. **Observe**: Feed tool results back to planner via `continue_after_tools`; repeat until budget exhausted or planner signals done
4. **Summarize**: When budget exhausted, switch to `summarize_tool_results` for terminal answer

Budget is **per-turn** (`maxToolCallsPerTurn`, default 5), not per-session. Loop detection warns at 3 repeated calls and stops at 5. Checkpoints are saved after each tool execution for crash recovery.

### Tool-Call State Machine

```
planned → waiting_confirmation → approved → running → completed / failed
                                    ↓
                              rejected / expired / cancelled
```

Confirmation resolution is transactional: `resolve_tool_confirmation()` uses `BEGIN IMMEDIATE` with conditional `WHERE call_id=? AND session_id=? AND status='waiting_confirmation'`, preventing replay attacks and race conditions. The `ToolPolicyPipeline` cache skips confirmation for recently-approved identical tool+params combinations within a TTL window.

### Turn-Based API & Event Envelopes

```
POST /api/agent/sessions/{sessionId}/turns              → create turn
GET  /api/agent/sessions/{sessionId}/turns/{turnId}/events?after={seq}  → SSE stream
POST /api/agent/sessions/{sessionId}/turns/{turnId}/confirmations/{callId}  → approve/reject
POST /api/agent/sessions/{sessionId}/turns/{turnId}/cancel              → cancel turn
```

Every event is wrapped in an envelope with `sessionId`, `turnId`, and monotonic `sequence`. Events are replayable via the `after` cursor parameter. One active turn per session is enforced by a DB constraint.

Legacy endpoints (`/api/agent/run`, `/api/agent/resume`, `/api/tools/confirm`) are preserved with `Deprecation: true` headers.

### Memory Evidence Ledger

Memories are not trusted by default. The `memory_evidence` table links each memory to turns, tool calls, artifacts, and experiments:

- **Draft memories** (tier=`working`, status=`draft`, confidence=0.35) are created by `SaveMemoryTool`
- **Evidence deduplication**: confidence is recomputed from deduplicated evidence per turn
- **Consolidation**: requires 2+ distinct source sessions/experiments; idempotent via evidence_id subset check
- **Context injection**: archived/superseded memories are excluded; CJK-aware ranking prioritizes memories matching the current user message

### Research Evidence Chain

The research runtime validates all evidence server-side:

- Client-supplied `success`/`score`/`metrics` are **never trusted** — only `evidenceRefs` (callIds/artifactIds) are validated against the DB
- Cross-run node dispatch is rejected (a node from run-A cannot be dispatched in run-B)
- **Best-practice promotion** requires 2+ independent verified experiments (distinct callIds with `completed` status)
- Dispatch without evidence sets node status to `pending_evidence` (no memory promotion)
- Research conflicts (same route, different outcomes) record `research_conflict` memories

### Frontend Agent Transport

The unified `agentTransport.ts` provides four operations:

- `createAgentTurn` — POST to create a new turn
- `streamAgentTurn` — SSE subscription with sequence-based dedup and retry
- `resolveTurnConfirmation` — POST to approve/reject a tool confirmation
- `cancelAgentTurn` — POST to cancel an active turn

The Zustand `agentSessionStore` tracks `activeTurnId` / `lastEventSequence` for event ordering. `dispatchEvent.ts` maps event types to store mutations (tool calls, artifacts, confirmations, workflow patches, memory writes).

### Schema Migrations

Transactional, numbered migrations with backup/rollback:

1. `agent_turns` + `tool_calls` state machine tables
2. Memory field normalization + `memory_evidence` table
3. One-active-turn constraint + event sequence uniqueness

```mermaid
flowchart LR
    U["User"] --> UI["MatGen UI<br/>React + Electron"]
    UI --> AT["AgentTransport<br/>createAgentTurn / streamAgentTurn"]
    AT --> API["FastAPI Backend<br/>Turn-based API"]
    API --> H["AgentHarness<br/>_run_loop"]
    H --> P["Planner<br/>Pi / Urania / LLM / Mock"]
    H --> T["Tool Registry<br/>Structure / Compute / SSH / Memory"]
    API --> DB["SQLite<br/>tool_calls / memory_evidence / agent_turns"]
    T --> E1["VASP / CP2K / LAMMPS / Gaussian"]
    T --> E2["RASPA3 / PACMOF / Packmol"]
    T --> J["SSH / Slurm HPC"]
```

```mermaid
flowchart TD
    A["User sends message"] --> B["createAgentTurn"]
    B --> C["_run_loop: plan phase"]
    C --> D{"Planner requests tool?"}
    D -->|"Yes"| E["Execute tool<br/>(risk check → confirm? → run)"]
    E --> F["Persist result + checkpoint"]
    F --> G{"Budget remaining?"}
    G -->|"Yes"| H["_run_loop: observe → continue_after_tools"]
    H --> D
    G -->|"No"| I["summarize_tool_results"]
    D -->|"No"| I
    I --> J["Memory writes + belief update"]
    J --> K["session_done event"]
```

## Agent Core 架构

MatGen 的 agent 核心是一个基于 turn 的事件驱动系统：后端拥有工具执行、确认、持久化和记忆，而 planner（LLM / Pi / Urania / Mock）只负责规划。

### 统一 Planner 接口

所有 planner 实现 `UraniaPlanner`，提供三个 async generator 方法：

- `plan(session_id, user_message, context)` — turn 的初始规划
- `continue_after_tools(session_id, user_message, context, tool_results)` — 工具观察后继续循环（默认：重建 continuation prompt 并调用 `plan`）
- `summarize_tool_results(session_id, user_message, context, tool_results)` — budget 耗尽时的终局总结

运行时选择：`MATGEN_AGENT_RUNTIME=auto|pi|urania|llm|mock`，支持自动检测顺序和旧环境变量别名。

### Plan-Act-Observe 循环（`_run_loop`）

共享的 `_run_loop` 方法封装了完整的受限循环：

1. **Plan**：调用 planner（`plan` 或 `continue_after_tools`）→ 流式产出 `ToolCallEvent` / `TextDeltaEvent` / `SessionDoneEvent`
2. **Act**：对每个 `ToolCallEvent` — 检查 budget、执行工具（含重试、超时、风险评估）、产出 `ToolResultEvent` 或 `ConfirmationRequiredEvent`
3. **Observe**：将工具结果通过 `continue_after_tools` 反馈给 planner；重复直到 budget 耗尽或 planner 发出 done
4. **Summarize**：budget 耗尽时切换到 `summarize_tool_results` 给出终局回答

Budget 是 **turn 级别**的（`maxToolCallsPerTurn`，默认 5），不跨 turn 累计。循环检测在 3 次重复调用时警告、5 次时停止。每次工具执行后保存 checkpoint 用于崩溃恢复。

### 工具调用状态机

```
planned → waiting_confirmation → approved → running → completed / failed
                                    ↓
                              rejected / expired / cancelled
```

确认解析是事务化的：`resolve_tool_confirmation()` 使用 `BEGIN IMMEDIATE` 加条件 `WHERE call_id=? AND session_id=? AND status='waiting_confirmation'`，防止重放攻击和竞态条件。`ToolPolicyPipeline` 缓存可在 TTL 窗口内跳过最近已批准的相同工具+参数组合的确认。

### Turn-based API 与事件 Envelope

```
POST /api/agent/sessions/{sessionId}/turns              → 创建 turn
GET  /api/agent/sessions/{sessionId}/turns/{turnId}/events?after={seq}  → SSE 流
POST /api/agent/sessions/{sessionId}/turns/{turnId}/confirmations/{callId}  → 批准/拒绝
POST /api/agent/sessions/{sessionId}/turns/{turnId}/cancel              → 取消 turn
```

每个事件包装在 envelope 中，包含 `sessionId`、`turnId` 和单调递增的 `sequence`。事件可通过 `after` 游标参数重放。每个 session 只允许一个活跃 turn（DB 约束强制）。

旧端点（`/api/agent/run`、`/api/agent/resume`、`/api/tools/confirm`）保留并添加 `Deprecation: true` header。

### 记忆证据账本

记忆默认不被信任。`memory_evidence` 表将每条记忆关联到 turn、工具调用、artifact 和实验：

- **草稿记忆**（tier=`working`，status=`draft`，confidence=0.35）由 `SaveMemoryTool` 创建
- **证据去重**：置信度从每个 turn 去重后的证据重新计算
- **合并**：需要 2+ 个不同来源 session/实验；通过 evidence_id 子集检查实现幂等
- **上下文注入**：archived/superseded 记忆被排除；CJK 感知排序优先匹配当前用户消息的记忆

### Research 证据链

Research runtime 在服务端验证所有证据：

- 客户端提供的 `success`/`score`/`metrics` **从不被信任** — 只验证 `evidenceRefs`（callIds/artifactIds） against DB
- 跨 run 的 node dispatch 被拒绝（run-A 的 node 不能在 run-B 中 dispatch）
- **Best-practice 提升**需要 2+ 个独立验证实验（不同 callIds，`completed` 状态）
- 无证据的 dispatch 将 node 状态设为 `pending_evidence`（不提升记忆）
- Research 冲突（相同路线，不同结果）记录 `research_conflict` 记忆

### 前端 Agent Transport

统一的 `agentTransport.ts` 提供四个操作：

- `createAgentTurn` — POST 创建新 turn
- `streamAgentTurn` — SSE 订阅，基于 sequence 去重和重试
- `resolveTurnConfirmation` — POST 批准/拒绝工具确认
- `cancelAgentTurn` — POST 取消活跃 turn

Zustand `agentSessionStore` 跟踪 `activeTurnId` / `lastEventSequence` 用于事件排序。`dispatchEvent.ts` 将事件类型映射到 store 变更（工具调用、artifact、确认、workflow patch、记忆写入）。

### Schema Migration

事务化、编号的 migration，支持备份/回滚：

1. `agent_turns` + `tool_calls` 状态机表
2. 记忆字段标准化 + `memory_evidence` 表
3. 单活跃 turn 约束 + 事件 sequence 唯一性

## 中文

### 环境要求

- macOS: 推荐 Node.js 20+、npm 10+。仓库包含 macOS arm64 的 Urania runtime 和部分计算资源。
- Windows: 推荐 Windows 10/11、Node.js 20+、Python 3.10+、PowerShell 5+。Windows 端需要用 `MATGEN_URANIA_COMMAND` 指向一个 Windows 可执行的 Urania runtime。
- Git LFS: PACMOF 模型权重通过 Git LFS 管理。首次 clone 后建议运行 `git lfs pull`。
- Python: 如果内置 runtime 在当前机器不可用，启动脚本会自动创建 `.venv` 并安装 `backend/requirements.txt`。
- 可选计算软件: VASP、CP2K、LAMMPS、Gaussian、Slurm/HPC 环境按实际任务配置；没有这些软件时，仍可使用结构查看、输入文件生成、文献/配方解析等功能。

### macOS 快速启动

```bash
npm run setup
npm run dev:web
```

桌面模式：

```bash
npm run setup
npm run dev
```

### Windows 快速启动

在 PowerShell 中运行：

```powershell
npm run setup:win
npm run dev:web:win
```

如果你已经有 Windows 版 Urania runtime：

```powershell
$env:MATGEN_URANIA_COMMAND="C:\path\to\urania.exe"
npm run dev:web:win
```

桌面模式可以分别启动后端和 Electron：

```powershell
npm run dev:backend:win
npm run dev:win
```

### 常用命令

```bash
npm run setup          # macOS/Linux: install Node deps, create backend/.env, prepare Python backend
npm run setup:win      # Windows: same setup flow through PowerShell
npm run dev:web        # macOS/Linux: backend + browser frontend
npm run dev:web:win    # Windows: backend + browser frontend
npm run dev            # macOS/Linux: renderer + Electron desktop shell
npm run build          # TypeScript + Vite production build
npm run doctor         # macOS/Linux: environment check and build
npm run doctor:win     # Windows: environment check and build
make test              # 运行全部测试（backend pytest + compileall + frontend vitest + build）
make pycheck           # Python 编译检查（compileall）
```

### 配置

复制或编辑 `backend/.env`。常用变量：

```env
MATGEN_DATA_DIR=~/.matgen/data
MATGEN_BACKEND_HOST=127.0.0.1
MATGEN_BACKEND_PORT=8000
MATGEN_URANIA_COMMAND=/absolute/path/to/urania
MATGEN_URANIA_EXTENSION=/absolute/path/to/urania-tools.js
MATGEN_RASPA3_COMMAND=/absolute/path/to/raspa3
MATGEN_AGENT_RUNTIME=auto          # auto|pi|urania|llm|mock
MATGEN_DEFAULT_PROVIDER=
MATGEN_DEFAULT_MODEL=
```

模型和 API key 可以在应用的设置页中配置；后端会加密保存模型密钥。不要把 `backend/.env`、`.venv/`、`node_modules/` 或个人 SSH/API 配置提交到仓库。

### 故障排查

- `tsc: command not found`: 先运行 `npm install` 或 `npm run setup`。
- 后端缺 Python 包: 运行 `npm run setup` 或 `npm run setup:win`，脚本会创建 `.venv`。
- Windows 无法调用 Urania: 设置 `MATGEN_URANIA_COMMAND` 到 Windows 可执行文件。
- 端口被占用: 设置 `MATGEN_BACKEND_PORT=8010`，同时前端 API 地址可用 `VITE_MATGEN_API_BASE=http://127.0.0.1:8010/api` 覆盖。
- 检查整体环境: 运行 `npm run doctor` 或 `npm run doctor:win`。

## English

### Requirements

- macOS: Node.js 20+ and npm 10+ are recommended. The repository includes a macOS arm64 Urania runtime and selected computational resources.
- Windows: Windows 10/11, Node.js 20+, Python 3.10+, and PowerShell 5+ are recommended. Set `MATGEN_URANIA_COMMAND` to a Windows-compatible Urania runtime.
- Git LFS: PACMOF model weights are stored with Git LFS. After the first clone, run `git lfs pull`.
- Python: If the bundled runtime is not usable on the current machine, the backend script creates `.venv` and installs `backend/requirements.txt`.
- Optional scientific software: VASP, CP2K, LAMMPS, Gaussian, and Slurm/HPC access are only required for workflows that execute those engines.

### macOS Quick Start

```bash
npm run setup
npm run dev:web
```

Desktop mode:

```bash
npm run setup
npm run dev
```

### Windows Quick Start

Run in PowerShell:

```powershell
npm run setup:win
npm run dev:web:win
```

With a Windows Urania runtime:

```powershell
$env:MATGEN_URANIA_COMMAND="C:\path\to\urania.exe"
npm run dev:web:win
```

For desktop mode, start the backend and Electron shell:

```powershell
npm run dev:backend:win
npm run dev:win
```

### Configuration

Edit `backend/.env` after setup. Common settings:

```env
MATGEN_DATA_DIR=~/.matgen/data
MATGEN_BACKEND_HOST=127.0.0.1
MATGEN_BACKEND_PORT=8000
MATGEN_URANIA_COMMAND=/absolute/path/to/urania
MATGEN_URANIA_EXTENSION=/absolute/path/to/urania-tools.js
MATGEN_RASPA3_COMMAND=/absolute/path/to/raspa3
MATGEN_AGENT_RUNTIME=auto          # auto|pi|urania|llm|mock
MATGEN_DEFAULT_PROVIDER=
MATGEN_DEFAULT_MODEL=
```

Model providers and API keys can also be configured from the app settings page. Keys are stored by the backend with encryption. Do not commit `backend/.env`, `.venv/`, `node_modules/`, SSH keys, API keys, or local machine paths.

### Troubleshooting

- `tsc: command not found`: run `npm install` or `npm run setup`.
- Missing backend Python packages: run `npm run setup` or `npm run setup:win`.
- Urania does not start on Windows: set `MATGEN_URANIA_COMMAND` to a Windows executable.
- Port conflict: set `MATGEN_BACKEND_PORT=8010` and, if needed, set `VITE_MATGEN_API_BASE=http://127.0.0.1:8010/api`.
- Full check: run `npm run doctor` or `npm run doctor:win`.

## 日本語

### 必要環境

- macOS: Node.js 20+ と npm 10+ を推奨します。このリポジトリには macOS arm64 用の Urania runtime と一部の計算リソースが含まれています。
- Windows: Windows 10/11、Node.js 20+、Python 3.10+、PowerShell 5+ を推奨します。Windows では `MATGEN_URANIA_COMMAND` に Windows 用 Urania runtime のパスを指定してください。
- Git LFS: PACMOF のモデル重みは Git LFS で管理されています。初回 clone 後に `git lfs pull` を実行してください。
- Python: 同梱 runtime が使えない場合、起動スクリプトが `.venv` を作成し、`backend/requirements.txt` を自動でインストールします。
- 任意の計算ソフト: VASP、CP2K、LAMMPS、Gaussian、Slurm/HPC は、それらを実行するワークフローでのみ必要です。

### macOS クイックスタート

```bash
npm run setup
npm run dev:web
```

デスクトップモード：

```bash
npm run setup
npm run dev
```

### Windows クイックスタート

PowerShell で実行します：

```powershell
npm run setup:win
npm run dev:web:win
```

Windows 用 Urania runtime がある場合：

```powershell
$env:MATGEN_URANIA_COMMAND="C:\path\to\urania.exe"
npm run dev:web:win
```

デスクトップモードでは、バックエンドと Electron を起動します：

```powershell
npm run dev:backend:win
npm run dev:win
```

### 設定

セットアップ後に `backend/.env` を編集します。主な環境変数：

```env
MATGEN_DATA_DIR=~/.matgen/data
MATGEN_BACKEND_HOST=127.0.0.1
MATGEN_BACKEND_PORT=8000
MATGEN_URANIA_COMMAND=/absolute/path/to/urania
MATGEN_URANIA_EXTENSION=/absolute/path/to/urania-tools.js
MATGEN_RASPA3_COMMAND=/absolute/path/to/raspa3
MATGEN_AGENT_RUNTIME=auto          # auto|pi|urania|llm|mock
MATGEN_DEFAULT_PROVIDER=
MATGEN_DEFAULT_MODEL=
```

モデルプロバイダと API key はアプリの設定画面からも登録できます。キーはバックエンド側で暗号化して保存されます。`backend/.env`、`.venv/`、`node_modules/`、SSH key、API key、個人環境のパスはコミットしないでください。

### トラブルシューティング

- `tsc: command not found`: `npm install` または `npm run setup` を実行してください。
- Python パッケージが足りない: `npm run setup` または `npm run setup:win` を実行してください。
- Windows で Urania が起動しない: `MATGEN_URANIA_COMMAND` に Windows 実行ファイルを指定してください。
- ポートが使用中: `MATGEN_BACKEND_PORT=8010` を設定し、必要なら `VITE_MATGEN_API_BASE=http://127.0.0.1:8010/api` も設定してください。
- 環境確認: `npm run doctor` または `npm run doctor:win` を実行してください。

## License

MIT License. See [LICENSE](./LICENSE).
