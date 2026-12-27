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

### Phase 2.2: structured schemas and validation

- `tools/schemas.py` contains strict Pydantic v2 input models reused across all registered tools. They reject extra fields and coercion, bound strings and IDs, and validate ISO dates including real calendar dates. Task priority is not supported by the existing data model, so any `priority` field is rejected as unexpected.
- `tools/base.py` holds Pydantic output and error models. Each error has a machine-readable `code`, `location` and `message`; inputs are not included in error details.
- `tools/registry.py` validates centrally before invoking a tool and exposes generated JSON schemas with `json_schemas()`. `model_dump(exclude_unset=True)` preserves existing callable defaults, including keeping a task's due date when an update omits it. Tool-level checks remain as defense in depth for direct calls.
- `requirements.txt` declares Pydantic v2 for the experimental tool layer and its tests. The existing app still starts without importing that layer.
- `tests/test_validation.py` checks strict validation, error details, no execution or database modification on invalid inputs, and schema generation. Tests use in-memory SQLite.

JSON schemas describe date formats and patterns but cannot express every backend check, including real-calendar validity for the optional empty-or-date field. Always validate on the backend, even if a model uses the schema. Permission metadata is still not enforced. Model capability verification, tool calling, retries, loops, approval, activity UI and evaluation are not implemented or measured yet. No database migration or frontend change was made.

Verify with `python3 -m unittest -v`; tests use disposable or in-memory databases, not personal data. Continue only on request with Phase 2.3.
