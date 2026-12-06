---
name: construction-site
description: Zero Hour-style construction sites in Allies — the building rises out of the ground with a 0–100% label while a dozer builds it. How the template's AConstructionUnit/WorkArea flow works, how our BP_ConstructionUnitBase drives the rise, the per-building recipe for adding a site to any new building, and every pitfall found while building Phase 1. Use when adding a construction site to a building, debugging an invisible/misplaced site, a ghost that reappears, a wrong health bar or thumbnail on a site, or planning Phase 2 (site at placement) / Phase 3 (scenery).
---

# Construction sites (building rises with %)

Built 2026-12-06 for the US Command Center (Phase 1). Read this whole skill before touching sites; most of it is about template behavior that is invisible from the Blueprints.

## What the player sees (Phase 1, done)
1. Place the ghost (WorkArea); it waits until the dozer arrives.
2. Dozer starts building → the ghost hides (`bHideMeshOnBuildStart`).
3. At **5–10 % progress** the template spawns the construction site → the building appears sunk into the ground with a big "NN%" label in the middle, and rises with progress. Health bar, selection ring and control-bar thumbnail behave like the finished building.
4. Dozer stops / leaves / dies → the ghost stays hidden, the site and its % stay.
5. 100 % → the template removes the site and spawns the real building in exactly the spot where the risen mesh stands (near-seamless swap).

Known gaps: the site can't be clicked before the dozer arrives, and between arrival and 5 % there is no site (both fixed by Phase 2).

