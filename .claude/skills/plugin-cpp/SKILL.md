---
name: plugin-cpp
description: Safely changing the RTSUnitTemplate plugin's C++ code — where code lives, how the user's fork and upstream are set up, how to build (Live Coding vs full rebuild), coding conventions, and keeping changes mergeable with future template updates. Use for any C++ change, compile error, or template update/merge.
---

# Changing the plugin C++

## Repo setup (important)
- The **game repo ignores `/Plugins/`**. The plugin source is its **own git repo** at `Plugins/RTSRPGUn5ea1cf63ca70V9/Source/`:
  - `origin` = the user's fork, `github.com/orelnatan/RTSUnitTemplate`
  - `upstream` = the original, `github.com/SilvanTeufel/RTSUnitTemplate`
- So C++ changes are committed **in the plugin repo** (`git -C "Plugins/RTSRPGUn5ea1cf63ca70V9/Source" ...`), not the game repo.
- **Rule: never commit or push yourself.** Only give the commit message (one per repo when both changed); the user commits and pushes by hand.
- **Rule: stay on the default branch** (game repo: `master`, plugin repo: `main`). Never create or switch to another branch unless the user asks for it.
- Template updates = `git fetch upstream` + merge into the fork (done before, e.g. "Merge upstream/main"). Keep our diffs small so merges stay easy. **The audit after an update, the inventory of all our fork changes and the log of what upstream added are in the `upstream-update` skill.**
- The repo holds **only `Source/`**: the plugin's `Content/` (assets) is the Fab copy and is never updated by a merge. New upstream features that load assets run without them.
- `.uplugin` and `Config/` sit **outside** `Source/`, so they are not in either repo. Mention it if a change touches them.

## Where code lives
- Module `RTSUnitTemplate` (Runtime): `Source/RTSUnitTemplate/Public/<Area>/*.h`, `Private/<Area>/*.cpp`, `RTSUnitTemplate.Build.cs`.
- Module `RTSUnitTemplateTests` (DeveloperTool).
- Areas: Actors, Animations, Characters (Unit, Camera), Controller, Core, GAS, Hud, Mass (States, Replication, Avoidance, …), Save, System, Subsystems, Widgets. Use the `rts-template` skill to find the right class.

## Rules for a change
1. **Prefer Blueprint.** Touch C++ only for what Blueprint can't do: performance, Mass processors, new UPROPERTY/UFUNCTION exposure, engine-level behavior.
2. **Smallest diff that works.** Don't reformat or reorder existing code, because that creates merge conflicts with upstream.
3. Prefer **extension points**: `UPROPERTY(EditAnywhere, BlueprintReadWrite)` toggles that default to the old behavior, `BlueprintNativeEvent`/`BlueprintImplementableEvent` hooks, or a subclass, over rewriting template logic. Use existing template hooks first (e.g. `AWorkArea::IsPlacementAllowed` since 2026-12-12). For a **Mass processor** use a console variable (`TAutoConsoleVariable` in the `.cpp`) instead of a UPROPERTY: processors aren't edited in Blueprint, and it keeps the change `.cpp`-only (Live Coding) and switchable in PIE.
4. Mark our edits with a comment `// Allies:` and a short reason, so they are easy to find during merges.
5. Respect multiplayer: server-authoritative changes, `Replicated`/`ReplicatedUsing`, `Server`/`NetMulticast` RPCs as the surrounding code does.
6. Mass code: follow the existing processor/fragment/tag patterns in `Mass/`. Mind processor execution order and game-thread vs worker-thread access.

