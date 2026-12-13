---
name: rts-template
description: Map of the RTSUnitTemplate plugin (MassAI + GAS + multiplayer) and how the Allies project builds on it — which C++ class, project base Blueprint, wiki section and source file belong to each system (units, buildings, WorkArea/construction, abilities, workers/resources, camera, HUD, fog of war, Mass states, save, teams). Use whenever a task touches template behavior or a project Blueprint derived from it.
---

# RTSUnitTemplate in the Allies project

- Plugin: `Plugins/RTSRPGUn5ea1cf63ca70V9/` (v6.7.6, module `RTSUnitTemplate`, Runtime). C++ headers in `Source/RTSUnitTemplate/Public/<Area>/`, implementations in `Private/<Area>/`.
- Blueprint-first: C++ classes are parents and the project subclasses them in Blueprint. **Change behavior in Blueprint first. Use C++ only when Blueprint can't do it** (then use the `plugin-cpp` skill).
- **Before building a feature, check the `upstream-update` skill §3**: the template keeps gaining features (turrets in one mesh, flamethrower, placement grid, death VFX, select-army key, player colours, …).
- Plugin `Content/` (assets) is the Fab copy from 2026-09-29 and is not in git; features added later that need upstream assets run without them.
- Wiki (official docs, ~300 KB, ~3800 lines): `Plugins/RTSRPGUn5ea1cf63ca70V9/Source/RTS Unit Template _ Teufel Engineering Wiki.md`. **Never read it whole.** Headings look like `[¶](#aworkarea) AWorkArea` followed by a `----` / `====` line (re-exported 2026-12-12 from the online wiki). Grep `\) AWorkArea\s*$` and read that section with Read offset/limit. The source `.h` is often more precise than the wiki.
- **The wiki lags behind the code.** As of 2026-12-12 it has nothing on any feature from the Nov/Dec updates (weather, logistics, start loadout, key layouts, auto abilities, turrets, flamethrower, placement grid, death VFX, …). For those, use the `upstream-update` skill §3 and the source headers.

## Project base classes (`/Game/Bases`, `/Game/Framework`)
| Project Blueprint | C++ parent | Role |
|---|---|---|
| `BP_BuildingBase` | `ABuildingBase` | all buildings (`BP_US_Command_Center`, …) |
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
| System | Wiki section (grep the heading) | Source |
|---|---|---|
| Buildings, ISM mode (`bUseSkeletalMovement`, `AdditionalISMNames`, `YawChaseISMName`) | `ABuildingBase`, `Mass Building States` | `Characters/Unit/BuildingBase.h`, `Mass/MassUnitPlacementProcessor` |
| Build sites, ghost placement, construction | `AWorkArea`, `AConstructionUnit`, `Mass Worker States` (`UBuildStateProcessor`, `UGoToBuildStateProcessor`) | `Actors/WorkArea.h`; drop rules in `AExtendedControllerBase::DropWorkAreaForUnit` (incl. player cliff rule `PlayerCliffClearance`), hook `AWorkArea::IsPlacementAllowed`, grid `Components/BuildPlacementPreviewComponent.h` |
| Unit separation / pushing | `Mass Avoidance` | `Mass/Avoidance/UnitSeparationProcessor.cpp`; heavy units = `UMassActorBindingComponent::bResistPush` (our rule: the standing heavy one holds, CVar `rts.Separation.HeavyStandingHolds`) |
| Turrets, weapon aim, body sway (material-driven), flamethrower | — (new 2026-12-11) | `UMassActorBindingComponent::VertexTurret / VertexTurrets3D / VertexAim / BodySway`; `AUnitBase::Flamethrower`, `Mass/Flamethrower/` |
| Death VFX | — | `APerformanceUnit::LayeredDeadVFX`, `DeathShockwave*`, `System/DeathVFXBudgetSubsystem.h` |
| Workers, resources, economy | `AWorkResource`, `AWorkingUnitBase`, `AResourceGameMode`, `UResourceAttributeSet`, `FBuildingCost` | `Actors/WorkResource.h`, `GAS/ResourceAttributeSet.h` |
| Abilities, attributes, costs | `GAS Module`, `UGameplayAbilityBase`, `UAttributeSetBase`, `FAbilityCostData` | `GAS/` |
| Unit AI states (idle, chase, attack, patrol, death) | `Mass States Technical Documentation` | `Mass/States/` |
| Movement, avoidance, formation, replication | `Mass Avoidance`, `Mass Replication`, `Mass Module` | `Mass/` |
| Camera | `Camera System: Technical Deep Dive`, `ACameraBase`, `AExtendedCameraBase` | `Characters/Camera/`. Allies config on `BP_RTSCameraPawn` (approved 2026-12-11): FOV 40, tilt −55 (`SpringArmRotator` + `SpringArmMaxRotator` + arm rotation), `ZoomPosition` = `MaxZoomOutArmLength` = `ZoomOutPosition` = 7500, `MinZoomInArmLength` 4000 (our C++ addition), `EdgeScrollSpeedScale` 1.4. After any CDO edit: compile, save, check the live PIE pawn. |
| Selection, input, commands | `RTS Player Controller`, `AControllerBase`, `ACustomControllerBase` | `Controller/` |
| HUD, selection box | `HUD Technical Deep-Dive` | `Hud/HUDBase.h` |
| Fog of war, minimap | `AFogActor`, `AMinimapActor` | `Actors/FogActor.h` |
| Teams | `UPlayerTeamSubsystem` | `System/PlayerTeamSubsystem.h` |
| Save/load | `RTS Save System` | `Save/`, `System/GameSaveSubsystem.h` |
| Widgets | `Widgets Technical Documentation` | `Widgets/` |
| Projectiles | `AProjectile`, `Mass Projectile Module` | `Actors/Projectile.h`, `Mass/Projectile/` |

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
- Mass captures a tagged `BoxCollision` box **scaled** (`GetScaledBoxExtent`). Some template code (and comments) still assume unscaled; our Command Center box is a 64 cm cube scaled 6.57 × 5.23 × 0.86, so check scale whenever a box-based size looks wrong.
- The control bar shows the selected unit's `UnitIcon`.
- **Separation, who makes way (since 2026-12-12):** a `bResistPush` unit holds against lighter units. Between two heavy units, the standing one holds and the moving one steers (our fork rule); when both stand or both move, both make way (upstream). Vehicles have `bResistPush` on, infantry off.
- **Several dozers on one site:** since 2026-12-11 a helper sent to a site already being built joins it (`HandleBuildArea`). The build speed bonus counts only dozers in `Build` state (our fork); limit with `MaxWorkerCount` / `AllowAddingWorkers`.
- Diagnostics built in: `RTS.Diag.Unit`, `RTS.SeparationDiag 1`, `RTS.BuildGrid 0/1`.