## How the template flow works (verified in source)
- **Who decides the site class:** `AWorkArea::ConstructionUnitClass`, BUT the build ability's own `ConstructionUnitClass` **overrides it** when the work area is spawned (`WorkingUnitBase.cpp` ~625: `CurrentDraggedWorkArea->ConstructionUnitClass = ConstructionUnitClass` if set). Set it on **both** `GA_Build_<B>` and `BP_WorkArea_<B>`, or the ability's value wins silently.
- **Spawn:** `UUnitStateProcessor::HandleWorkerOrBuildingCastProgress` spawns the site once, at 5–10 % progress (`SpawnActorDeferred`, before `FinishSpawning`): copies the building's `DefaultAttributeEffect`, `SeedIndicatorFootprint` (HUD footprint from the building's tagged `BoxCollision` box), `ApplyBuildingFootprintScale`, then a **fit scale** to the WorkArea mesh bounds (`×2 × ScaleConstructionUnit`, then `ClampConstructionScale`), then `FinishSpawning`, then `AConstructionUnit::AlignConstructionToArea` (centres the site's **visible mesh bounds** on the WorkArea pivot and rests their bottom on the ground).
- **Blueprint components don't exist yet during the fit** (SCS runs in `FinishSpawning`), so the fit only sees native components and produces arbitrary scales (up to ~8×). We pin the scale with `MinConstructionScale = MaxConstructionScale = 1`.
- **Progress:** the WorkArea's `CurrentBuildTime / BuildTime`, both replicated; `CurrentBuildTime` is written by the working dozer each tick. The site's health is ramped to the progress fraction by the template.
- **Visibility:** sites are spawned invisible (`SetCharacterVisibility(false)`) and only become visible through Mass. **A site that never calls `SetupMassOnBuilding` in its BeginPlay stays invisible forever** (this was the original "empty site" bug). `AConstructionUnit::SetCharacterVisibility` also toggles the WorkArea mesh's `bHiddenInGame`.
- **Ghost hiding:** `AWorkArea::bHideMeshOnBuildStart` hides the ghost via `SetVisibility` when `StartedBuilding` turns true; the template calls `SetStartedBuilding(false)` whenever the worker stops (new order, leaves, dies) and that **shows the ghost again**. Our site re-hides it every timer tick (`HideWorkAreaGhost`).
- **Ticking is off:** `AConstructionUnit` sets `PrimaryActorTick.bCanEverTick = false` in C++ → drive Blueprint logic with a looping timer, not Event Tick.
- **Template animations:** non-drone sites get `MulticastStartRotateVisual` / `MulticastStartOscillateVisual` / pulsate at spawn; we zero them (`DefaultRotateDegreesPerSecond 0`, `DefaultOscOffsetA/B 0`, `bPulsateScaleDuringBuild false`).
- **HUD health bar:** drawn by the HUD (`AHUDBase`, `bEnableHealthBars`), not by the `Healthbar` widget component. Position = site actor location + `ConstructionHealthBarSettings.HeightOffset`; width ∝ footprint radius (`IndicatorFootprintBoxExtent` / `IndicatorFootprintCapsuleRadius`). Settings live on `/Game/Framework/BP_RTSHudDrawer` (Construction and Building settings are currently identical).
- **Control-bar thumbnail:** the selected unit's `UnitIcon`.

## Our implementation
### `BP_ConstructionUnitBase` (`/Game/Bases`) — shared by every building
- **Class defaults:** `bUseSkeletalMovement = false` (ISM mode, like buildings and the template's `BP_ConstructionUnit`), `ConstructionScaleMultiplier 0.5`, `MinConstructionScale 1`, `MaxConstructionScale 1`, `ScaleZ false`, `DefaultRotateDegreesPerSecond 0`, `DefaultOscOffsetA/B (0,0,0)`, `bPulsateScaleDuringBuild false`.
- **`ISMComponent`:** `/Engine/BasicShapes/Cube` at scale 0.01, no shadow — an invisible placeholder; Mass in ISM mode expects a mesh there (the template uses a 3 mm box).
- **Components:** `RiseMesh` (StaticMeshComponent, no collision, no nav, no decals, **no mesh on purpose**) and `ProgressWidget` (WidgetComponent, Screen space, `WBP_ConstructionProgress`, draw at desired size, pivot 0.5/0.5).
- **Variables:** `bRiseInitialized`, `RiseTargetTransform`, `RiseHeight`, `RiseProgress`.
- **EventGraph `BeginPlay`:** `SetupMassOnBuilding(MassActorBindingComponent)` → `RiseMesh.SetHiddenInGame(true)` → `SetTimerByFunctionName("UpdateConstructionRise", 0.033, looping)`. **No immediate first update** — see pitfalls.
- **Functions:**
  - `UpdateConstructionRise`: `HideWorkAreaGhost` → if not initialized `InitConstructionRise` → if initialized `ReadRiseProgress` + `ApplyConstructionRise`.
  - `HideWorkAreaGhost`: WorkArea valid and its `Mesh` visible → `Mesh.SetVisibility(false)`.
  - `EnsureRiseMesh`: if `RiseMesh` has no mesh, use the WorkArea mesh's static mesh (the asset's own materials, not the runtime ghost MIs).
  - `InitConstructionRise` (waits until `WorkArea` is valid — on clients it replicates later): `EnsureRiseMesh`, `RiseTargetTransform = WorkArea.Mesh` world transform (exactly where the building will stand), `RiseHeight = (LocalBounds.Max.Z − Min.Z) × target scale Z`, unhide `RiseMesh`.
  - `ReadRiseProgress`: `RiseProgress = max(RiseProgress, clamp(CurrentBuildTime / max(BuildTime, 0.001)))` — never goes back, keeps the last value when the WorkArea is gone.
  - `ApplyConstructionRise`: `RiseMesh` world transform = target with Z − `RiseHeight × (1 − progress)`; `ProgressWidget` at target + half height; text = `round(progress×100) + "%"`.
- Runs on every machine (timer + replicated WorkArea/progress), so it works in multiplayer without RPCs.

### `WBP_ConstructionProgress` (`/Game/Bases`)
One TextBlock `PercentText` (variable): Roboto Bold 28, outline 2 black, shadow (2,2) 60 %, centred.

### Plugin fix (fork commit "Size construction-site footprint from the scaled BoxCollision box")
`AConstructionUnit::SeedIndicatorFootprint` read the building's `BoxCollision` box unscaled while the Mass binding uses the scaled extent → site health bar/selection ring were ~6.5× too small for the Command Center (box 32 cm × scale 6.57/5.23). Now multiplied by the template box's relative scale (`// Allies:` comment).

## Recipe: add a construction site to a new building
Prerequisites: the building Blueprint `BP_<B>`, its work area `BP_WorkArea_<B>` with a **merged ghost mesh** `SM_<B>_Ghost` positioned so the ghost matches the spawned building (same as the Command Center, see the building pipeline doc), and `GA_Build_<B>`.
1. **Create the child** `BP_Construction_<B>` in `/Game/Factions/<F>/Buildings/<B>/`, parent `BP_ConstructionUnitBase` (`BlueprintTools.create` with `asset_type` = the parent class works).
2. **Set on the child CDO** (parent CDO edits do NOT reach existing children — always set/verify on the child):
   - `MinConstructionScale 1`, `MaxConstructionScale 1` (verify the other base defaults above were inherited).
   - `CollisionCylinder`: **`CapsuleHalfHeight` first, then `CapsuleRadius`** (radius is clamped to the half height), both = the building's capsule.
   - `Healthbar` / `Timer` relative locations = the building's.
   - `UnitIcon` = the building's thumbnail (`<B>_Thumbnail`).
   - `bUseSkeletalMovement false` and `ISMComponent` cube 0.01 if they didn't inherit.
   - Leave `RiseMesh` empty — the WorkArea ghost mesh is picked up at runtime.
3. **Point both at the child:** `GA_Build_<B>.ConstructionUnitClass` and `BP_WorkArea_<B>.ConstructionUnitClass`.
4. **Work area:** `bHideMeshOnBuildStart = true` on `BP_WorkArea_<B>` (the base already has it, but set it on the child too).
5. Compile all with `warnings_as_errors`, save exactly these assets, then the user tests in PIE: site appears at ~5 %, rises, %, health bar size and position match the finished building, thumbnail on select, ghost stays hidden when the dozer stops, clean swap at 100 %.
6. If the building's `BoxCollision` box is scaled, the plugin fix above already sizes the bar; if the bar still differs, compare the live building's `Box` (scale!) in PIE.

## Pitfalls (each one cost a test round)
- Site class set only on the WorkArea → the ability's class wins.
- No `SetupMassOnBuilding` → site invisible, no health bar.
- `RiseMesh` given a mesh before `AlignConstructionToArea` (e.g. calling the update in BeginPlay, or a mesh set on the component default) → the template centres on the **ghost mesh's** visual centre (not the building pivot) and rests it at ground → site actor ~1.4 m off toward the back at ground level → HUD health bar "behind the building". Keep `RiseMesh` empty until the first timer tick; then the site lands on the pivot at ground + capsule half height, like the building.
- Ghost reappears when the dozer stops → needs `HideWorkAreaGhost` every tick, not only `bHideMeshOnBuildStart`.
- Fit scale ~8× without the Min/Max clamp → oversized capsule/health bar.
- Capsule radius set before half height → silently clamped (read back 88 instead of 164.5).

## Roadmap
- **Phase 2 (C++, plugin fork):** spawn the site at placement at 0 % (ghost gone immediately, site clickable before the dozer arrives), progress only while a dozer works, an unfinished site survives the dozer's death and can be resumed by another dozer. Touches the template's abandoned-area cleanup timers, the worker hand-over on arrival and selection. Plan it as its own roadmap and wait for the user's OK.
- **Phase 3 (scenery):** scaffolding, crane, fence, planks. The template destroys the site the moment the building completes, so scenery must be a **separate actor** spawned by the site that rises at start and sinks on its own when the site disappears; per-building layout in `BP_Construction_<B>`.
- Open question: whether all buildings should share one generic site Blueprint (possible thanks to the WorkArea-mesh fallback) — the per-building child is still needed for capsule, health bar height and thumbnail.
