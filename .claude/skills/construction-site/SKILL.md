---
name: construction-site
description: Zero Hour-style construction sites in Allies — the site appears at placement (0 %, foundation visible), the building rises out of the ground with a 0–100% label while a dozer builds it, the site survives its dozer, and generic scenery (fence, props, scaffolding, animated crane) sizes itself to any building, rises and sinks. How the template's AConstructionUnit/WorkArea flow works, our plugin changes (spawn at placement, AI cleanup, dozer stop), how BP_ConstructionUnitBase drives the rise and BP_ConstructionSceneryBase, the per-building recipe for adding a site to any new building, the faction scenery hookup (SceneryClass, Kit slots, crane proportions, physics cable + hook), the per-building scenery layout (S_SceneryLayout on each site: parts on/off, prop types, PropAmount, sizes, seeded variety so every site looks different, crane side), and every pitfall found in Phases 1–3b. Use when adding a construction site to a building, debugging an invisible/misplaced site or scenery, a ghost that reappears, a wrong health bar or thumbnail on a site, a dozer that misbehaves around a site, tuning the scenery or crane size, giving a building its own scenery layout (no crane, fewer props, only sandbags…), a cable/hook that misbehaves, or rolling sites out to other buildings (Phase 4). For making a faction's scenery meshes/materials use the scenery-kit skill.
---

# Construction sites (site at placement, building rises with %, scenery)

Phase 1 built 2026-12-06, Phase 2 and Phase 3a (generic scenery) finished 2026-12-08, Phase 3b (USA art kit, faction kits, crane proportions, cable + hook) finished 2026-12-09, per-building layout + variety ("Option B") finished 2026-12-11, all for the US Base Headquarters. Read this whole skill before touching sites; most of it is about template behavior that is invisible from the Blueprints.

## What the player sees (Phases 1, 2, 3a, 3b done)
1. Place the ghost (WorkArea) → the ghost disappears at once and a **0 % site** appears in its place: the bottom 3 % of the building as a foundation, a big "0%" label, health bar, selection ring and the building's thumbnail. It is clickable before the dozer arrives.
2. The dozer drives over and builds → the building rises with progress.
3. Dozer stops / leaves / dies → the site and its % stay, the ghost stays hidden. Any dozer sent to the site (select dozer, click the site) resumes from the same %.
4. Site destroyed while a dozer is on its way → the dozer stops on the spot.
5. 100 % → the template removes the site and spawns the real building in exactly the spot where the risen mesh stands. Seamless since 2026-12-16 (plugin change 6 bridges the gap until the building draws), **provided the work area ghost sits at `(L.y, −L.x, 0)`** (see Pitfalls).
6. Shift-chained placements each get their own 0 % site immediately.
7. AI: a 0 % site nobody ever builds on is removed with its area and refunded by the AI orphan cleanup.
8. Scenery (3a logic + 3b USA art kit): at placement a fence (wood + barbed wire, entrance gap on the +X side) and WW2 ground props (crates, sandbags, steel tubes, planks, bricks, barrels) pop out of the ground (0.6 s). At 5 % a low scaffold (half the building height) and a slim lattice crane (Zero Hour proportions) rise (1.5 s). The crane slews and its trolley runs only while progress increases (stops ~1 s after the dozer stops); the hook hangs on a wire rope and trails the trolley softly, settling within ~3 s. At completion or when the site is killed everything sinks (2 s). It hides with the site in fog of war. One generic scenery fits every building by measuring it; the faction look comes from a kit child (`BP_ConstructionScenery_<Faction>`); which parts appear and how many props comes from the building's own `SceneryLayout`. Every site looks a bit different (pile types, positions, turns, crane on the left or right of the back side), even two of the same building, and the same site looks the same on every machine.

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
- **Dozer arrival:** `GoToBuildStateProcessor` measures the arrival distance from the area's footprint (`ConstructionUnitReachFactor`), so a site standing there before the dozer arrives does not trap it (the HQ site capsule 164.5 sits inside the site obstacle).
- **Control-bar thumbnail:** the selected unit's `UnitIcon`.
- **Upstream update 2026-12-12 (see `upstream-update` §3):**
  - **Helpers join:** a second/third dozer sent to a site that is already being built now joins it (new branch in `AWorkArea::HandleBuildArea` → `AddWorkerToArray`); before, the edge overlap threw helpers out. Active for us (`bConstructionUnitBuildsAlone = false`); with our speed fix (item 5 below) each working helper adds +50 %.
  - **Worker fixes:** a dozer near the site but stuck for 1.5 s counts as arrived; a lost Build signal no longer freezes a worker (SwitchingState watchdog); no shuttling between a finished site and the base (`bFinalBuildingSpawned` counts as built); a dozer goes back to its site after a fight.
  - **Placement:** a player drop is also refused by the new **cliff rule** (`PlayerCliffClearance` 250 on the controller, on by default; needs navmesh 2.5 m past the footprint) and by `AWorkArea::IsPlacementAllowed` (Blueprint hook, default true). The red/green grid needs an upstream material we don't have (no grid, only the offset arrow). If placement near rocks/cliffs/coast is refused without a visible reason, check the cliff rule first.
  - The build-placement camera zoom (`BuildZoomPositionScale` 1.5) is a no-op with our 7500 camera.

