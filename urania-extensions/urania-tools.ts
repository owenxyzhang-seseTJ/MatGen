/**
 * MatGen Urania native tools.
 *
 * Loaded by Urania RPC mode through --extension. Each registered tool is a thin
 * proxy to the local FastAPI backend, which remains the source of truth for
 * risk checks, confirmations, execution, artifacts, and persistence.
 */

type ExtensionAPI = {
  registerTool(definition: {
    name: string;
    label?: string;
    description?: string;
    promptSnippet?: string;
    promptGuidelines?: string[];
    parameters?: Record<string, unknown>;
    execute: (
      toolCallId: string,
      params: Record<string, unknown>,
    ) => Promise<{
      content: Array<{ type: "text"; text: string }>;
      details: { backendEvent: BackendEvent };
    }>;
  }): void;
  registerCommand(
    name: string,
    config: {
      description: string;
      handler: (
        args: string[],
        ctx?: { ui?: { notify?: (message: string, type?: "info" | "warning" | "error") => void } },
      ) => Promise<void> | void;
    },
  ): void;
};

type ToolSchema = {
  type: "function";
  function: {
    name: string;
    description?: string;
    parameters?: Record<string, unknown>;
  };
};

type BackendEvent = Record<string, unknown> & { type?: string };

const DEFAULT_TOOL_NAMES = [
  "read_cif",
  "get_scene_state",
  "select_atoms",
  "measure_distance",
  "check_host_guest_contact",
  "recommend_adsorption_candidates",
  "update_atom_position",
  "replace_atom_element",
  "delete_atom",
  "add_atom",
  "export_edited_cif",
  "edit_cif_with_llm",
  "assign_pacmof_charges",
  "configure_local_raspa3",
  "build_raspa3_isotherm_inputs",
  "run_raspa3_isotherm",
  "fetch_raspa3_isotherm_results",
  "parse_raspa3_isotherm",
  "prepare_vasp_adsorption_workflow",
  "parse_vasp_energy",
  "check_vasp_convergence",
  "calc_adsorption_energy",
  "package_vasp_hpc_job",
  "list_hpc_compute_presets",
  "prepare_cp2k_workflow",
  "prepare_lammps_workflow",
  "prepare_gaussian_workflow",
  "submit_hpc_compute_workflow",
  "fetch_hpc_compute_results",
  "parse_cp2k_output",
  "parse_lammps_output",
  "parse_gaussian_output",
  "test_ssh_connection",
  "submit_slurm_job",
  "check_slurm_job",
  "fetch_slurm_output",
  "cancel_slurm_job",
  "import_literature_pdf",
  "extract_compute_recipe",
  "apply_compute_recipe",
  "web_search",
  "ask_clarification",
];