## Building
- **Rule: never run Live Coding or a build yourself.** After a C++ change, tell the user which one is needed and wait for them to report the result.
- Engine: `C:\Program Files\Epic Games\UE_5.8\`. The game project is Blueprint-only, so the plugin is the only C++.
- **Live Coding** (editor open, `Ctrl+Alt+F11`, run by the user): fine for `.cpp` body changes.
- **Full rebuild needed** for header changes (new UPROPERTY/UFUNCTION, new classes, changed structs/reflection): the user closes the editor and runs (verified 2026-12-05, PowerShell):
  ```
  & "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" AlliesEditor Win64 Development "-Project=c:\Users\Orel Natan\Documents\Unreal Projects\Allies\Allies.uproject" -WaitMutex
  ```
- After building: open the editor, check the Output Log for errors, then test in PIE.
- Never edit `Binaries/` or `Intermediate/`.

## Reporting
For each change, tell the user: the files and functions touched, why, whether it needs a full rebuild or just Live Coding, how to test it, and the suggested commit message for the plugin repo.

## Lessons log (append after real tasks)
- 2026-12-05: twice, plugin changes only took effect after ANOTHER compile (the editor ran a build without the newest code, although new UPROPERTYs were already visible). After C++ changes prefer the full build with the editor closed, and if PIE shows no effect, suspect the binary first: ask for another closed-editor build before debugging the code.
- 2026-12-06: `AConstructionUnit::SeedIndicatorFootprint` read the building's `BoxCollision` template unscaled while the Mass binding uses the scaled extent → construction-site health bars ~6.5× too small. Fixed with `GetUnscaledBoxExtent() * GetRelativeScale3D().GetAbs()` (a Blueprint component **template** is unregistered, so its world/scaled getters can't be trusted; use the relative scale). `.cpp` only → Live Coding. Lesson: the template's comments can lag behind its code (the comment still claimed the binding was unscaled) — verify both sides in source.
- 2026-12-08 (construction sites Phase 2): to reuse a big inline template block, MOVE it into a function on the owning class (here `AWorkArea::SpawnConstructionUnit`) and call it from the old spot — one copy, behaviour unchanged, small merge surface. When behaviour looks wrong at runtime, measure it in PIE before fixing (ObjectTools on `/Memory/UEDPIE_0_...` actors + the template's `[Bauweg]`/`[BauplatzWeg]` log lines gave positions and states): it confirmed the "Idle but still driving" cause in one round.
- Prefer Blueprint workarounds first and only touch C++ when the user agrees; the user asked to keep plugin changes minimal while a feature is being shaped.
- Placement rules (ghost rotation, red ghost on units/buildings/fog, non-walkable site) live in `AWorkArea` (Placement category) and `AExtendedControllerBase`; all toggles default off and are switched on in `BP_WorkAreaBase` + each child work area.
  - **Every rule is checked twice:** the client's red ghost (`IsGhostPlacementBlocked(..., bServerCheck=false)`, every 0.1 s) and the drop in `DropWorkAreaForUnit` (`bServerCheck=true`). The two must give the same answer, with the drop check equal or a little more lenient, never stricter. Otherwise a clear ghost is refused.
  - **2026-12-16, vision rule:** the ghost reads the fog mask texture (`AWorkArea::IsFootprintRevealedLocally`), but the drop check did circle maths (`IsFootprintSeenByTeam`, sight + 100). The mask rounds the radius to pixels (DesertMountains: 20000 cm / 256 px = 78 cm) and adds a 10 % soft edge, so it reaches ~2200 cm at sight 2000, about 1 m further. A clear ghost at the fog edge was refused. Fix: `IsFootprintSeenByTeam` computes each seer's reach exactly as `AFogActor::UpdateFogMaskWithCircles_Local` draws it (+1.5 px margin); no fog actor → old +100. If the fog drawing ever changes (radius, falloff, texture size), change `RevealReach` with it.
  - The vision refusal now logs `DropWorkAreaForUnit: Aborted by the placement rules…`. All drop refusals log a reason. If a drop is refused, read the log first: the line names the rule, so you don't have to rule the others out.
  - Diagnosing a refusal: start PIE, have the user reproduce it, then `LogsToolset.GetLogEntries` with pattern `DropWorkArea|Aborted|rejected|\[Drop\]`. Note: `[Bauweg] … WorkArea GESETZT` is logged when the ghost **spawns** (button press), not at the drop.
- 2026-12-12 (after the upstream update): upstream changed what `bResistPush` means (two heavy units now both make way), so tanks floated sideways when a dozer touched them. Fixed in `UnitSeparationProcessor.cpp` with `FClumpUnitInfo::bIsStanding` + CVar `rts.Separation.HeavyStandingHolds` (the standing heavy unit holds). `.cpp` only, Live Coding, worked first time. Details in `upstream-update` §4.
- 2026-12-19 (building navmesh): a template flag (`CanManipulateNavMesh`) was checked on one call path only. The build-finish and landing paths called `Multicast_RegisterBuildingAsObstacle` directly. Fix: one guard **inside the called function** instead of at each caller, so it covers all callers and any future ones with the smallest merge surface. `.cpp` only, Live Coding, worked first time. Lesson: when a flag "doesn't work", grep every caller of the function it gates (`Grep "FunctionName"`), not just the one next to the flag. Another lesson: a Blueprint change (here: a bigger box) can make an old, invisible template bug visible, so don't assume the new change is the cause.
- 2026-12-11 (camera step 2b): added `ACameraBase::MinZoomInArmLength`, which replaces the hard-coded 100 floor in `ZoomIn`. It defaults to 100, so behavior is unchanged until a Blueprint sets it. It's clamped with `FMath::Max`, so a fast scroll can't pass it. Only player zoom-in is limited; scripted zooms (`ZoomInToPosition`, third person, speak zoom) are left alone. A header change means a full build with the editor closed; it worked on the first build. After the build, the new property read its default (100) on the Blueprint CDO. Then: set it, compile the Blueprint, save, and check the live PIE actor (see the `mcp-cdo-compile` memory / `allies-unreal` lessons).
