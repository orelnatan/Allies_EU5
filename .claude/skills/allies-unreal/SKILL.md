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
   - Verified 2026-12-06: writing `(event EventBeginPlay ...)` **reuses** the existing event node and **replaces** its chain (no duplicate event, no orphans left). Writing `(fn Name () ...)` into a function graph replaces its body the same way. Still check with `find_nodes` + `get_node_infos` afterwards.
   - Empty placeholder events in a graph (e.g. a lone `EventTick`) may disappear after a write; harmless.
   - Call your own Blueprint functions as `(CallFunction|MyFunction)`. Create the function first (`add_function_graph`) and compile, or its node type ID won't exist yet.
   - New member variables only show up in `find_node_types` after a compile. **Bool names lose their `b` prefix in node IDs**: `bRiseInitialized` → `Variables|Default|GetRiseInitialized`.
   - Inherited C++ properties: `Variables|<Category>|Get<Name>` (e.g. `Variables|Construction|GetWorkArea`); another class's property: `Class|<Class>|Get<Name>` (`Class|WorkArea|GetCurrentBuildTime`).
   - There is no unambiguous **pure** `IsValid` (`Utilities|IsValid` resolves to the exec macro). A multi-exec node **ends the flow** of the enclosing body, so split the logic into small functions (e.g. one `IsValid` per function) instead of chaining code after it.
   - `read_graph_dsl` output is lossy: getters of other classes can show under a wrong category (`Variables|Character|GetMesh` for the WorkArea's `Mesh`), and a node with two outputs can show as two calls (`GetLocalBounds` Min/Max). Check the real wiring with `get_node_infos` before assuming a bug.
   - `find_node_types` requires `context_pins` (pass `[]`) when called from a ProgrammaticToolset script.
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
- `save_assets` takes `asset_paths` (package paths like `/Game/Bases/BP_X`). **While PIE runs it fails with a misleading "Asset does not exist"**; the log says "The Editor is currently in a play mode". Check `IsPIERunning` first; edits and compiles still apply during PIE, only saving waits.
- **Child Blueprint components (SCS, inherited from a parent Blueprint):** `ActorTools.get_components` on a child CDO returns the **parent's** template path (`BP_Parent_C:Comp_GEN_VARIABLE`), so `set_properties` on it changes the **parent** for every child. The child's override (InheritableComponentHandler) is not reachable with these tools. Design so children don't need SCS-component overrides (runtime fallback, variables), or ask the user to set it in the Details panel. **Native** components (`CollisionCylinder`, `Healthbar`, `ISMComponent`, …) are fine: `ChildCDO:ComponentName` edits the child only.
- `CapsuleRadius` is clamped to `CapsuleHalfHeight`: set the half height first, then the radius, and read both back.
- `set_properties` with a collision profile name doesn't update the `collisionEnabled` enum; set `BodyInstance.collisionEnabled` explicitly.
- New Blueprints: `BlueprintTools.create(folder, name, asset_type=<parent class _C>)` creates a child of that parent. New widgets: `UMGToolSet.CreateWidgetBlueprint` → `AddWidget` → `ToggleWidgetAsVariable` → `list_properties` → `set_properties` → `CompileWidgetBlueprint`.
- Live runtime values can be read during PIE: `StartPIE`, `SceneTools.find_actors` (actor_type filter) returns `/Memory/UEDPIE_0_...` paths, then `ObjectTools.get_properties` on the actor or `actor.ComponentName`; `StopPIE` after. Use this to measure instead of guessing (e.g. a component's runtime scale).
- PIE runtime checks (verified 2026-12-08):
  - `SceneTools.find_actors` requires `name`, `tag` and `collision_channels`; pass `''`, `''`, `[]` plus `actor_type`.
  - `ActorTools` has no `get_transform`. Read `<actor>.CollisionCylinder` `RelativeLocation` instead (it's the root, so this is the world position). Sample it twice to see whether a unit is moving.
  - Read Mass-unit state from the actor: `UnitState`, `UnitStatePlaceholder`, `BuildArea`, `Base`, `TeamId`.
  - Read logs with `EditorToolset.LogsToolset.GetLogEntries` (`category: ''`, `pattern` regex).
  - With player-driven scenarios (placing, enemy kills), have the user reproduce, keep PIE running and not touch the unit, then read.
- Graph DSL read-back hides pin values that equal the node default (e.g. `Clamp(Float)` 0/1 shows with one argument). That's not a bug.
- `compile_blueprint` with `warnings_as_errors: true` is the quickest full check after graph edits; in a script wrap it in `try` to get the message.