export default async function uraniaToolsExtension(urania: ExtensionAPI) {
  const backendUrl = normalizeBackendUrl(process.env.MATGEN_BACKEND_URL || "http://127.0.0.1:8000");
  const registered = new Set<string>();

  function registerBackendTools(
    schemas: ToolSchema[],
    ctx?: { ui?: { notify?: (message: string, type?: "info" | "warning" | "error") => void } },
  ) {
    const filteredSchemas = schemas.filter((tool) => DEFAULT_TOOL_NAMES.includes(tool.function?.name));

    for (const schema of filteredSchemas) {
      const name = schema.function.name;
      if (!name || registered.has(name)) continue;
      registered.add(name);
      urania.registerTool({
        name,
        label: labelFor(name),
        description: schema.function.description || name,
        promptSnippet: promptSnippetFor(name),
        promptGuidelines: [
          "Use Urania tools for materials structures, versioned CIF edits, VASP adsorption-energy workflows, CP2K/LAMMPS/Gaussian HPC workflows, PACMOF charges, RASPA3 adsorption isotherms, and web search for internet information.",
          "For atom-level CIF edits, always identify atoms by atom_index when possible. If a selector can match multiple atoms, let the Urania app ask for confirmation.",
          "Never overwrite the original imported structure. CIF edit tools create a new structure version and return an edited CIF artifact.",
          "Treat MOF/COF CP2K, LAMMPS, and Gaussian presets as draft input scaffolds; scientific parameters and force-field coefficients require user, literature, or official-source confirmation.",
          "CRITICAL: You MUST call Urania tools using the tool interface. NEVER describe a tool operation in prose without actually calling it. If you say 'I will replace atom X', you MUST emit the tool_call for replace_atom_element.",
          "Do not invent computational results. Call the relevant Urania tool and summarize its returned artifacts.",
        ],
        parameters: (schema.function.parameters || { type: "object", properties: {} }) as any,
        async execute(toolCallId, params) {
          const enriched = {
            ...(params || {}),
            session_id: process.env.MATGEN_SESSION_ID,
            project_id: process.env.MATGEN_PROJECT_ID || "default",
            structure_id: process.env.MATGEN_STRUCTURE_ID,
            locale: process.env.MATGEN_LOCALE || "en-US",
          };
          const backendEvent = await executeBackendTool(backendUrl, name, toolCallId, enriched);
          const text = summarizeBackendEvent(backendEvent, name);
          return {
            content: [{ type: "text", text }],
            details: { backendEvent },
          };
        },
      });
    }

    if (filteredSchemas.length) {
      ctx?.ui?.notify?.(`Registered ${filteredSchemas.length} Urania tools`, "info");
    }
  }

  registerBackendTools(await loadToolSchemas(backendUrl));

  urania.registerCommand("urania-tools", {
    description: "Register or refresh native Urania computational tools",
    handler: async (_args, ctx) => {
      registerBackendTools(await loadToolSchemas(backendUrl, ctx), ctx);
    },
  });
}

function normalizeBackendUrl(value: string): string {
  return value.replace(/\/+$/, "");
}

