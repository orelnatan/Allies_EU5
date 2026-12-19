---
name: rts-template
description: Map of the RTSUnitTemplate plugin (MassAI + GAS + multiplayer) and how the Allies project builds on it — which C++ class, project base Blueprint, wiki section and source file belong to each system (units, buildings, WorkArea/construction, abilities, workers/resources, camera, HUD, fog of war, Mass states, save, teams). Use whenever a task touches template behavior or a project Blueprint derived from it.
---

# RTSUnitTemplate in the Allies project

- Plugin: `Plugins/RTSRPGUn5ea1cf63ca70V9/` (v6.7.6, module `RTSUnitTemplate`, Runtime). C++ headers in `Source/RTSUnitTemplate/Public/<Area>/`, implementations in `Private/<Area>/`.
- Blueprint-first: C++ classes are parents and the project subclasses them in Blueprint. **Change behavior in Blueprint first. Use C++ only when Blueprint can't do it** (then use the `plugin-cpp` skill).
- **Before building a feature, check the `upstream-update` skill §3**: the template keeps gaining features (turrets in one mesh, flamethrower, placement grid, death VFX, select-army key, player colours, …).
- Plugin `Content/` (assets) is the Fab copy from 2026-09-29 and is not in git; features added later that need upstream assets run without them.
- **Wiki (official docs, offline copy):** `Plugins/RTSRPGUn5ea1cf63ca70V9/Source/Wiki/` (downloaded 2026-12-16, doc version 6.8.19, 43 pages, ~420 KB). Never read it whole and not at session start; use it on demand for every template system, feature or "how do I…":
  - `01_Overview.md` (dependencies, what's inside), `02_QuickStart.md` (12 practical steps: first unit, spawning, GAS, buildings/workers/resources, fog/minimap, multiplayer, troubleshooting: **start here for a new system**), `03_Guide.md` (install, settings, example blueprints, animations, "New in 6.8" list), `04_Reference_Index.md` (every class → chapter).
  - `Reference/NN_<chapter>.md`: C++ Reference, one file per chapter. Each class is a `## AClassName` heading.
  - **How to search:** Grep the folder for the class/property (`## AWorkArea`, `bResistPush`, `Formation`) with `output_mode: files_with_matches`, then Read only that file (they are 1–22 KB). The source `.h` is often more precise than the wiki.
  - **Refresh** when Silvan updates the wiki: see `Wiki/README.md` (curl every page under `/RTSUnitTemplate` + `/rts-unit-template`, keep `<div class="prose">`, convert to Markdown with `beautifulsoup4` + `markdownify` via `uv run`), then diff in the plugin repo and log the news in `upstream-update` §3.
- **The wiki lags behind the code.** As of 2026-12-16 it lists the 6.8 systems only briefly (`03_Guide.md` "New in 6.8") and has nothing on turrets in one mesh, flamethrower, placement hook/grid, death VFX, `bResistPush` or Select Army; checked again 2026-12-17 (still 6.8.19): nothing on unit weight, line of sight (one line only), death blast or air/ground attack modes either. For those, use the `upstream-update` skill §3 and the source headers.

## Project base classes (`/Game/Bases`, `/Game/Framework`)
| Project Blueprint | C++ parent | Role |
|---|---|---|
| `BP_BuildingBase` | `ABuildingBase` | all buildings (`BP_USBaseHeadquarters`, …) |
| `BP_WorkAreaBase` | `AWorkArea` | build site / ghost placed by the dozer (`BP_WorkArea_<Building>`) |
| `BP_BuildBuildingBase` | `UGameplayAbilityBase` | build ability: checks cost, spawns a draggable WorkArea (`GA_Build_<Building>` reparented to it) |
| `BP_ConstructionUnitBase` | `AConstructionUnit` | construction site that rises with build progress + % label (`BP_Construction_<Building>` children); see the `construction-site` skill |
| `BP_VehicleUnitBase`, `BP_InfantryUnitBase`, `BP_AirUnitBase`, `BP_NavalUnitBase`, `BP_DeployableUnitBase` | `AUnitBase` (verify per class) | unit families |
| `BP_ProjectileBase` | `AProjectile` | projectiles |
| `BP_RTSGameMode`, `BP_RTSGameState`, `BP_RTSPlayerController`, `BP_RTSCameraPawn`, `BP_RTSHudDrawer`, `BP_RTSFowActor`, `BP_RTSMinimapActor`, `BP_RTSPlayerStart` | template GameMode/State/Controller/Camera/HUD/FogActor/MinimapActor/PlayerStart | framework |

Per building (`/Game/Factions/<F>/Buildings/<B>/`): `BP_<B>`, `BP_WorkArea_<B>`, `GA_Build_<B>`, `GE_<B>Defaults`, `<B>_Thumbnail`, and once it has a site `BP_Construction_<B>`.
Check a parent live with `BlueprintTools.get_parent`.

## Unit class chain (C++)
`AUnitBase` ← … `AGASUnit`, `ALevelUnit`, `AAbilityUnit`, `AMassUnitBase`, `APerformanceUnit`, `AWorkingUnitBase` → `ABuildingBase`, `AConstructionUnit`, `ATransportUnit`, `AHealingUnit`, `ASpeakingUnit`. Header folder: `Public/Characters/Unit/`.

## System → where to look
| System | Wiki file in `Source/Wiki/` (grep `## <Class>`) | Source |
|---|---|---|
| Buildings, ISM mode (`bUseSkeletalMovement`, `AdditionalISMNames`, `YawChaseISMName`) | `ABuildingBase` (Reference/09_characters-unit, 37_unit-classes), Reference/25_mass-building-states | `Characters/Unit/BuildingBase.h`, `Mass/MassUnitPlacementProcessor` |
| Build sites, ghost placement, construction | `AWorkArea` (Reference/01_actors), `AConstructionUnit` (09/37), Reference/27_mass-worker-states (`UBuildStateProcessor`, `UGoToBuildStateProcessor`); QuickStart §9 | `Actors/WorkArea.h`; drop rules in `AExtendedControllerBase::DropWorkAreaForUnit` (incl. player cliff rule `PlayerCliffClearance`), hook `AWorkArea::IsPlacementAllowed`, grid `Components/BuildPlacementPreviewComponent.h` |
| Unit separation / pushing | Reference/21_mass-avoidance | `Mass/Avoidance/UnitSeparationProcessor.cpp`; unit weight `UMassActorBindingComponent::PushWeight` (0 = from the footprint) + `RTSPushWeight::Shares` in `Mass/UnitMassTag.h` (since 2026-12-17); heavy units = `bResistPush` (weight 1e6; our rule: between two of them the standing one holds, CVar `rts.Separation.HeavyStandingHolds`) |
| Line of sight (direct fire), death blast, air/ground attack modes | — (not documented yet) | `Core/RTSLineOfSight.h` (`bRequiresLineOfSight`, `RTS.LOS.*`), `Core/RTSDeathBlast.h` (`rts.DeathBlast.*`, needs `DeathShockwaveMaterial`), `AUnitBase::AirGroundAttackMode`; see `upstream-update` §3 2026-12-17 |
| Turrets, weapon aim, body sway (material-driven), flamethrower | — (not documented yet) | `UMassActorBindingComponent::VertexTurret / VertexTurrets3D / VertexAim / BodySway`; `AUnitBase::Flamethrower`, `Mass/Flamethrower/` |
| Death VFX | — (not documented yet) | `APerformanceUnit::LayeredDeadVFX`, `DeathShockwave*`, `System/DeathVFXBudgetSubsystem.h` |
| Workers, resources, economy | `AWorkResource` (01_actors), `AWorkingUnitBase` (09/37), `AResourceGameMode` (17_gamemodes), `UResourceAttributeSet` (15_gas-module), `FBuildingCost` (14_core); QuickStart §9 | `Actors/WorkResource.h`, `GAS/ResourceAttributeSet.h` |
| Abilities, attributes, costs | Reference/15_gas-module, 20_mass-abilitys, `FAbilityCostData` (14_core); QuickStart §8 | `GAS/` |
| Unit AI states (idle, chase, attack, patrol, death) | Reference/26_mass-states, 24_mass-signals | `Mass/States/` |
| Movement, avoidance, formation, replication | Reference/21_mass-avoidance, 23_mass-replication, 28_mass-module; formation keeping: 03_Guide "New in 6.8" | `Mass/` |
| Camera | Reference/04_camera-system, 05_camera | `Characters/Camera/`. Allies config on `BP_RTSCameraPawn` (approved 2026-12-11): FOV 40, tilt −55 (`SpringArmRotator` + `SpringArmMaxRotator` + arm rotation), `ZoomPosition` = `MaxZoomOutArmLength` = `ZoomOutPosition` = 7500, `MinZoomInArmLength` 4000 (our C++ addition), `EdgeScrollSpeedScale` 1.4. After any CDO edit: compile, save, check the live PIE pawn. |
| Selection, input, commands | Reference/13_rts-player-controller, 12_controller-input | `Controller/` |
| HUD, selection box | Reference/19_hud | `Hud/HUDBase.h` |
| Fog of war, minimap | `AFogActor`, `AMinimapActor` (01_actors); QuickStart §10 | `Actors/FogActor.h` |
| Teams | `UPlayerTeamSubsystem` (36_system-module) | `System/PlayerTeamSubsystem.h` |
| Save/load | Reference/34_rts-save-system | `Save/`, `System/GameSaveSubsystem.h` |
| Widgets | Reference/39_widgets | `Widgets/` |
| Projectiles | `AProjectile` (01_actors), Reference/22_mass-projectile-module | `Actors/Projectile.h`, `Mass/Projectile/` |

## Known behavior (append as learned)
- ISM-mode buildings: the runtime ignores the Blueprint component hierarchy. Moving parts are sibling ISM components listed in `AdditionalISMNames`. `FinalTransform = Instance.CurrentRelativeTransform * BaseTransform`.
- Ground alignment places the actor at ground + `CapsuleHalfHeight`. The capsule radius drives footprint, snapping and attack range.
- The fork already has "Generals-style build sites" (refuse on enemies, evacuate friendlies, block the site), from fork commit `2d896c09`.
- **Every unit Blueprint registers itself with Mass in its BeginPlay:** `SetupMassOnActor` (units, e.g. `BP_VehicleUnitBase`, after `SetCharacterVisibility(true)`) or `SetupMassOnBuilding` (buildings, construction sites). Units are spawned invisible and only Mass makes them visible — a Blueprint missing this call stays invisible and gets no health bar.
- A build ability's `ConstructionUnitClass` overrides the WorkArea's (`WorkingUnitBase.cpp` ~625). Construction sites spawn via `AWorkArea::SpawnConstructionUnit`. The template spawns at 5–10 %; our fork spawns at placement when `bSpawnConstructionUnitOnPlacement` is on. Details (fit scale, centring, ghost hiding, HUD footprint, AI cleanup, dozer stop) are in the `construction-site` skill.
- Worker states: a worker whose build area vanishes goes `GoToBuild` → `GoToBase` → (no base) `Idle`. **Idle keeps the last Mass move target**: a unit can be "Idle" and still driving. Stop it with `StopMovement(MoveTarget, World)` (our fix in `GoToBaseStateProcessor`).
- The template logs useful runtime markers under `LogTemp`: `[Bauweg]` (work area placed, building finished) and `[BauplatzWeg]` (site position `Platz=`, worker position, path result). Use them to locate things in PIE.
- `AConstructionUnit` disables actor tick in C++ — drive Blueprint logic on construction sites with a looping timer.
- Health bars are drawn by the HUD (`AHUDBase`, `bEnableHealthBars` on `BP_RTSHudDrawer`), not by the `Healthbar` widget component (which has no widget class on any project unit). Per-type styles: `Building/Construction/Flying/GroundHealthBarSettings`; size ∝ the unit's footprint (Mass box extent if a `BoxCollision` box exists, else capsule radius).
- Mass captures a tagged `BoxCollision` box **scaled** (`GetScaledBoxExtent`). Some template code (and comments) still assume unscaled; our Base Headquarters box is a 64 cm cube scaled 6.57 × 5.23 × 0.86, so check scale whenever a box-based size looks wrong.
- The control bar shows the selected unit's `UnitIcon`.
- **Separation, who makes way (since 2026-12-12):** a `bResistPush` unit holds against lighter units. Between two heavy units, the standing one holds and the moving one steers (our fork rule); when both stand or both move, both make way (upstream). Vehicles have `bResistPush` on, infantry off.
- **Several dozers on one site:** since 2026-12-11 a helper sent to a site already being built joins it (`HandleBuildArea`). The build speed bonus counts only dozers in `Build` state (our fork); limit with `MaxWorkerCount` / `AllowAddingWorkers`.
- Diagnostics built in: `RTS.Diag.Unit`, `RTS.SeparationDiag 1`, `RTS.BuildGrid 0/1`.
- **Building navmesh (learned 2026-12-19):**
  - The template marks each building as an orange `NavArea_Obstacle` box (`AUnitBase::Multicast_RegisterBuildingAsObstacle`, UnitBase.cpp ~3819). The box is sized from the `BoxCollision` box bounds + `NavObstaclePadding`, and Recast grows it by the agent radius. It is gated by `MassActorBindingComponent.CanManipulateNavMesh` (UnitStateProcessor.cpp ~1150).
  - In Mass/ISM mode the template sets the actor's ISMs to `NoCollision` in the game world (`AMassUnitBase::InitializeAdditionalISM`, MassUnitBase.cpp ~2009), so ISM collision never blocks at runtime.
  - The project has `RuntimeGeneration=DynamicModifiersOnly`, so only modifiers change the navmesh at runtime.
  - Allies turns the template obstacle off and cuts its own hole from the walls (building doc §3.1).
  - Console `show Navigation` + `nav.DrawDistance 100000` in PIE to look at it.
  - The obstacle has three callers: Mass startup (checks the flag), build finish (`UnitStateProcessor` ~2887) and `FinishLanding`. The last two didn't check it; our fork guards inside the function (2026-12-19).
- **The `BoxCollision` box (learned 2026-12-19):**
  - Read by the HUD health bar (length = 2 × max(extent X/Y) × `Scale` from `Building/…HealthBarSettings`, drawn at the **actor centre**, HUDBase.cpp ~2243).
  - Read by hover (box transform), Mass projectile hits (`GetRadiusInDirection`: extent from the actor centre, no offset), the impact point (`ComputeImpactSurfaceXY`: box transform), placement (`WorkArea` `BuildingFoot`: live box), line of sight, separation (`bUseBoxShapeForSeparation`; buildings carry `FMassStateStopMovementTag`, so they're left out) and the construction site (`FindTaggedBoxTemplateOnClass`: the class **template**, not the live box).
  - Mass captures it once at BeginPlay; the construction script runs before that.
  - Allies fits it automatically (`FitBoxToBuilding`, building doc §6.7).
