# Orbit project context

## Current application

Orbit is a local Python standard-library HTTP server with a SQLite workspace at `~/.orbit-personal/workspace.sqlite` (configurable via `ORBIT_HOME`). `app.py` owns HTTP, persistence setup and existing API operations; `assistant.py` handles deterministic commands, keyword context selection and optional Ollama text chat. The `ui/` files provide the existing browser interface. Existing model output is text only.

## Phase 2 architecture and progress

The proposed path is a standalone tool registry, stronger structured argument validation, model-based selection, a bounded execution loop, multi-tool workflows, approval, activity display, and evaluation, in that order. Keep the existing command router as a fallback and reuse the existing database; do not connect model output to mutations until permission enforcement and approval are in place.

### Phase 2.1: tool definitions and registry

- `tools/base.py` defines tool metadata and structured success/error results.
- `tools/registry.py` registers uniquely named tools, exposes their metadata, checks basic arguments and dispatches calls. It returns controlled errors. Callers own database transactions.
- `tools/item_tools.py` adapts the existing `items` table for task, memory and note operations, with kind-specific operations and input checks.
- `tools/utility_tools.py` provides bounded AST-based arithmetic, local date/time and date differences. No Python code execution is exposed.
- `tests/test_tools.py` tests the registry and tools in an in-memory SQLite database.

A tool has a name, description, JSON-schema-style input description, permission classification and callable. The registry is independent of the assistant and frontend. Permission labels (`read`, `write`, `delete`) are metadata, **not an authorization mechanism**: registry execution does not request or enforce approval. Do not expose it to model decisions or untrusted clients until an approval layer is implemented. Existing manual UI and deterministic command behavior remains unchanged.

Tools available now: task create/get/update/delete/complete; memory save/retrieve/search/delete; note create/get/search/update/delete; calculator, current datetime and date difference. Dates passed to these tools are ISO dates; relative-date interpretation is future work. Planning tools need model-generated content and proposal review, so they are deferred until the model and approval milestones rather than presenting fixed templates as personalized plans. Bulk deletion is not provided.

Basic validation covers required/unknown arguments and simple types; Phase 2.2 will strengthen schema validation. Model capability verification, tool calling, retries, loops, approval, activity UI and evaluation are not implemented or measured yet. No database migration or frontend change was made.

Verify with `python3 -m unittest -v`; tests use disposable or in-memory databases, not personal data. Continue only on request with Phase 2.2.
