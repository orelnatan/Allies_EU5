---
name: construction-site
description: Zero Hour-style construction sites in Allies — the site appears at placement (0 %, foundation visible), the building rises out of the ground with a 0–100% label while a dozer builds it, the site survives its dozer, and generic scenery (fence, props, scaffolding, animated crane) sizes itself to any building, rises and sinks. How the template's AConstructionUnit/WorkArea flow works, our plugin changes (spawn at placement, AI cleanup, dozer stop), how BP_ConstructionUnitBase drives the rise and BP_ConstructionSceneryBase, the per-building recipe for adding a site to any new building, and every pitfall found in Phases 1–3a. Use when adding a construction site to a building, debugging an invisible/misplaced site or scenery, a ghost that reappears, a wrong health bar or thumbnail on a site, a dozer that misbehaves around a site, tuning the scenery size, swapping in real scenery meshes (3b), or rolling sites out to other buildings (Phase 4).
---

# Construction sites (site at placement, building rises with %, scenery)

Phase 1 built 2026-12-06, Phase 2 and Phase 3a (placeholder scenery) finished 2026-12-08, all for the US Command Center. Read this whole skill before touching sites; most of it is about template behavior that is invisible from the Blueprints.

## What the player sees (Phases 1, 2, 3a done)
1. Place the ghost (WorkArea) → the ghost disappears at once and a **0 % site** appears in its place: the bottom 3 % of the building as a foundation, a big "0%" label, health bar, selection ring and the building's thumbnail. It is clickable before the dozer arrives.
2. The dozer drives over and builds → the building rises with progress.
3. Dozer stops / leaves / dies → the site and its % stay, the ghost stays hidden. Any dozer sent to the site (select dozer, click the site) resumes from the same %.
4. Site destroyed while a dozer is on its way → the dozer stops on the spot.
5. 100 % → the template removes the site and spawns the real building in exactly the spot where the risen mesh stands (near-seamless swap).
6. Shift-chained placements each get their own 0 % site immediately.
7. AI: a 0 % site nobody ever builds on is removed with its area and refunded by the AI orphan cleanup.
8. Scenery (3a, placeholder shapes): at placement a fence (entrance gap on the +X side) and WW2 ground props pop out of the ground (0.6 s). At 5 % scaffolding and a crane rise (1.5 s). The crane swings and its trolley runs only while progress increases (stops ~1 s after the dozer stops). At completion or when the site is killed everything sinks (2 s). It hides with the site in fog of war. One generic scenery fits every building by measuring it — no per-building scenery.

