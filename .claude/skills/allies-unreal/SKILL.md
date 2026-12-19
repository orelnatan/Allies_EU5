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
   - Verified 2026-12-06: writing `(event EventBeginPlay ...)` **reuses** the existing event node and **replaces** its chain. Writing only *new* events into an EventGraph leaves the existing chains untouched (2026-12-08).
   - ⚠ 2026-12-08: **re-writing a function that already has a body can leave the old body behind** as a fully wired but dead copy (only the newest copy hangs off the entry; it never runs, but it is junk). Prefer: get the DSL right in one write; for small fixes use `set_pin_value` / `create_node` + `connect_pins`. After any re-write run the reachability cleanup: walk exec pins from `K2Node_FunctionEntry` plus the data inputs of every reached node, `delete_node` everything else (except `FunctionResult`). Never rewrite an existing hand-made graph of the user's.
   - `get_node_type_pins` drops a scratch node of that type into the given graph — call it on a new/empty function and clean up, never on a finished graph.
   - Empty placeholder events in a graph (e.g. a lone `EventTick`) may disappear after a write; harmless.
   - Call your own Blueprint functions as `(CallFunction|MyFunction)`. Create the function first (`add_function_graph`) and compile, or its node type ID won't exist yet.
   - New member variables only show up in `find_node_types` after a compile. **Bool names lose their `b` prefix in node IDs**: `bRiseInitialized` → `Variables|Default|GetRiseInitialized`.
   - Inherited C++ properties: `Variables|<Category>|Get<Name>` (e.g. `Variables|Construction|GetWorkArea`); another class's property: `Class|<Class>|Get<Name>` (`Class|WorkArea|GetCurrentBuildTime`).
   - There is no unambiguous **pure** `IsValid` (`Utilities|IsValid` resolves to the exec macro). A multi-exec node **ends the flow** of the enclosing body, so split the logic into small functions (e.g. one `IsValid` per function) instead of chaining code after it.
   - `read_graph_dsl` output is lossy: getters of other classes can show under a wrong category (`Variables|Character|GetMesh` for the WorkArea's `Mesh`), and a node with two outputs can show as two calls (`GetLocalBounds` Min/Max). Check the real wiring with `get_node_infos` before assuming a bug.
   - `find_node_types` requires `context_pins` (pass `[]`) when called from a ProgrammaticToolset script.
   - **Own variables in a category** use the category in the ID: `FenceHeight` in "Scenery" → `Variables|Scenery|GetFenceHeight` (default category → `Variables|Default|…`). Re-categorising later doesn't break existing nodes.
   - **Positional args fill `self` first on target functions**: `(Actor|Tick|SetActorTickEnabled true)` puts `true` into `self` and leaves `bEnabled` false — no error. Pass inputs by name (`:bEnabled true`, `:self sc :NewProgress p`). Variable setters and pure math are safe positionally. Read pin values back with `get_node_infos` (DSL read-back hides defaults).
   - **Pure nodes re-evaluate on every use**: after `(SetX (+ (GetX) dt))`, read the new value with a fresh `(GetX)` instead of reusing a bound expression, or the step is applied twice.
   - MCP can't create **class-reference** variables (`add_variable` = primitives/structs, `add_object_variable` = object refs only) and can't change a variable's type; set the class directly on the spawn node or let the user add the variable.
   - `get_node_type_pins` / `create_node` IDs for another Blueprint's functions: `Class|<BPNameWithoutUnderscores>|<FunctionWithSpacesRemoved>` (e.g. `Class|BPConstructionSceneryBase|MeasureandBuild`).
5. Small edits without rewriting: `find_nodes`, `create_node`, `connect_pins`, `set_pin_value`, `delete_node`, `arrange_nodes`.
6. Verify: `compile_blueprint`, then read the graph back, then the Output Log or a PIE test.
- **Graph style (the user's standing preference, confirmed 2026-12-08):**
  - Split logic into **small, reusable functions**, each with one job and a clear name (e.g. `SpawnScenery`, `RemoveScenery`, `ForwardSceneryFog`). Never build one big, complex graph.
  - EventGraph events stay thin: they only call those functions. Keep new events visually apart from existing chains (`set_node_position` below them).
  - Hook into an existing function with **one added call node** (`create_node` + `connect_pins`), not by rewriting it.
  - **Every graph and function gets a 2–3 line comment**, human-readable, written for someone opening it in 3 months: what it does, who calls it, anything non-obvious. Add it with our project tool `allies_toolset.toolsets.comment.CommentTools` (see "Project toolsets" below): `add_comment {graph, text, nodes: [], padding: 40}` wraps the whole graph (MCP requires `nodes` even when empty) and grows the box so the text fits above the nodes; for one event chain in an EventGraph pass `nodes: [{refPath: ...}, ...]`. Use `\n` for line breaks. Check `list_comments` first so nothing is doubled.

## Project toolsets (our own MCP tools)
- Live in the game repo under `Content/Python/allies_toolset/` (`toolsets/<name>.py`, `tests/test_<name>.py`), registered by `Content/Python/init_unreal.py` at editor startup. Written per Epic's `create-toolset` skill (Python, engine APIs only, no build).
- **A new or changed tool file only loads after an editor restart** (no MCP tool can reload Python). Ask the user to restart, then check `list_toolsets`.
- Tests: `AutomationTestToolset.DiscoverTests`, then `RunTestsByFilter "StartsWith:AI.Toolsets.Allies"`.
- `CommentTools`: `add_comment`, `list_comments`, `get_comment_text`, `set_comment_text`, `set_comment_color`, `remove_comment`.
- Typing pitfalls (2026-12-08): an optional object list must be `list[unreal.X] = []`, not `list[unreal.X] | None` (the second fails when MCP sends JSON, but passes direct-Python tests, so keep a registry/JSON test). A wrong object type is rejected by Unreal before the tool body runs (`TypeError`), so no manual type checks are needed.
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
- 2026-12-12: the user edits in the open editor while we talk. A value read a few minutes ago can be different now (`bResistPush` was on, then off, then on again). Re-read right before advising, and say so when it changed. Reading a flag on several Blueprints at once: ProgrammaticToolset with `ActorTools.get_components` on each CDO, then `ObjectTools.get_properties` on `CDO:MassActorBindingComponent`; `execute_tool` returns a dict, so `json.dumps(..., default=str)` before regex (`import json, re` is allowed).
- Camera `ZoomPosition` must not be tiny, or building placement zooms into the ground. It was 2500; since 2026-12-11 it is 7500, with FOV 40, tilt −55, and max zoom-out = start = 7500. See the scale standard in the building doc §2.1.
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
- 2026-12-08, comment boxes: `create_node` with type `||AddComment...` does create an `EdGraphNode_Comment` (named `EdGraphNode_Comment_N`; `find_nodes` doesn't list it, and the call errors with "no attribute set_node_pos" although the node exists). Its text, size and position (`NodeComment`, `NodeWidth/Height`, `NodePosX/Y`) can't be set via `ObjectTools`, and `delete_node` refuses it (K2Node only). Function-entry metadata (Description/ToolTip) isn't settable either. So: never use `create_node` for comments; use our `CommentTools` (built the same day on the engine's `BlueprintGraphEditor.add_comment_to_nodes` + `BlueprintEditorLibrary.set_comment_text/color`).
- 2026-12-09 (scenery kit, Phase 3b):
  - **Tool argument names** (wrong names fail with "input param … is required"): `find_node_types {graph, type_id_filter, context_pins: []}`; `create_node {graph, type_id, pos: {x, y}}` (`pos` required); `MaterialTools.get_expressions` / `recompile` take `material_or_function`; `MaterialInstanceTools.set_texture_parameter {instance, name, value: {refPath}}`; `add_variable {blueprint, name, type_name}` (`float`, `bool`, `Vector`, …), then `set_variable_category` / `set_variable_instance_editable`; `add_function_graph {blueprint, graph_name}` + `add_function_param {graph, param_name, param_type, input_param: true}`.
  - **A failing ProgrammaticToolset script keeps every step that already ran** (no transaction). Order scripts so destructive steps (`delete_node`) come after everything that can fail, and re-read the graph before retrying.
  - Script dicts are strict: `x.get(k, default)` raises; use `x[k]` or `k in x`.
  - `get_node_type_pins` creates a scratch node and removes it again; its node names can't be reused.
  - Branch node output pins are `then` / `else`; `Game|IsActorBeingDestroyed` exists as a pure node.
  - Another class's settable property shows as `Class|<Class>|Set<Name>` (e.g. `Class|CableComponent|SetAttachEnd`, pins `self`, `bAttachEnd`); not every property has a setter (CableComponent `NumSegments` has none).
  - Vector math via DSL `+`/`-` on vectors becomes `Math|Vector|vector+vector` / `vector-vector` automatically.
  - Graph-health scan that worked: for every graph `find_nodes` + `get_node_infos`, walk exec outputs from `FunctionEntry`/events plus all data inputs of reached nodes; anything left (except `FunctionResult`) is dead. Unused variables = names not found in any graph's DSL (check without the `b` prefix too).
  - `ActorTools.get_components` on a CDO, then `get_properties ['OverrideMaterials']` only on mesh components — a SceneComponent in the batch raises and hides the whole return value.
  - `get_referencers` returns `[]` when nothing references the asset (earlier it errored); still wrap it in `try`.
  - `AssetTools.delete` deletes assets and folders (`/Game/Bases/ConstructionScenery` went in one call after its assets).
  - `set_actor_transform` resets any field you leave out — always pass location, rotation and scale. `add_to_scene_from_asset` ignores scale. A placed instance keeps the old component-template values: respawn it after changing the Blueprint.
  - Material graph pins: single-input nodes use `""`, promotable math uses `A`/`B`.
  - **Outliner folders in a World Partition level are saved to disk immediately** (`Content/__ExternalObjects__/Maps/<Map>/...uasset`, an `ActorFolder`), even if the level is never saved. Don't make folders for temporary previews; delete such files (editor closed) and never commit them.
  - **Calls to our own Blueprint functions inside a function graph need named args** too: `(CallFunction|UpdateSink :DeltaSeconds DeltaSeconds)`, `(CallFunction|AddPiece :ISM x :Center c :Size s :Rot r)` — positional fills `self` first and fails with "Could not connect pin … to self".
  - Bool member getters for writing: `Variables|<Category>|Get<NameWithoutB>` (`Variables|SceneryState|GetStageB`); the read-back shows `(|GetbStageB)`, which is **not** a valid ID for writing.
  - `elif` must be the last form of its `if`, and the final `else` goes **inside** the `elif`: `(if c A (elif c2 B (else C)))`.
  - Safe function split (2026-12-09): build the new functions in fresh graphs, read them back, then delete every node of the old function except `FunctionEntry`/`FunctionResult` and write the short version; finish with the dead-node scan and a one-comment-per-graph check.
  - Viewport capture → file: decode the tool's base64 with a PowerShell regex `[A-Za-z0-9+/=]{100000,}` into a PNG in the scratchpad.
- 2026-12-11, asset-rename recovery (Glados lost its animations, TropicalIsland lost its ground material):
  - **`Content/Assets/*` packs are gitignored** (only GhostDrag, FOW, Ocean and ConstructionScenery are tracked). A folder rename there can't be undone with git: the revert restores the tracked referencers (maps, Blueprints) to the **old** paths, while the untracked pack keeps its **new** name, so links break.
  - Before renaming or moving anything in `Content/Assets`, zip the pack folder. Rename only inside Unreal, then fix up redirectors.
  - Diagnose: grep the `.uasset`/`.umap` files for `/Game/...` strings and list those with no file on disk (the scan takes ~1 min). Pack-internal leftovers (Palms `PP2_Tex`, `/Game/Characters/Mannequins`, `/Game/Developers/Jeremie`, `/Game/MWLandscapeAutoMaterial/Textures`, `/Game/Maps/2kmTemplate`) were there before and are harmless.
  - A pack renamed as a whole is internally consistent: rename it back with `AssetTools.move` on the folder; no referencer needs editing. Deleted files may still be in the Recycle Bin (`Shell.Application` namespace 10). Their internal package paths carry the renamed folder name, so restore them under that name, never into the old folder.
  - Merging duplicates needs Unreal's **Replace References** (consolidate); MCP has no tool for it. The user does it: search the name in the Content Browser from a parent folder so both copies show, Ctrl-select both, Asset Actions → Replace References, pick the copy to keep, Consolidate Assets. The source becomes an `ObjectRedirector`. Then move the dependants with `AssetTools.move`, which re-saves them pointing straight at the target.
  - An asset that was loaded while its dependencies were missing stays broken in memory: close the editor **without saving** and reopen it.
  - After a move, one texture sometimes stays on disk in the old folder although `delete` returns true. If it has no referencers, delete the file from disk.
  - `CaptureViewport` needs `captureTransform` and `annotations` (all zeros + `classFilter`) set explicitly. `write_file` accepts only `.txt/.json/...`: write the base64 to `Saved/x.txt`, then decode it in PowerShell.
- 2026-12-11, user structs + scenery layout (`S_SceneryLayout`):
  - **No MCP or Python tool can create or edit a user-defined struct's members** (names, types, defaults). Ask the user to add them by hand in the struct editor. SlateInspectorToolset UI automation is no way round: typing only **appends** to a text box (Ctrl+A, Backspace and FillForm all failed), which produced `MemberVar_0bFencebFence…`.
  - Struct member pins are GUID-mangled (`bFence_5_E15BF3D1…`). The DSL can't read them (`.member` only knows x/y/z/pitch/yaw/roll/location/rotation/scale): `create_node` `Utilities|Struct|Break<StructNameWithoutUnderscore>` (`BreakSSceneryLayout`) and `connect_pins` by hand; verify each link from the Break node's output side.
  - `add_struct_variable {blueprint, name, struct_type: {refPath: '/Game/…/S_X.S_X'}}` (engine struct: `/Script/CoreUObject.RandomStream`). **A new struct variable starts all false/0** — set the CDO value right away.
  - Struct values on a CDO: `ObjectTools.set_properties {instance, values: <JSON string>}` with the **short member names as `get_properties` prints them** (`bFence`, `fenceMargin`, `craneSide` — lower-case first letter for non-bool). `get_properties {instance, properties: [...]}`. Read back to check.
  - `remove_variable {blueprint, name}` (not `variable_name`); `set_variable_category` / `set_variable_instance_editable` do take `variable_name`. `AssetTools.is_dirty` takes `asset_path` (one).
  - `get_node_infos` entries: keys `node`, `type_id`, `position`, `input_pins`, `output_pins`; pins have `name`, `type_id`, `value`, `pin_id`, `connected_pins` (each entry is a PinID: `direction`, `index_id`, `node`).
  - ProgrammaticToolset scripts: `run()` must return a **dict**; `import unreal` is forbidden (only copy, math, re, time, json, datetime).
  - DSL: no `%` operator → `Math|Integer|%(Integer)`; a float multiply node by `create_node` is `Utilities|Operators|Multiply` (it becomes `Math|Float|float*float` once wired). `SceneComponent.SetHiddenInGame` is `Development|SetHiddenInGame` (pins `self`, `NewHidden`, `bPropagateToChildren`).
  - DSL `(select cond a b)` with a bool: `a` goes to `Option 1` (= true), `b` to `Option 0` — verified with `get_node_infos`.
  - DSL: statements after an `(if c X)` follow both branches (Branch `else` and the end of `X` both lead to the next statement), so a row of `(if …)` lines works as on/off switches.
  - A failing `write_graph_dsl` (unknown node type) left the target graph **empty** (rolled back), unlike a failing script, which keeps the steps that already ran.
  - `ObjectTools.get_properties` can't read `AttachParent` on component templates; take the component hierarchy from the skill/doc or the Blueprint editor.
  - Seeded variety without state: `RandomFloatFromStream(MakeRandomStream(Seed + Key × prime))` per choice, with the seed from the actor position. Deterministic on every machine and no RandomStream variable (a struct passed by copy in Blueprint can silently repeat values).
- 2026-12-11, scale/camera test on a real map (no asset changes):
  - Placing real unit/building Blueprints in the editor (`add_to_scene_from_asset` with `snap_to_ground: true`) and removing them with `remove_from_scene` leaves nothing on disk if the map isn't saved and no Outliner folder is made (`git status` stayed clean). Scale the copies with `ActorTools.set_actor_transform {actor, xform}` (full location/rotation/scale; Z = snapped Z × scale).
  - `CaptureViewport` always renders the **editor** world with the editor viewport's FOV (90°), **even while PIE runs**, so it can't show the game camera. There's no tool or setting for the editor viewport FOV.
  - **Showing a narrow FOV:** capture at 90° from the camera position the narrow lens would use, then crop the centre by `tan(FOV/2) / tan(45°)` (40° → 0.364, 45° → 0.414). That's the same picture, only lower resolution. Pose: camera = focus − L·(cos p·cos y, cos p·sin y, −sin p).
  - `CaptureViewport` returns about 3 MB of base64: write it from the script with `AssetTools.write_file` to an **absolute** path under `<Project>/Saved/` (relative paths resolve to the engine's Binaries folder and are refused), decode in PowerShell (`[Convert]::FromBase64String`, `System.Drawing` to crop), then delete the `.txt`.
  - Measuring a unit's size: `StaticMeshTools.get_bounds {static_mesh}` × the mesh component's `RelativeScale3D` (Blueprint SCS components: `BP_X_C:<Comp>_GEN_VARIABLE`). In a script, read only components that have the property, because one failing read aborts the whole script even inside `try`.
- 2026-12-11, camera tuning (`BP_RTSCameraPawn`). **Always compile after changing Blueprint defaults:**
  - **After `ObjectTools.set_properties` on a Blueprint CDO, run `BlueprintTools.compile_blueprint`, or spawned instances can silently get the old values.** When a Blueprint is compiled, Unreal records which values differ from the C++ parent (`CustomPropertyListForPostConstruction`), and new actors only receive the values on that list. A value that was still at the C++ default at the last compile **stays at the C++ default in-game**, even though the CDO, the Details panel and even the saved file show the new value. Values that were already overridden come through, so the result is a confusing mix.
    - Example: `ZoomPosition` 7500 and `EdgeScrollSpeedScale` arrived; `MaxZoomOutArmLength`, `ZoomOutPosition` and `SpringArmRotator` stayed 2500 / 10000 / −50.
    - Check: start PIE and read the live actor (`find_actors` with `actor_type` → `get_properties`). Don't trust the CDO alone.
    - This also applies to unit Blueprints (step 3 of the scale roadmap): set the values, compile, save, then check in PIE.
  - `set_properties` on a CDO doesn't mark the package dirty, so `save_assets` returns true **without writing**: check the file's `LastWriteTime`. `compile_blueprint` does mark it dirty, so compiling and then saving works. To confirm values in a `.uasset`, search its bytes for the little-endian float (rotators are stored as doubles).
  - Template camera facts (RTSUnitTemplate `ACameraBase`):
    - The wheel zoom-out cap is `MaxZoomOutArmLength`; zoom-in has a hard-coded floor of arm 100.
    - The fast-zoom-out key goes to `ZoomOutPosition` and ignores the cap.
    - The tilt is clamped to `SpringArmMaxRotator` when zooming out, so set it together with `SpringArmRotator` and the SpringArm's `RelativeRotation`.
    - Edge scroll speed = `CamSpeed` × `EdgeScrollSpeedScale` (with `bEdgeScrollLikeWASD`).
    - A narrower FOV shows less ground at the same arm length: visible width ≈ 2·arm·tan(FOV/2).
  - `StopPIE` errors when no play session is running; check `IsPIERunning` first.
- 2026-12-15, CableComponent on a Blueprint (Supply Depot crane, details in the building doc §6.8):
  - With `AttachEndTo` empty, `EndLocation` is relative to the **actor root**, not to the cable component (the engine resolves an empty component reference to the owner's root).
  - An exactly vertical cable isn't drawn; offset the end a few cm (5 cm was reliable, 2 cm not always).
  - In the editor a freshly placed copy may show no cable (placed in the air, snapped down, cable not ticked). Changing any cable value refreshes it; PIE is fine. Don't debug it as a game bug.
- 2026-12-19, US Power Plant (full flow via MCP):
  - Argument names: `AssetTools.write_file {file_path, content}`, `BlueprintTools.set_parent {blueprint, parent_class}`, `StaticMeshTools.get_bounds {mesh}`, `EditorAppToolset.CaptureAssetImage {assetPath}` (a string). `AssetTools` has no `list_assets`; list `Content/...` on disk instead.
  - A script read of a **non-existent component** (`CDO:TimerWidgetComponent`) aborts the whole script even inside `try`; the building/site component is `Timer`.
  - Struct properties such as `BodyInstance`: `set_properties` with a partial struct may reset the other fields. Read the whole struct, change one key, write it all back, read back and compare with a known-good asset.
  - Re-parenting a button-only GA to `BP_BuildBuildingBase` keeps its empty `EventActivateAbility` / `EventOnEndAbility` placeholders. They are harmless (the Supply Depot's working GA has the same; the build logic is in the parent's `OnAbilityMouseHit`).
  - Shortest way to a capture: `CaptureViewport` in a script, pass `c['returnValue']['image']['data']` to `write_file` under `<Project>/Saved/`, decode in PowerShell, delete the `.txt`.
- 2026-12-19, gameplay tags and button-only GAs (Naval Shipyard, War Operations Center):
  - **Add tags with `GameplayTagsToolset.GameplayTagsToolset.AddTag {tagName, comment: "", tagSource: "Allies.ini"}`.** It writes straight into `Config/Tags/Allies.ini` (sorted) and the editor knows the tag at once: no ini hand-edit, no restart. Check with `ListTags {parentTag: "Unit.Type.Building"}` and `git diff` on the ini. `RenameTag` / `RemoveTag` exist too (only with the user's OK).
  - New button-only GA = `AssetTools.duplicate` of a finished button-only one (`GA_Build_USBarracks`, which carries the placeholder comment; not `GA_Build_USPowerPlant`, which became a real build ability on 2026-12-19), then `set_properties` `AbilityIcon` on the new CDO, `compile_blueprint`, `save_assets`. The comment comes with the copy.
  - `StartPIE` needs `{options: {bSimulate, playMode: "PlayMode_InViewPort", warmupSeconds}}`. The D7's live `DefaultAbilities` can be read from the PIE actor (`find_actors` with the D7 class), but the HUD build menu can't be captured: the user checks it by eye.
- 2026-12-19, navmesh rework on `BP_BuildingBase` (details in the building doc §3.1):
  - **A `NavModifierComponent` measures its bounds once, when it registers**, from the owner's components that have collision enabled and Can Ever Affect Navigation (their BodySetup convexes). Turning it on or off doesn't matter. An SCS modifier registers before the construction script runs, so meshes set there are missed. Add it with `Game|AddComponentbyClass` (`Class "/Script/NavigationSystem.NavModifierComponent"`) at BeginPlay, after the meshes are set. **Diagnosis trick:** nudge the actor 1 cm in PIE. If the hole appears then, it is a stale-bounds problem.
  - Not callable from Blueprint: `SetCanEverAffectNavigation` and `RefreshNavigationModifiers`. Set the flag as a component default (`bCanEverAffectNavigation` via `set_properties`) and rely on the BeginPlay order.
  - A component only counts for the editor navmesh bake if it blocks Pawn or Vehicle. An `OverlapAll` copy is never baked, but a NavModifier still measures it.
  - **Placed level actors keep old per-instance values** when the Blueprint gets a new component or a changed default (`bVisible`, cast shadow, the ISM nav flag). Fix them with `set_properties` on the level instance plus a map save, or have the user re-place them.
  - Argument names: `find_nodes {graph, title: ''}`, `arrange_nodes {graph, nodes}`, `add_object_function_param {…, object_class}`, `connect_pins` / `break_pins {output_pin, input_pin}` (PinID dicts from `get_node_infos`), `search_subclasses {class_name}`.
  - DSL: `MakeArray` of names needs typed items: `(MakeArray (Utilities|Name|MakeLiteralName "NavPart"))`. A plain string fails and the write is rolled back. Components of a class: `Actor|GetComponentsByClass`.
  - `RecastNavMesh` `cellHeight` can't be read and aborts the whole script. Read RecastNavMesh properties one at a time.
- 2026-12-19, FitBoxToBuilding (new variables on a parent Blueprint):
  - **A new member variable starts at its type default (false/0) everywhere it already exists.** That includes the parent CDO, every existing child CDO, and **every placed level instance**. Setting the parent CDO afterwards reached neither the children nor the placed copies. Fix: set the parent CDO, then each child CDO, compile each child, then `set_properties` on each placed instance, and the user saves the map. Placed instances rerun their construction script on that `set_properties`, so the result shows at once. Faster for a new bool switch: give it the safe meaning at false, so no instance needs touching.
  - Multi-output pure nodes in the DSL: `(bind (org ext rad) (Math|BoxSphereBounds|BreakBoxSphereBounds b))` binds the outputs in pin order. The read-back shows it lossily; check the wiring with `get_node_infos` (keys: output pin `connected_pins` → node + `index_id`).
  - Node IDs found: `StaticMesh|GetBounds` (self = mesh, returns BoxSphereBounds), `Math|Trig|Cos(Degrees)` / `Sin(Degrees)`, `Math|Float|Absolute(Float)`, `Components|Box|SetBoxExtent` (`InBoxExtent`, `bUpdateOverlaps`), `Transformation|SetRelativeLocationAndRotation` (`NewLocation`, `NewRotation`), `Transformation|SetRelativeScale3D` (`NewScale3D`), `Math|Transform|TransformLocation` (`T`, `Location`), `Variables|Default|GetBox` (the `Box` component).
  - Struct-valued HUD settings (`BuildingHealthBarSettings`): read the whole struct, change one key, write it all back, and compare every other field before vs after in the same script.
  - Headless Blender for read-only measuring (`blender.exe -b file.blend --python script.py`) leaves the user's open Blender untouched; use it when Unreal has no tool for the data (vertex positions).