## Plugin changes (fork, all marked `// Allies:`)
1. **Footprint fix** (Phase 1, `ConstructionUnit.cpp` `SeedIndicatorFootprint`): reads the building's `BoxCollision` box × its relative scale (Mass uses the scaled extent) → site health bar/ring match the finished building.
2. **Spawn at placement** (Phase 2):
   - `WorkArea.h`: `bSpawnConstructionUnitOnPlacement` (Construction, default **off** = template behaviour), `SpawnConstructionUnit(Builder, Progress)`, `IsUntouchedPlacementSite()`, `bConstructionUnitSpawnedOnPlacement`.
   - `WorkArea.cpp`: `SpawnConstructionUnit` (moved code; builder optional → team from the area, `CastTime` = `BuildTime`).
   - `ExtendedControllerBase.cpp` `DropWorkAreaForUnit`: after placement + payment, server only, not for extension areas or `bConstructionUnitBuildsAlone` → spawn at 0 %. Normal drop passes the dozer as `Worker`; a Shift-chain step passes none (that dozer doesn't build it).
   - `UnitStateProcessor.cpp`: the 5–10 % path calls `SpawnConstructionUnit`; the site Dead handler resets its worker only if `Worker->BuildArea` is still this site's area.
3. **AI cleanup** (`WorkArea.cpp` `TickAiOrphanCheck` + `AbandonIfUnclaimed`): an untouched placement site (`bConstructionUnitSpawnedOnPlacement && !StartedBuilding && CurrentBuildTime == 0`) is no claim; the cleanup destroys that site with the area and refunds if `IsPaid`. Human areas are never touched.
4. **Dozer stops when its site dies** (`GoToBaseStateProcessor.cpp`, no-base branch): `StopMovement` before switching to Idle.
5. **Build speed counts only working dozers** (2026-12-11, `UnitStateProcessor.cpp` `HandleWorkerOrBuildingCastProgress`): each extra dozer adds +50 % (1 → 1×, 2 → 1.5×, 3 → 2×; `MaxWorkerCount` 3). The template counted `Workers.Num()`, but a dozer joins that list **when ordered** (reserve early, `SendWorkerToWorkArea` / `AWorkArea` auto-assign), so a dozer still driving sped the site up. Now only workers with `GetUnitState() == UnitData::Build` count; the reservation and the 3-dozer cap are unchanged.

6. **Hand-off bridge at 100 %** (2026-12-16, `.cpp` only): the template destroys the site (and our `RiseMesh`) in the same frame it spawns the building, but the building only draws a few frames later (Mass init, fog). Upstream bridges that by leaving the work area's mesh up until `FinishedBuilding` is drawn (`AWorkArea::HideWhenFinishedBuildingVisible`, area lives `DestroyAfterBuildDelay` 3 s). With our `bHideMeshOnBuildStart` that mesh was already hidden → the building blinked away for a moment on every building.
   - `WorkArea.cpp` `HideWhenFinishedBuildingVisible`: first, if `bMeshHiddenByBuildStart`, clear it, `Mesh->EmptyOverrideMaterials()` (asset materials, no ghost/MID look) and show the mesh again. The existing code below hides the whole area once the building is drawn. Runs on every machine (area `Tick` while `FinishedBuilding` is set).
   - `UnitStateProcessor.cpp` (finish block, after `FinishedBuilding = NewUnit`): calls it at once, so not even one empty frame on the server.
   - Multiplayer: a client gets `FinishedBuilding` by replication, possibly a little after the site's destruction → a short gap may remain there. Check in the multiplayer test.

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
- **Scenery hookup (3a/3b)** — category "Scenery": variables `Scenery` (object ref to `BP_ConstructionSceneryBase`), `SceneryClass` (class ref, default `BP_ConstructionSceneryBase`; added by the user in the editor 2026-12-09 — MCP can't create class variables), `bSceneryTried`, `bSceneryFogVisible` (default true; set on the child too), `SceneryLayout` (`S_SceneryLayout`, instance editable, 2026-12-11 — see "Per-building scenery layout"). The only edit to the Phase 1 graph is **one call node** `UpdateScenery` after `ApplyConstructionRise` in `UpdateConstructionRise`.
  - `UpdateScenery`: once `bRiseInitialized`, spawn once (`SpawnScenery`), then every tick `Scenery.SetProgress(RiseProgress)`.
  - `SpawnScenery`: skipped on a dedicated server; `SpawnActorFromClass(SceneryClass)` at the site transform → `SetScenery` → `ApplyLayout(SceneryLayout)` → `MeasureAndBuild(WorkArea)` → `StartScenery(RiseProgress)` → `SetSceneryVisible(bSceneryFogVisible)`. `ApplyLayout` must come before `MeasureAndBuild` (that builds the layout).
  - Per building: `BP_Construction_<B>.SceneryClass` = its faction kit (`BP_Construction_USBaseHeadquarters` → `BP_ConstructionScenery_USA_C`). Left at the base class → plain engine shapes. `BP_Construction_<B>.SceneryLayout` = that building's layout.
  - `RemoveScenery`: `SinkAndDestroy`, clear the ref; safe to call twice.
  - `ForwardSceneryFog(bVisible)`: only on change; stores the value for a scenery spawned later.
  - EventGraph (below the BeginPlay chain): `OnFogVisibilityChanged` → `ForwardSceneryFog`; `IsDead` → `RemoveScenery` (sinks at once when killed); `EndPlay` → `RemoveScenery` (completion and any other removal).

### `BP_ConstructionSceneryBase` (`/Game/Bases`) — one generic scenery for every building
- Actor, **not replicated** (each machine spawns its own; visuals only), tick off by default (`bCanEverTick` true, `bStartWithTickEnabled` false), every piece NoCollision / no nav / no decals.
- **Components:** `GroundGroup` (stage A, before 5 %) with ISMs `FencePanels`, `FencePosts`, `Crates`, `Sandbags`, `SteelTubes`, `Planks`, `Bricks`, `Barrels`; `BuildGroup` (stage B, from 5 %) with ISMs `ScaffoldPoles`, `ScaffoldPlanks` and the crane hierarchy `CraneRoot → CraneTower`, `CraneSlew → (CraneArm, CraneCounterweight, CraneCab (−170,0,−130, scale 1.6/1.4/1.9), CraneTrolley → (CraneTrolleyMesh (scale 1/0.9/0.45), CraneCableSim, CraneHook))`. One ISM per piece type = one draw call each. Rise/sink = moving a whole group's Z (underground parts are hidden by the terrain).
- **Look = faction kit (3b):** the base components hold engine basic shapes (100 cm, so ISM scale = size/100) with **no material overrides**; `ApplyKit` (first call of `BuildLayoutFromSize`) swaps in the faction meshes from the "Kit" variables (`Kit<Piece>Mesh` ×16, `KitCableMaterial`) and clears the overrides so each mesh's own MIs show. Kit meshes are normalised to a 100 cm box, so no layout math changed. Making a kit → `scenery-kit` skill. (3a's placeholder MIs were deleted 2026-12-09.)
- **`CraneCableSim`** (CableComponent, relative (0,0,−22) under the trolley, `CableWidth 3`, `NumSides 4`, NoCollision): `BuildCrane` sets `CableLength` = `CraneCableLength` and `TileMaterial` = length × 0.01 (rope texture every 100 cm). **The cable is not free physics any more:** `AttachHookCable` (end of `BuildCrane`) sets at runtime `bAttachEnd true`, `EndLocation 0` and `SetAttachEndToComponent(CraneHook, "Cable")`, so the cable is a straight line trolley → hook eye. Template values (`bAttachEnd`, `NumSegments 4`, gravity 3, iterations 8, substep 0.01) are only fallbacks — faction children keep their own copy of inherited component settings, so anything that must hold for every kit is set in the graph.
- **Hook motion:** `UpdateHook(DeltaSeconds)` (Event Tick, after `UpdateAnimation`, skipped when `IsActorBeingDestroyed`) → `UpdateHookSway`: target = trolley world location − (0,0, `CraneCableLength` + 22 × `CraneScale`); `HookWorldLocation` = `VInterpTo(HookWorldLocation, target, dt, HookFollowSpeed)`, horizontal offset clamped to `HookMaxSwing`, Z always = target; `SetWorldLocation(CraneHook)`. Keeps tick on for `CableSettleTime` = 3 s after the crane stops so the hook settles under the trolley. `AttachHookCable` seeds `HookWorldLocation` with the hook's start position.
- **Settings (category "Scenery", instance editable) — current defaults (base and USA child):** `FenceMargin 220`, `FencePanelLength 160`, `FenceHeight 140`, `FenceGapPanels 2`, `ScaffoldModule 200`, `ScaffoldOffset 50`, `ScaffoldHeightFactor 0.5` (scaffold top = `BuildHeight × factor`), `CraneHeightFactor 0.85`, `CraneMinHeight 0`, `CraneScale 0.7` (uniform scale of `CraneRoot` = thinner tower/arm/cab; `BuildCrane` divides heights and the arm length by it so world sizes stay right; the arm length was kept on purpose), `StageBThreshold 0.05`, `GroundRiseDuration 0.6`, `StageBRiseDuration 1.5`, `SinkDuration 2.0`, `CraneAnimHold 1.0`, `CraneSlewSwing 25`, `HookFollowSpeed 4` (higher = hook tighter under the trolley), `HookMaxSwing 20` cm; layout switches (2026-12-11, normally overwritten by the site's `ApplyLayout`): `bShowFence/Props/Scaffold/Crane`, `bUseCrates/Sandbags/SteelTubes/Planks/Bricks/Barrels` (all true), `PropAmount 1`, `Variation 1`, `CraneSide 0`, `SeedOffset 0`; state (SceneryState): `VarietySeed`, `CraneSideSign`; preview: `bPreviewInEditor`, `PreviewFootHalf (388.35, 367.22, 0)`, `PreviewHeight 772.5` (= HQ). Trolley X in `UpdateAnimation` never goes below 120 (clears the tower).
- **API the site calls (the whole contract):** `ApplyLayout(Layout)`, `MeasureAndBuild(WorkArea)`, `StartScenery(StartProgress)`, `SetProgress(NewProgress 0–1)`, `SetSceneryVisible(bVisible)`, `SinkAndDestroy()`.
- **Layout functions:** `MeasureAndBuild` (WorkArea placeholder mesh local bounds × world scale → actor at the mesh location/rotation) → `BuildLayoutFromSize(Center, Half, Height)` → `InitVariety`, `ApplyKit`, set sizes, `ClearLayout`, `BuildEnabledParts` (each only if its `bShow…` is on: `BuildFence` (`BuildFenceSide` ×4, gap on +X), `BuildProps` (8 spots → `PlaceSpot`, the crane corner free), `BuildScaffold` → `BuildScaffoldPoles` + `BuildScaffoldPlanks` (planks on the ±X sides are yawed 90°)), `BuildCrane` (at (−X, +Y × `CraneSideSign`), arm aimed at the centre; stores `CraneHeight`, `CraneArmLength` (crane space), `CraneCableLength` (world), `CraneBaseYaw`; ends with `AttachHookCable`), `HideDisabledParts`. Helpers `AddPiece`, `AddClusterPiece`, `AddPropCluster` (type 0–5), `ApplyKitPiece`, `ApplyKitCable`, `VarietyRandom`, `PickPropType`, `IsPropTypeAllowed`.
- **Animation functions:** `StartScenery`, `SetProgress`, `ApplyVisibility` (build group visible only if fog-visible AND stage B), `SetSceneryVisible`, `SinkAndDestroy`, `UpdateAnimation` (from Event Tick; a dispatcher since 2026-12-09: not ready → tick off; sinking → `UpdateSink`; else `UpdateRise` → `UpdateCraneMotion` → `StopTickWhenIdle`), `UpdateHook`, `UpdateHookSway`.
- **Construction script:** `ApplyKit` first (so the Blueprint editor and placed instances show the faction Kit meshes, not engine shapes), then the `bPreviewInEditor` layout preview.
- **EventGraph:** `EventTick → UpdateAnimation → Branch(IsActorBeingDestroyed) → else: UpdateHook`. The branch matters: `UpdateAnimation` destroys the actor when the sink ends, and touching its components afterwards logged "pending kill" Blueprint runtime errors after PIE.
- **Faction children** (`BP_ConstructionScenery_<Faction>`, e.g. `/Game/Factions/USA/ConstructionScenery/BP_ConstructionScenery_USA`): only the Kit variables are set; EventTick / construction script just call the parent.
- **Editor preview:** tick `bPreviewInEditor` on a placed instance → the construction script builds the layout from the preview size. For checks place a `TMP_` instance, capture, delete it, don't save the level.
- Every graph has a 2–3 line comment (made with `CommentTools`, see `allies-unreal`).

### Per-building scenery layout: `S_SceneryLayout` (done 2026-12-11, "Option B")
**Idea:** the site decides *what* its scenery shows, the faction kit decides *how it looks*. No scenery child per building. `SceneryClass` = faction kit only; `SceneryLayout` = this building's choices.
- **Struct** `/Game/Structures/S_SceneryLayout` (made by the user by hand; MCP can't create or edit struct members, see `allies-unreal`). 21 members:
  - Parts on/off: `bFence`, `bProps`, `bScaffold`, `bCrane`.
  - Allowed pile types: `bCrates`, `bSandbags`, `bSteelTubes`, `bPlanks`, `bBricks`, `bBarrels`.
  - Sizes: `FenceMargin`, `FenceHeight`, `FenceGapPanels` (int), `ScaffoldOffset`, `ScaffoldHeightFactor`, `CraneHeightFactor`, `CraneScale`.
  - Variety: `PropAmount` (0–1, share of the 8 spots used), `Variation` (0 = the old neat layout, 1 = full shifts/turns), `CraneSide` (int: 0 random, 1 = +Y, 2 = −Y), `SeedOffset` (int: change it to reroll a building's look).
  - Member pin names are GUID-mangled (`bFence_5_E15B…`); the struct's own defaults are empty (all false/0).
- **Site side:** `BP_ConstructionUnitBase.SceneryLayout` (category Scenery, instance editable). Defaults set on the base CDO **and** on `BP_Construction_USBaseHeadquarters` = today's look: all true, `FenceMargin 220`, `FenceHeight 140`, `FenceGapPanels 2`, `PropAmount 1`, `ScaffoldOffset 50`, `ScaffoldHeightFactor 0.5`, `CraneHeightFactor 0.85`, `CraneScale 0.7`, `Variation 1`, `CraneSide 0`, `SeedOffset 0`.
- **Scenery side** (`BP_ConstructionSceneryBase`):
  - `ApplyLayout(Layout)`: one Break node + 21 setters into the scenery's own variables (`bShow…`, `bUse…`, sizes, variety). Called by `SpawnScenery` before `MeasureAndBuild`.
  - `InitVariety` (first in `BuildLayoutFromSize`): `VarietySeed = Round(X/10) + Round(Y/10)×7919 + SeedOffset×104729` from the actor location (set by `MeasureAndBuild` just before); `CraneSideSign` = −1 for `CraneSide` 2, +1 for 1, random (Key 1) for 0.
  - `VarietyRandom(Key)` → 0–1 = `RandomFloatFromStream(MakeRandomStream(VarietySeed + Key×7919))`. **Stateless on purpose** (no stored RandomStream: a struct passed by copy in Blueprint can silently repeat or drift). Same site position → same look on every client, no replication. Keys: 1 crane side, 100+i spot used, 200+i shift along, 300+i shift across, 400+i turn, 500+i pile type.
  - `BuildEnabledParts`: fence / props / scaffold each only if its `bShow…` is on (`ClearLayout` already emptied them).
  - `BuildCrane` always runs; `HideDisabledParts` then `SetHiddenInGame(CraneRoot, not bShowCrane, propagate)`. So the animation/hook code needs no checks. Hidden-in-game is separate from the fog's `SetVisibility`, so `ApplyVisibility` doesn't bring it back. In the editor viewport a hidden crane still shows (only PIE/game hides it).
  - `BuildProps`: the same 8 spots, Y offsets × `CraneSideSign` (mirrored together with the crane, so the crane corner stays free) → `PlaceSpot(Index, Anchor, Yaw)`: used if `VarietyRandom < PropAmount` and a type is allowed; shift up to 60 cm along the fence and 15 cm across it (more across would push long plank/tube piles into the building or the fence), turn ±25°, all × `Variation`; then `AddPropCluster`.
  - `PickPropType(Index)`: random start type, first allowed one after it (wraps 0–5); −1 if all are off → spot empty. `IsPropTypeAllowed(Type)` reads the `bUse…` switch.
- **Multiplayer:** nothing replicated; every machine computes the same seed from the same site position.

### `WBP_ConstructionProgress` (`/Game/UI`)
One TextBlock `PercentText` (variable): Roboto Bold 28, outline 2 black, shadow (2,2) 60 %, centred.

### Work areas
`BP_WorkAreaBase` and every `BP_WorkArea_<B>`: `bHideMeshOnBuildStart = true`, `bSpawnConstructionUnitOnPlacement = true`.

## Recipe: add a construction site to a new building
Prerequisites: the building Blueprint `BP_<B>`, its work area `BP_WorkArea_<B>` with a **merged placeholder mesh** `SM_<B>_Placeholder` positioned so it matches the spawned building (see the building pipeline doc), and `GA_Build_<B>`.
**Naming (since 2026-12-11):** the merged mesh is `SM_<B>_Placeholder` in the building's `Meshes/` folder, never `_Ghost` and no `Ghost/` subfolder. It is the placement ghost, the rising site mesh and the scenery's size reference all at once (e.g. `SM_USBaseHeadquarters_Placeholder`). "Ghost" still names the placement preview itself.
1. **Create the child** `BP_Construction_<B>` in `/Game/Factions/<F>/Buildings/<B>/`, parent `BP_ConstructionUnitBase` (`BlueprintTools.create` with `asset_type` = the parent class).
2. **Set on the child CDO** (parent CDO edits do NOT reach existing children — always set/verify on the child):
   - `MinConstructionScale 1`, `MaxConstructionScale 1`, `RiseFoundationFraction 0.03` (verify the other base defaults were inherited).
   - `CollisionCylinder`: **`CapsuleHalfHeight` first, then `CapsuleRadius`** (radius is clamped to the half height), both = the building's capsule.
   - `Healthbar` / `Timer` relative locations = the building's.
   - `UnitIcon` = the building's thumbnail (`<B>_Thumbnail`).
   - `bUseSkeletalMovement false` and `ISMComponent` cube 0.01 if they didn't inherit.
   - Leave `RiseMesh` empty — the WorkArea placeholder mesh is picked up at runtime.
   - `bSceneryFogVisible true`, `bSceneryTried false` (scenery variables, verify they inherited).
   - **`SceneryClass` = the faction kit** (`BP_ConstructionScenery_<Faction>_C`; if the faction has no kit yet, make one with the `scenery-kit` skill or leave the base class = engine shapes). Nothing else: the child inherits `UpdateScenery` & co., and the scenery measures the building's placeholder mesh by itself.
   - **`SceneryLayout`** = this building's look (see the recipe below). Verify it isn't all false/0 (a fresh struct variable is), or the site shows no scenery.
3. **Point both at the child:** `GA_Build_<B>.ConstructionUnitClass` and `BP_WorkArea_<B>.ConstructionUnitClass`.
4. **Work area child:** `bHideMeshOnBuildStart = true` and `bSpawnConstructionUnitOnPlacement = true` on `BP_WorkArea_<B>` (set on the child even though the base has them). Also `ConstructionUnitReachFactor = 0.5`, so the dozer works close to the site (template default 0; the user's choice for the Base Headquarters, 2026-12-11). Read `Mesh.BodyInstance.objectType` back: it must be `ECC_WorldDynamic` (a new child came out WorldStatic on 2026-12-19; fix per building doc §6.7 step 4).
5. **Scenery preview (optional, before PIE):** place a `TMP_` `BP_ConstructionScenery_<Faction>` (no Outliner folder — folders are written to disk at once), set `PreviewFootHalf` = half the placeholder mesh's bounds × scale (X/Y, Z 0) and `PreviewHeight` = its height, tick `bPreviewInEditor`, capture, delete the actor, don't save the level. Check that the fence clears the building and the crane corner (−X,+Y) has room.
6. Compile all with `warnings_as_errors`, save exactly these assets, then the user tests in PIE: 0 % site with foundation at placement, ghost gone, site clickable with health bar + thumbnail before the dozer arrives, rises with %, survives a stopped/killed dozer, another dozer resumes, dozer stops if the site is killed on its way, clean swap at 100 %; scenery: fence + props at placement, scaffold + crane at 5 %, crane moves only while building, everything sinks at completion and when the site is killed, hidden in fog.
7. If the building's `BoxCollision` box is scaled, the footprint fix already sizes the bar; if the bar still differs, compare the live building's `Box` (scale!) in PIE.

## Recipe: give a building its own scenery layout
No scenery child per building: everything is in `BP_Construction_<B>` → Class Defaults → Scenery → `SceneryLayout`. Start from the Base Headquarters values (all on, sizes above) and change only what the building needs:
| Building type | Suggested layout |
|---|---|
| Big base building (Base Headquarters, Armor Factory, Barracks, Tactical Warfare Center, War Operations Center) | everything on, `PropAmount 1` |
| Shoreline building (US Naval Shipyard; not tried yet) | no props or fence on the water side; the crane on the land side (`CraneSide`). The fence/props code doesn't know where the water is yet, so this probably needs a new layout member: plan it when the shipyard goes through the pipeline |
| Medium (US Power Plant, done 2026-12-19) | the user wanted it rich: everything on, all 6 pile types, `PropAmount 1`, `CraneHeightFactor 1.15` (crane "a bit higher than the building": arm 6.48 m over a 5.64 m roof), other sizes as the HQ |
| Small / military (bunker, pillbox, gun pit; US Infantry Bunker, M1 Anti-Tank, M45 Maxson) | `bCrane` off, `bScaffold` off, `PropAmount 0.4`, only `bSandbags` + `bPlanks` |
| Supply / depot | `bCrates` + `bBarrels` + `bPlanks`, `PropAmount 0.8` |
| Long or low building | `ScaffoldHeightFactor` lower, `CraneHeightFactor` up if the crane looks short |
- **Crane height** (from `BuildCrane`): the slew/arm sits at `max(CraneMinHeight, BuildHeight × CraneHeightFactor)` world cm above the ground (`BuildHeight` = placeholder mesh height); the hook hangs 45 % of that below the arm. So factor < 1 = arm below the roof line (HQ/SD 0.85, the crane stands beside the building), 1.1–1.2 = arm just above the roof. Read the result as `CraneHeight` on a preview instance.
- `CraneSide 1/2` forces the crane to the +Y / −Y back corner (e.g. if a building has a tall part on one side); 0 = random per site.
- `Variation 0` = the original neat layout; `SeedOffset` rerolls the look without changing anything else.
- The fence gate always stays on +X (the building's front by convention); the crane always stands on the −X (back) side.
- Test: PIE, place two of the building side by side (they must differ) and check the gate, crane corner and props don't touch the building.

**Scenery for an unusual building** (very tall, very long, odd crane corner): use its `SceneryLayout` first. Only if a building needs settings that aren't in the struct (e.g. `ScaffoldModule`, hook speed), add the member to `S_SceneryLayout` (by hand in the editor) and one setter to `ApplyLayout` — not a scenery child.

## Pitfalls (each one cost a test round)
- **Flicker or jump at 100 % — tell them apart with `slomo 0.1`** (user types it in the PIE console at ~90 %; MCP has no console tool):
  - building **disappears** for a moment, then pops back → hand-off gap (plugin change 6; if it returns after an upstream update, check that block survived).
  - building **jumps** sideways → the work area ghost doesn't match the body: `BP_WorkArea_<B>.Mesh` must be `(L.y, −L.x, 0)`, `L` = `BP_<B>` body ISM location (building doc §6.7 step 4). Goes stale whenever the body ISM is moved; the risen site, scenery and ghost follow the ghost mesh, the finished building follows the body. SD 2026-12-16: 1.25 m off.
- Site class set only on the WorkArea → the ability's class wins.
- No `SetupMassOnBuilding` → site invisible, no health bar.
- `RiseMesh` given a mesh before `AlignConstructionToArea` (calling the update in BeginPlay, or a mesh on the component default) → the template centres on the **placeholder mesh's** visual centre → site actor ~1.4 m off toward the back → HUD health bar "behind the building". Keep `RiseMesh` empty until the first timer tick.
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
- **Anything after `DestroyActor` in the same tick** (the sink end in `UpdateAnimation`) hits "pending kill" components → guard with `IsActorBeingDestroyed` (EventGraph branch before `UpdateHook`).
- **CableComponent as free physics swings wildly** (verlet, no damping; heavier gravity / more iterations only change the rhythm) and the hook doesn't follow it. Keep the cable tied to the hook and move the hook with the damped follow (`UpdateHookSway`).
- **Settings the base sets on a component template don't reach faction children** (they keep their own copy of inherited component settings) — the reason the first cable fixes "did nothing" in PIE. Set such things at runtime in the graph or as variables.
- **Variable defaults changed on the base CDO after a child exists** must be set on every child CDO too (`CraneScale`, `HookFollowSpeed`, … were set on base and USA).
- **A new struct variable starts all false/0** (the user struct has no defaults set): `SceneryLayout` left like that = no fence, props, scaffold or crane and zero sizes. Set every member on the base CDO and on each child CDO (`ObjectTools.set_properties`, see `allies-unreal`).
- **Settings that come from `SceneryLayout` are overwritten at spawn**: changing `FenceMargin`, `CraneScale`, … on the scenery kit's class defaults no longer changes a site; change the site's `SceneryLayout`. The kit's own values only matter for the editor preview.
- **Props and crane must mirror together:** `BuildProps` and `BuildCrane` both use `CraneSideSign`; changing one without the other puts piles in the crane's corner.
- **Crane proportions:** shrink the crane with `CraneScale` (uniform on `CraneRoot`) and divide lengths by it, instead of scaling single parts — the tower/arm/cab/trolley stay in proportion and the arm reach stays the same. The cab sits behind the tower (−170, 0, −130) so it doesn't cut through the top scaffold planks.

## Known open points
- After a site dies, the dozer's `BuildArea` can still point at the destroyed area (seen in PIE 2026-12-08); harmless (all checks use `IsValid`), not fixed.
- A dozer with a resource base would drive home instead of stopping when its site dies (matters once trucks harvest supplies); an opt-in "always stop" switch was proposed.

## Roadmap
- **Phase 3a (done 2026-12-08):** generic scenery logic, see above.
- **Phase 3b (done 2026-12-09):** USA art kit (16 low-poly pieces, atlas + Common textures, tiling/masked/cable masters), faction-kit architecture (`ApplyKit`, `SceneryClass`), Zero Hour proportions (`ScaffoldHeightFactor`, `CraneScale`, `CraneHeightFactor`), cab, physics cable tied to the hook with a damped hook follow, PIE-stop error fix, cleanup (placeholders and `/Game/Bases/ConstructionScenery` deleted). Kits for other factions: `scenery-kit` skill.
- **Phase 3c:** tune the Base Headquarters's look (settings only) — largely covered by the 3b proportion work; only if the user asks.
- **Refactor (done 2026-12-09, after the 3b push):** `UpdateAnimation` (was 129 nodes) split into `UpdateSink` / `UpdateRise` / `UpdateCraneMotion` / `StopTickWhenIdle`, `BuildScaffold` (was 115 nodes) into `BuildScaffoldPoles` / `BuildScaffoldPlanks`; formulas copied 1:1. `ApplyKit` added to the construction script.
- **Per-building layout + variety (done 2026-12-11, "Option B"):** `S_SceneryLayout` on each site, `ApplyLayout`, stateless seeded variety, on/off switches, `BuildProps` via `PlaceSpot`, crane side. Tested by the user in PIE (two Base Headquarters differ, bunker-like test).
- **Phase 4:** roll out to Barracks, Supply Depot, Armor Factory with the recipe above (each needs its building + work area first). Sites and scenery come with the recipe. Done so far: Supply Depot (2026-12-15), US Power Plant (2026-12-19, crane factor 1.15).
  - Power Plant note: the scenery preview (recipe step 5) set the layout values directly on the `TMP_` scenery instance (`CraneHeightFactor`, `PropAmount`, `bShow…`, `bUse…`, `PreviewFootHalf`, `PreviewHeight`, `bPreviewInEditor`), then two `set_actor_transform` calls (nudge Z and back) re-ran the construction script. Captures next to a `TMP_` building showed the crane height before PIE.
- Later: multiplayer test (clients: site at placement, rise, %, ghost hiding, scenery on every client and per-player fog), polish.
