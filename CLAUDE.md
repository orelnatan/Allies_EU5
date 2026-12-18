# Allies — project guide for Claude

## Session start (do this first)
At the start of every session, before answering the user's first request, read
`Content/Workflows/Template Preffix.md` in full. It is the user's own project brief:
the game vision and the RTS template it is built on.

## The project
- **Allies** is a WW2 real-time strategy game in **Unreal Engine 5.8**, Blueprint-first (no C++ `Source/` in the game project).
- Gameplay inspired by *Generals: Zero Hour*; atmosphere and narrative by *Call of Duty 2*, *CoD: WWII*, *Stalingrad* (2013) and *Fury*.
- Planned: Allies (USA, Great Britain, Russia) vs. Axis (Germany, Japan); Skirmish, Multiplayer, three campaigns (USA, Russia, GB).
- Content layout: `Content/Factions/<Faction>/{Buildings,Units}`, `Content/Bases` (shared base classes such as `BP_BuildingBase`, `BP_WorkAreaBase`, `BP_BuildBuildingBase`), `Content/Framework`, `Content/Maps` (DesertMountains, TropicalIsland — World Partition).

## The RTS template (RTSUnitTemplate plugin)
- Plugin source: `Plugins/RTSRPGUn5ea1cf63ca70V9/Source/`. Hybrid MassAI + Character + Gameplay Ability System, multiplayer-ready. C++ classes are meant to be used as Blueprint parents.
- **Official docs:** offline copy of Silvan's wiki in `Plugins/RTSRPGUn5ea1cf63ca70V9/Source/Wiki/` (`README.md`, `01_Overview`, `02_QuickStart`, `03_Guide`, `04_Reference_Index`, `Reference/01_actors.md` … `39_widgets.md`). Don't read it at session start. Whenever a task touches a template system (units, buildings, WorkArea, abilities, camera, HUD, fog of war, Mass, etc.), Grep the folder for the class or keyword and read only the matching file or section before answering or changing anything. How to search it and how to refresh it: `rts-template` skill.

## Workflow docs (`Content/Workflows/`)
Read the matching doc before doing that kind of task:
- `Building Pipeline – Blender → Unreal.md`: turning a building model into an RTS building Blueprint
- `Generate units in TripoAI - Vehicles.md` and `Create units state versions - Vehicles.md`: vehicle pipelines
- `Template Preffix.md`: project brief (read every session, see above)
- `Cursor workflow.md`: the user's preferred step-by-step working style
- `UE 5.8 MCP integration.md`: Unreal MCP setup

## Tools: MCP (configured in `.mcp.json`)
- **unreal-engine**: Epic's native UE 5.8 MCP server at `http://127.0.0.1:8000/mcp`. The editor must be open with the server running.
- **blender**: `uvx mcp-for-blender`. Blender (5.2) must be open with the MCP add-on server running.
- Blender source files live **in this repo** under `SourceArt\` (since 2026-12-16; outside `Content`, so Unreal ignores them; `.blend` goes through Git LFS): `SourceArt\Factions\<Faction>\Buildings\<Building>\` (`.blend` + `Textures\`), construction-scenery kits in `SourceArt\Factions\<Faction>\ConstructionScenery\`, shared scenery textures in `SourceArt\Shared\ConstructionScenery\`. The original Tripo download of each building lives in `<Building>\Origin\` (FBX + textures) and **is committed** as a backup (since 2026-12-18). FBX exports from Blender go into an `Export\` folder (git ignores `SourceArt/**/Export/`), are temporary and never committed. Commit a `.blend` at milestones, not after every save (LFS keeps every pushed version). Texture paths in `.blend` files must be **relative** (`//Textures/...`) so they survive folder renames.

## Project skills (`.claude/skills/`)
`allies-unreal`, `rts-template`, `plugin-cpp`, `upstream-update`, `building-pipeline`, `construction-site`, `scenery-kit`, `vehicle-pipeline`. They load automatically when a task matches. After every template update (fork merge of Silvan's upstream), run the audit in `upstream-update` and log what changed there.
Generic Unreal MCP know-how comes from Epic's plugin `unreal-engine-skills` (installed at user scope; skill `unreal-engine-skills-for-claude-code:unreal-mcp`). Our `allies-unreal` skill adds the project-specific layer on top. After a task succeeds, add new lessons to the matching skill's "Lessons log" (with the user's OK).

## Working rules
- **Plan first, then wait for the user's go-ahead.** Before changing anything (files, Unreal, Blender, git), explain the plan as a numbered roadmap and wait for an explicit OK. Read-only inspection is fine.
- Put event-graph work in its own isolated step of the roadmap.
- Blueprint graphs: small reusable functions with thin events, and a 2–3 line human-readable comment on every graph and function (details in the `allies-unreal` skill).
- MCP changes in Unreal and Blender apply instantly. Say clearly what was changed, and remind the user to save, or not to save, as appropriate.