## How the template flow works (verified in source)
- **Who decides the site class:** `AWorkArea::ConstructionUnitClass`, BUT the build ability's own `ConstructionUnitClass` **overrides it** when the work area is spawned (`WorkingUnitBase.cpp` ~625). Set it on **both** `GA_Build_<B>` and `BP_WorkArea_<B>`, or the ability's value wins silently.
- **Spawn code:** `AWorkArea::SpawnConstructionUnit(Builder, Progress)` (moved there by us from `UUnitStateProcessor::HandleWorkerOrBuildingCastProgress`, unchanged). Order: `SpawnActorDeferred` → copy the building's `DefaultAttributeEffect` + investment effects → `SeedIndicatorFootprint` (HUD footprint from the building's tagged `BoxCollision` box) → `ApplyBuildingFootprintScale` → **fit scale** to the WorkArea mesh bounds (`×2 × ScaleConstructionUnit`, then `ClampConstructionScale`) → `FinishSpawning` → `AConstructionUnit::AlignConstructionToArea` (centres the site's **visible mesh bounds** on the WorkArea pivot, bottom on the ground) → animations → health = max(progress, 5 %).
- **Two callers:**
  - Template path: the working dozer at 5–10 % progress (`HandleWorkerOrBuildingCastProgress`), only if no site exists yet.
  - Our path: `AExtendedControllerBase::DropWorkAreaForUnit` at placement, if `bSpawnConstructionUnitOnPlacement` (see Plugin changes).
- **Blueprint components don't exist yet during the fit** (SCS runs in `FinishSpawning`), so the fit only sees native components and produces arbitrary scales (up to ~8×). We pin the scale with `MinConstructionScale = MaxConstructionScale = 1`.
- **Progress:** the WorkArea's `CurrentBuildTime / BuildTime`, both replicated; only a working dozer writes `CurrentBuildTime`, and a new dozer resumes from it. The site's health is ramped to the progress fraction by the template (capped at progress, never below 5 %).
- **Visibility:** sites are spawned invisible (`SetCharacterVisibility(false)`) and only become visible through Mass. **A site that never calls `SetupMassOnBuilding` in its BeginPlay stays invisible forever** (the original "empty site" bug).
- **Ghost hiding:** `AWorkArea::bHideMeshOnBuildStart` hides the ghost via `SetVisibility` when `StartedBuilding` turns true; the template calls `SetStartedBuilding(false)` whenever the worker stops and that **shows the ghost again**. Our site re-hides it every timer tick (`HideWorkAreaGhost`) — with the site spawned at placement this hides the ghost immediately.
- **Survival / cleanup:** human players' areas are never auto-removed. Site dies → the area is destroyed (`WorkArea` Tick + the Dead handler in `UnitStateProcessor`). An area being destroyed does **not** remove its site on its own.
- **Site death and its dozer:** the Dead handler resets `CU->Worker` to its placeholder state — now only if that worker is still on this site's area (our guard).
- **Dozer when its area vanishes:** `GoToBuild` → `GoToBase` (harvester "return home") → no base → `Idle`. Idle never touches a worker's movement, so without our fix the dozer drove on to the empty site. Our fix stops it in GoToBase's no-base branch. A dozer that *has* a resource base would still drive home (open, see Roadmap).
- **Ticking is off:** `AConstructionUnit` disables actor tick in C++ → drive Blueprint logic with a looping timer.
- **Template animations:** non-drone sites get rotate/oscillate/pulsate multicasts at spawn; we zero them (`DefaultRotateDegreesPerSecond 0`, `DefaultOscOffsetA/B 0`, `bPulsateScaleDuringBuild false`).
- **HUD health bar:** drawn by the HUD (`AHUDBase`, `bEnableHealthBars`), not by the `Healthbar` widget component. Position = site actor location + `ConstructionHealthBarSettings.HeightOffset`; width ∝ footprint (`IndicatorFootprintBoxExtent` / `IndicatorFootprintCapsuleRadius`). Settings on `/Game/Framework/BP_RTSHudDrawer`.
- **Dozer arrival:** `GoToBuildStateProcessor` measures the arrival distance from the area's footprint (`ConstructionUnitReachFactor`), so a site standing there before the dozer arrives does not trap it (the CC site capsule 164.5 sits inside the site obstacle).
- **Control-bar thumbnail:** the selected unit's `UnitIcon`.

## Plugin changes (fork, all marked `// Allies:`)
1. **Footprint fix** (Phase 1, `ConstructionUnit.cpp` `SeedIndicatorFootprint`): reads the building's `BoxCollision` box × its relative scale (Mass uses the scaled extent) → site health bar/ring match the finished building.
2. **Spawn at placement** (Phase 2):
   - `WorkArea.h`: `bSpawnConstructionUnitOnPlacement` (Construction, default **off** = template behaviour), `SpawnConstructionUnit(Builder, Progress)`, `IsUntouchedPlacementSite()`, `bConstructionUnitSpawnedOnPlacement`.
   - `WorkArea.cpp`: `SpawnConstructionUnit` (moved code; builder optional → team from the area, `CastTime` = `BuildTime`).
   - `ExtendedControllerBase.cpp` `DropWorkAreaForUnit`: after placement + payment, server only, not for extension areas or `bConstructionUnitBuildsAlone` → spawn at 0 %. Normal drop passes the dozer as `Worker`; a Shift-chain step passes none (that dozer doesn't build it).
   - `UnitStateProcessor.cpp`: the 5–10 % path calls `SpawnConstructionUnit`; the site Dead handler resets its worker only if `Worker->BuildArea` is still this site's area.
3. **AI cleanup** (`WorkArea.cpp` `TickAiOrphanCheck` + `AbandonIfUnclaimed`): an untouched placement site (`bConstructionUnitSpawnedOnPlacement && !StartedBuilding && CurrentBuildTime == 0`) is no claim; the cleanup destroys that site with the area and refunds if `IsPaid`. Human areas are never touched.
4. **Dozer stops when its site dies** (`GoToBaseStateProcessor.cpp`, no-base branch): `StopMovement` before switching to Idle.

Header changes need the full closed-editor build; `.cpp`-only changes work with Live Coding (see `plugin-cpp`).

## Our Blueprints
### `BP_ConstructionUnitBase` (`/Game/Bases`) — shared by every building
- **Class defaults:** `bUseSkeletalMovement = false` (ISM mode), `ConstructionScaleMultiplier 0.5`, `MinConstructionScale 1`, `MaxConstructionScale 1`, `ScaleZ false`, `DefaultRotateDegreesPerSecond 0`, `DefaultOscOffsetA/B (0,0,0)`, `bPulsateScaleDuringBuild false`.
- **`ISMComponent`:** `/Engine/BasicShapes/Cube` at scale 0.01, no shadow — an invisible placeholder; Mass in ISM mode expects a mesh there.
- **Components:** `RiseMesh` (StaticMeshComponent, no collision, no nav, no decals, **no mesh on purpose**) and `ProgressWidget` (WidgetComponent, Screen space, `/Game/UI/WBP_ConstructionProgress`, draw at desired size, pivot 0.5/0.5).
- **Variables:** `bRiseInitialized`, `RiseTargetTransform`, `RiseHeight`, `RiseProgress`, `RiseFoundationFraction` (0.03 = bottom 3 % visible at 0 %; set on the child too).
- **EventGraph `BeginPlay`:** `SetupMassOnBuilding(MassActorBindingComponent)` → `RiseMesh.SetHiddenInGame(true)` → `SetTimerByFunctionName("UpdateConstructionRise", 0.033, looping)`. **No immediate first update** — see pitfalls.
- **Functions:**
  - `UpdateConstructionRise`: `HideWorkAreaGhost` → if not initialized `InitConstructionRise` → if initialized `ReadRiseProgress` + `ApplyConstructionRise`.
  - `HideWorkAreaGhost`: WorkArea valid and its `Mesh` visible → `Mesh.SetVisibility(false)`.
  - `EnsureRiseMesh`: if `RiseMesh` has no mesh, use the WorkArea mesh's static mesh (the asset's own materials, not the runtime ghost MIs).
  - `InitConstructionRise` (waits until `WorkArea` is valid — on clients it replicates later): `EnsureRiseMesh`, `RiseTargetTransform = WorkArea.Mesh` world transform, `RiseHeight = (LocalBounds.Max.Z − Min.Z) × target scale Z`, unhide `RiseMesh`.
  - `ReadRiseProgress`: `RiseProgress = max(RiseProgress, clamp(CurrentBuildTime / max(BuildTime, 0.001)))` — never goes back.
  - `ApplyConstructionRise`: `RiseMesh` world transform = target with Z − `RiseHeight × (1 − clamp(RiseFoundationFraction)) × (1 − progress)`; `ProgressWidget` at target + half height; text = `round(progress×100) + "%"`.
- Runs on every machine (timer + replicated WorkArea/progress), so it works in multiplayer without RPCs.
- **Scenery hookup (3a)** — category "Scenery": variables `Scenery` (object ref to `BP_ConstructionSceneryBase`), `bSceneryTried`, `bSceneryFogVisible` (default true; set on the child too). The only edit to the Phase 1 graph is **one call node** `UpdateScenery` after `ApplyConstructionRise` in `UpdateConstructionRise`.
  - `UpdateScenery`: once `bRiseInitialized`, spawn once (`SpawnScenery`), then every tick `Scenery.SetProgress(RiseProgress)`.
  - `SpawnScenery`: skipped on a dedicated server; `SpawnActorFromClass(BP_ConstructionSceneryBase)` at the site transform → `MeasureAndBuild(WorkArea)` → `StartScenery(RiseProgress)` → `SetSceneryVisible(bSceneryFogVisible)`. The class is set on the node (MCP can't create class-reference variables).
  - `RemoveScenery`: `SinkAndDestroy`, clear the ref; safe to call twice.
  - `ForwardSceneryFog(bVisible)`: only on change; stores the value for a scenery spawned later.
  - EventGraph (below the BeginPlay chain): `OnFogVisibilityChanged` → `ForwardSceneryFog`; `IsDead` → `RemoveScenery` (sinks at once when killed); `EndPlay` → `RemoveScenery` (completion and any other removal).

### `BP_ConstructionSceneryBase` (`/Game/Bases`) — one generic scenery for every building
- Actor, **not replicated** (each machine spawns its own; visuals only), tick off by default (`bCanEverTick` true, `bStartWithTickEnabled` false), every piece NoCollision / no nav / no decals.
- **Components:** `GroundGroup` (stage A, before 5 %) with ISMs `FencePanels`, `FencePosts`, `Crates`, `Sandbags`, `SteelTubes`, `Planks`, `Bricks`, `Barrels`; `BuildGroup` (stage B, from 5 %) with ISMs `ScaffoldPoles`, `ScaffoldPlanks` and the crane hierarchy `CraneRoot → CraneTower`, `CraneSlew → CraneArm`, `CraneCounterweight`, `CraneTrolley → CraneCable`, `CraneHook` (static meshes). One ISM per piece type = one draw call each. Rise/sink = moving a whole group's Z (underground parts are hidden by the terrain).
- **Placeholder look (3a):** engine basic shapes (Cube/Cylinder/Sphere, 100 cm, so ISM scale = size/100) with 4 MIs in `/Game/Bases/ConstructionScenery/Placeholders/` (`MI_Placeholder_Wood/Props/Steel/Crane`, parent `BasicShapeMaterial`, `Color` param).
- **Settings (category "Scenery", instance editable) — current defaults:** `FenceMargin 220`, `FencePanelLength 160`, `FenceHeight 140`, `FenceGapPanels 2`, `ScaffoldModule 200`, `ScaffoldOffset 50`, `CraneHeightFactor 1.2`, `CraneMinHeight 0`, `StageBThreshold 0.05`, `GroundRiseDuration 0.6`, `StageBRiseDuration 1.5`, `SinkDuration 2.0`, `CraneAnimHold 1.0`, `CraneSlewSwing 25`; preview: `bPreviewInEditor`, `PreviewFootHalf (388.35, 367.22, 0)`, `PreviewHeight 772.5` (= CC). Scaffold top = `BuildHeight + 30` (literal in `BuildScaffold`).
- **API the site calls (the whole contract):** `MeasureAndBuild(WorkArea)`, `StartScenery(StartProgress)`, `SetProgress(NewProgress 0–1)`, `SetSceneryVisible(bVisible)`, `SinkAndDestroy()`.
- **Layout functions:** `MeasureAndBuild` (WorkArea ghost mesh local bounds × world scale → actor at the mesh location/rotation) → `BuildLayoutFromSize(Center, Half, Height)` → `ClearLayout`, `BuildFence` (`BuildFenceSide` ×4, gap on +X), `BuildProps` (8 clusters via `AddPropCluster` type 0–5, (−X,+Y) corner free), `BuildScaffold`, `BuildCrane` (at (−X,+Y), arm aimed at the centre; stores `CraneHeight`, `CraneArmLength`, `CraneCableLength`, `CraneBaseYaw`). Helpers `AddPiece`, `AddClusterPiece`.
- **Animation functions:** `StartScenery`, `SetProgress`, `ApplyVisibility` (build group visible only if fog-visible AND stage B), `SetSceneryVisible`, `SinkAndDestroy`, `UpdateAnimation` (from Event Tick; switches tick off when nothing moves).
- **Editor preview:** tick `bPreviewInEditor` on a placed instance → the construction script builds the layout from the preview size. For checks place a `TMP_` instance, capture, delete it, don't save the level.
- Every graph has a 2–3 line comment (made with `CommentTools`, see `allies-unreal`).

### `WBP_ConstructionProgress` (`/Game/UI`)
One TextBlock `PercentText` (variable): Roboto Bold 28, outline 2 black, shadow (2,2) 60 %, centred.

### Work areas
`BP_WorkAreaBase` and every `BP_WorkArea_<B>`: `bHideMeshOnBuildStart = true`, `bSpawnConstructionUnitOnPlacement = true`.

## Recipe: add a construction site to a new building
Prerequisites: the building Blueprint `BP_<B>`, its work area `BP_WorkArea_<B>` with a **merged ghost mesh** `SM_<B>_Ghost` positioned so the ghost matches the spawned building (see the building pipeline doc), and `GA_Build_<B>`.
1. **Create the child** `BP_Construction_<B>` in `/Game/Factions/<F>/Buildings/<B>/`, parent `BP_ConstructionUnitBase` (`BlueprintTools.create` with `asset_type` = the parent class).
2. **Set on the child CDO** (parent CDO edits do NOT reach existing children — always set/verify on the child):
   - `MinConstructionScale 1`, `MaxConstructionScale 1`, `RiseFoundationFraction 0.03` (verify the other base defaults were inherited).
   - `CollisionCylinder`: **`CapsuleHalfHeight` first, then `CapsuleRadius`** (radius is clamped to the half height), both = the building's capsule.
   - `Healthbar` / `Timer` relative locations = the building's.
   - `UnitIcon` = the building's thumbnail (`<B>_Thumbnail`).
   - `bUseSkeletalMovement false` and `ISMComponent` cube 0.01 if they didn't inherit.
   - Leave `RiseMesh` empty — the WorkArea ghost mesh is picked up at runtime.
   - `bSceneryFogVisible true`, `bSceneryTried false` (scenery variables, verify they inherited).
   - **Scenery needs nothing else**: the child inherits `UpdateScenery` & co., and the scenery measures the building's ghost mesh by itself.
3. **Point both at the child:** `GA_Build_<B>.ConstructionUnitClass` and `BP_WorkArea_<B>.ConstructionUnitClass`.
4. **Work area child:** `bHideMeshOnBuildStart = true` and `bSpawnConstructionUnitOnPlacement = true` on `BP_WorkArea_<B>` (set on the child even though the base has them).
5. **Scenery preview (optional, before PIE):** place a `TMP_` `BP_ConstructionSceneryBase`, set `PreviewFootHalf` = half the ghost mesh's bounds × scale (X/Y, Z 0) and `PreviewHeight` = its height, tick `bPreviewInEditor`, capture, delete the actor, don't save the level. Check that the fence clears the building and the crane corner (−X,+Y) has room.
6. Compile all with `warnings_as_errors`, save exactly these assets, then the user tests in PIE: 0 % site with foundation at placement, ghost gone, site clickable with health bar + thumbnail before the dozer arrives, rises with %, survives a stopped/killed dozer, another dozer resumes, dozer stops if the site is killed on its way, clean swap at 100 %; scenery: fence + props at placement, scaffold + crane at 5 %, crane moves only while building, everything sinks at completion and when the site is killed, hidden in fog.
7. If the building's `BoxCollision` box is scaled, the footprint fix already sizes the bar; if the bar still differs, compare the live building's `Box` (scale!) in PIE.

**Scenery for an unusual building** (very tall, very long, odd crane corner): first try the shared settings. If one building really needs its own values, make a child `BP_ConstructionScenery_<B>` with changed defaults and let the site spawn it: in the editor add a variable `SceneryClass` (Class Reference to `BP_ConstructionSceneryBase`) to `BP_ConstructionUnitBase` by hand (MCP can't create class variables), feed it into `SpawnScenery`'s spawn node, set it per `BP_Construction_<B>`.

## Pitfalls (each one cost a test round)
- Site class set only on the WorkArea → the ability's class wins.
- No `SetupMassOnBuilding` → site invisible, no health bar.
- `RiseMesh` given a mesh before `AlignConstructionToArea` (calling the update in BeginPlay, or a mesh on the component default) → the template centres on the **ghost mesh's** visual centre → site actor ~1.4 m off toward the back → HUD health bar "behind the building". Keep `RiseMesh` empty until the first timer tick.
- Ghost reappears when the dozer stops → needs `HideWorkAreaGhost` every tick, not only `bHideMeshOnBuildStart`.
- Fit scale ~8× without the Min/Max clamp → oversized capsule/health bar.
- Capsule radius set before half height → silently clamped (read back 88 instead of 164.5).
- Spawning a site earlier than the template did opens new windows the template never had to handle: a dozer driving toward a site that can die (→ the GoToBase stop fix), a site whose worker has moved on (→ the Dead-handler guard), an AI site nobody builds (→ the cleanup rule). Check each such window when changing the timing again.
- An area being destroyed leaves its site standing — any code that removes an area early must remove an untouched site too.
- A dozer that is "Idle" can still be driving: Idle keeps the last Mass move target. To make a worker stop, call `StopMovement`.
- Scenery is local and unreplicated on purpose; don't spawn it on the server only (clients would see nothing) and don't spawn it on a dedicated server (no one sees it).
- The scenery must start from the site's own timer (`UpdateScenery` after `ApplyConstructionRise`), not BeginPlay: the WorkArea reference replicates later on clients.
- Pure-node re-evaluation: in `UpdateAnimation` each alpha is set, then read back with a fresh getter — a bound pure expression would be recalculated after the set and add the step twice.
- Template site removal: completion and death both end in `EndPlay`; `IsDead` comes earlier on death, so both call `RemoveScenery`.

## Known open points
- After a site dies, the dozer's `BuildArea` can still point at the destroyed area (seen in PIE 2026-12-08); harmless (all checks use `IsValid`), not fixed.
- A dozer with a resource base would drive home instead of stopping when its site dies (matters once trucks harvest supplies); an opt-in "always stop" switch was proposed.

## Roadmap
- **Phase 3a (done 2026-12-08):** generic placeholder scenery, see above.
- **Phase 3b — art kit:** low-poly WW2 meshes made in Blender (fence panel + post, crate, sandbag, steel tube, plank, brick stack, barrel, scaffold pole + plank, crane tower/arm/counterweight/trolley/cable/hook). Swap = set each ISM / crane component's `StaticMesh` + materials in `BP_ConstructionSceneryBase`; **no logic change** as long as each mesh is modelled at **100 cm per unit size with the pivot at its centre** (like the engine basic shapes it replaces), otherwise adjust `AddPiece`'s scale rule or the per-piece sizes.
- **Phase 3c:** tune the Command Center's look once the real meshes are in (settings only).
- **Phase 4:** roll out to Barracks, Supply Center, War Factory with the recipe above (each needs its building + work area first). Sites and scenery come with the recipe.
- Later: multiplayer test (clients: site at placement, rise, %, ghost hiding, scenery on every client and per-player fog), polish.