async function loadToolSchemas(
  backendUrl: string,
  ctx?: { ui?: { notify?: (message: string, type?: "info" | "warning" | "error") => void } },
): Promise<ToolSchema[]> {
  try {
    const response = await fetch(`${backendUrl}/api/tools/schema`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json() as { tools?: ToolSchema[] };
    const tools = data.tools || [];
    if (tools.length) return tools;
    throw new Error("empty schema response");
  } catch (error) {
    ctx?.ui?.notify?.(
      `Urania backend schemas unavailable; using fallback tool declarations: ${error instanceof Error ? error.message : String(error)}`,
      "warning",
    );
    return DEFAULT_TOOL_NAMES.map((name) => fallbackToolSchema(name));
  }
}

function fallbackToolSchema(name: string): ToolSchema {
  return {
    type: "function",
    function: {
      name,
      description: fallbackDescriptionFor(name),
      parameters: {
        type: "object",
        additionalProperties: true,
        properties: {},
      },
    },
  };
}

async function executeBackendTool(
  backendUrl: string,
  toolName: string,
  callId: string,
  params: Record<string, unknown>,
): Promise<BackendEvent> {
  const response = await fetch(`${backendUrl}/api/tools/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tool_name: toolName, call_id: callId, params }),
  });
  if (!response.ok) {
    return { type: "tool_result", tool_name: toolName, call_id: callId, status: "failed", error: `Backend HTTP ${response.status}` };
  }
  const text = await response.text();
  const events = parseSseEvents(text);
  return events.reverse().find((event) => event.type === "tool_result" || event.type === "confirmation_required")
    || { type: "tool_result", tool_name: toolName, call_id: callId, status: "completed", result: { message: "Tool finished without a result event" } };
}

function parseSseEvents(text: string): BackendEvent[] {
  const events: BackendEvent[] = [];
  for (const line of text.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed.startsWith("data:")) continue;
    try {
      events.push(JSON.parse(trimmed.slice(5).trim()) as BackendEvent);
    } catch {
      // Ignore malformed SSE fragments.
    }
  }
  return events;
}

function summarizeBackendEvent(event: BackendEvent, toolName: string): string {
  if (event.type === "confirmation_required") {
    return `Urania tool ${toolName} requires confirmation: ${event.description || "review in the app"}`;
  }
  if (event.status === "failed") {
    return `Urania tool ${toolName} failed: ${event.error || "unknown error"}`;
  }
  const artifact = event.artifact as { name?: string } | undefined;
  return artifact?.name
    ? `Urania tool ${toolName} completed. Artifact: ${artifact.name}`
    : `Urania tool ${toolName} completed.`;
}

function labelFor(name: string): string {
  return name
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function fallbackDescriptionFor(name: string): string {
  const label = labelFor(name);
  if (name.includes("cp2k")) return `${label}: prepare, submit, fetch, or parse CP2K MOF/COF HPC workflows through the Urania backend.`;
  if (name.includes("lammps")) return `${label}: prepare, submit, fetch, or parse LAMMPS MOF/COF MD workflows through the Urania backend.`;
  if (name.includes("gaussian")) return `${label}: prepare, submit, fetch, or parse Gaussian/高斯 cluster, ONIOM, or draft PBC workflows through the Urania backend.`;
  if (name.includes("hpc_compute") || name.includes("compute_presets")) return `${label}: discover, submit, fetch, or parse CP2K/LAMMPS/Gaussian HPC compute workflows.`;
  if (name.includes("raspa3")) return `${label}: run or parse RASPA3 adsorption workflow tasks through the Urania backend.`;
  if (name.includes("literature") || name.includes("compute_recipe")) return `${label}: import literature PDFs, extract compute recipes, or apply literature-derived parameters through the Urania backend.`;
  if (name.includes("web_search")) return `${label}: search the internet for current scientific information, documentation, or data through the Urania backend.`;
  if (name.includes("clarification")) return `${label}: ask the user for missing information before choosing a scientific workflow.`;
  if (name.includes("vasp") || name.includes("adsorption_energy")) return `${label}: prepare or parse VASP adsorption-energy workflow tasks through the Urania backend.`;
  if (name.includes("ssh") || name.includes("slurm")) return `${label}: manage configured SSH and Slurm HPC tasks through the Urania backend.`;
  if (name.includes("atom") || name.includes("cif") || name.includes("scene") || name.includes("distance") || name.includes("contact")) return `${label}: inspect, edit, or export material structures through the Urania backend.`;
  if (name.includes("pacmof")) return `${label}: assign PACMOF charges through the Urania backend.`;
  return `${label}: execute a Urania computational-materials backend action.`;
}

function promptSnippetFor(name: string): string {
  if (name.includes("scene") || name.includes("select_atoms") || name.includes("measure_distance") || name.includes("contact") || name.includes("candidates")) return "Use for structure scene inspection, atom selection, distance measurement, and adsorption-site review.";
  if (name.includes("atom") || name.includes("edited_cif")) return "Use for versioned atom-level CIF edits and normalized CIF export.";
  if (name.includes("raspa3")) return "Use for real RASPA3 adsorption-isotherm setup, execution, and parsing.";
  if (name.includes("literature") || name.includes("compute_recipe")) return "Use for importing literature PDFs, extracting calculation recipes, and applying literature-derived parameters.";
  if (name.includes("web_search")) return "Use for searching the internet for up-to-date information, research data, or documentation.";
  if (name.includes("clarification")) return "Use when required scientific inputs are missing and the user must choose or confirm parameters.";
  if (name.includes("vasp") || name.includes("adsorption_energy")) return "Use for VASP adsorption-energy folder preparation, parsing, and bookkeeping.";
  if (name.includes("cp2k")) return "Use for CP2K MOF/COF workflow presets, input generation, HPC submission, result fetching, and output parsing.";
  if (name.includes("lammps")) return "Use for LAMMPS MOF/COF MD workflow presets, input generation, HPC submission, result fetching, and output parsing.";
  if (name.includes("gaussian")) return "Use for Gaussian/高斯 MOF/COF cluster, ONIOM, PBC draft workflows, HPC submission, result fetching, and output parsing.";
  if (name.includes("hpc_compute") || name.includes("compute_presets")) return "Use for CP2K/LAMMPS/Gaussian HPC compute preset discovery, submission, and result fetching.";
  if (name.includes("ssh") || name.includes("slurm")) return "Use for configured SSH/HPC connectivity, Slurm submission, job status, output fetch, and cancellation with confirmation for risky operations.";
  if (name.includes("pacmof")) return "Use for PACMOF machine-learning charge assignment on MOF CIF structures.";
  return "Use for Urania computational-materials workflow actions.";
}
