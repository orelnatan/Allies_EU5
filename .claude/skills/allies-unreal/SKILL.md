---
name: allies-unreal
description: Allies-specific rules and recipes for working in the live Unreal Editor via MCP — editing Blueprint event graphs as text (graph DSL), ProgrammaticToolset batch scripts, refPath/CDO conventions, saving rules, verification, and the project's Unreal lessons log. Use together with Epic's unreal-engine-skills-for-claude-code:unreal-mcp skill for any task that inspects or changes something inside Unreal in this project.
---

# Allies: working in Unreal via MCP

Generic MCP usage (tool discovery via `list_toolsets` / `describe_toolset` / `call_tool`, connection recovery, Live Coding) comes from **Epic's `unreal-engine-skills-for-claude-code:unreal-mcp` skill**. This skill adds what is specific to this project.

## Ground rules
- **Plan first, wait for the user's OK** before any change (see CLAUDE.md). Inspection is free.
- **Never commit or push yourself** (game repo or plugin repo). Give a short commit message per repo; the user commits and pushes by hand.
- **Work only on the default branch** (game repo: `master`, plugin repo: `main`). Never create or switch branches unless the user asks.
- **Never run Live Coding or a build yourself.** Say which one is needed (Live Coding for `.cpp`-only, full build with the editor closed for headers) and wait for the user to report back. See the `plugin-cpp` skill.
- Epic's safety rules apply:
  - Have the user **save before a bulk change**, because MCP edits are not always undoable.
  - **Wait for C++ or shader compiles** to finish.
  - **Do dependent changes one at a time**, in order.
  - **Stop on any result that isn't an explicit success.**
  - If results look wrong, check whether PIE is running.
- Changes apply instantly, but nothing is on disk until saved. Report exactly what changed. Save only what the task needs (`AssetTools.save_assets`). **Never save a level** that was only touched for a preview.
- Refs are objects: `{"refPath": "/Game/Path/Asset.Asset"}`. Blueprint class = `..._C`. CDO = `/Game/.../BP_X.Default__BP_X_C`. CDO component = `CDO + ":ComponentName"`. New BP components = `BP_X_C:<Name>_GEN_VARIABLE`.
- `describe_toolset` output can be huge (BlueprintTools ≈ 72 KB). When it spills to a file, grep the tool names and schemas instead of reading it all.
- Python isn't on PATH in Git Bash. Use grep/sed, or ProgrammaticToolset inside Unreal.

## Event graphs (the user's biggest time sink: take these over)
BlueprintTools (`editor_toolset.toolsets.blueprint.BlueprintTools`) reads and writes graphs as an S-expression DSL.
1. `list_graphs` / `list_events` / `list_functions` → the target `EdGraph` refPath.
2. `read_graph_dsl {graph}` → the current logic as text. Always read before writing.
3. `get_graph_dsl_docs` once per session for the grammar. Key rules:
   - `(event Name stmt...)`, `(fn Name (Params) stmt...)`, `bind`, `if/elif/else`, `for`, `while`, `switch`.
   - Node type IDs verbatim: `(Development|PrintString "hi")`. Find them with `find_node_types` and get exact pin names with `get_node_type_pins`.
   - Quote class paths, enum values and asset refs, or they are parsed as variables.
   - **Bind a node's output once and reuse it.** Every call creates a new node.
   - Multi-exec / latent nodes use named continuations `(:OnComplete ...)`. Casts: `(bind x (Utilities|Casting|CastToY :Object o) (:then ...) (:CastFailed))`.
4. `write_graph_dsl {graph, code}` populates the graph **and compiles**.
   ⚠ Not yet verified whether it replaces or appends to existing nodes: test on a scratch function the first time and record the answer here.
5. Small edits without rewriting: `find_nodes`, `create_node`, `connect_pins`, `set_pin_value`, `delete_node`, `arrange_nodes`.
6. Verify: `compile_blueprint`, then read the graph back, then the Output Log or a PIE test.
- Prefer new logic in **functions** and keep EventGraph entries thin.
- Template C++ events (BlueprintImplementableEvent/NativeEvent) appear via `list_compatible_event_functions`.

## ProgrammaticToolset batch scripts
`editor_toolset.toolsets.programmatic.ProgrammaticToolset` → `execute_tool_script`:
```python
import json
OT='editor_toolset.toolsets.object.ObjectTools.'
def setp(p, props):
    return execute_tool(OT+'set_properties', json.dumps({'instance':{'refPath':p},'values':json.dumps(props)}))
def run():
    ...
    return {'ok': True}      # run() must return a dict
```
- Read properties **one class at a time**. One unreadable property raises an error that hides the whole return value.
- Full building example: `Content/Workflows/Building Pipeline – Blender → Unreal.md` §6.4.

## Verifying work
- Visual: `EditorAppToolset.CaptureViewport` (`annotations` for a labeled grid), `CaptureAssetImage`, `FocusOnActors`.
- Runtime: `StartPIE` (`warmupSeconds` ~2–5), `LogsToolset`, `StopPIE`. Use `bSimulate` to watch AI without possessing a pawn.
- Temp preview actors are named `TMP_*` and removed afterwards.
- UMG: always `ObjectTools.list_properties` before `set_properties` (property names can't be guessed).

## Lessons log (append after real tasks, with the user's OK)
- Camera `ZoomPosition` = 2500, so placement doesn't zoom into the ground.
- WorkArea mesh Object Type = WorldDynamic and `BuildZOffset` = 0, otherwise finished buildings float.
- Ghost materials: Masked + DitherTemporalAA (Nanite keeps detail, TSR keeps it sharp). Shared runtime ghost MIs live in `Content/Assets/GhostDragMaterails`.
- `ObjectTools.set_properties` on a parent Blueprint's CDO does NOT reach existing child Blueprints (not even after compiling the parent). Set each child CDO too (`search_subclasses` lists loaded children; check disk for unloaded ones).
- Save MCP edits right away with `AssetTools.save_assets` (only the assets the task touched). An editor restart silently loses unsaved CDO edits; confirm with `is_dirty` before and the file timestamp after.
