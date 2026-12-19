---
name: upstream-update
description: Template update ("fork update upstream") sessions for the RTSUnitTemplate plugin — when Silvan publishes a new version and the user has merged upstream/main into the fork. How to audit an update (range, lost fork edits, merge-made edits, Blueprint-breaking changes, new on-by-default switches, assets missing from the plugin Content folder), the inventory of every fork change that must survive a merge, the per-update log of what upstream added (so we never re-implement something the template already has), and every problem found after an update with its fix (2026-12-12: bResistPush rule change → tanks floating sideways). Use when the user says a fork/upstream/template update happened, pastes Silvan's release notes, something broke after a rebase/merge, or before building a feature that the template might already have (turrets, flamethrower, placement grid, death VFX, player colours, languages, transport landing, ...).
---

# Upstream (template) updates

Silvan (upstream, `github.com/SilvanTeufel/RTSUnitTemplate`) ships updates every few weeks and posts release notes on Discord. **The user does the merge, the rebuild and the push** (plugin repo `Plugins/RTSRPGUn5ea1cf63ca70V9/Source`, branch `main`, remote `origin` = fork, `upstream` = Silvan). Our job: audit what changed, find what touches our work, fix what broke, and log it here.
Rules from `plugin-cpp` apply: never commit, push, build or run Live Coding ourselves; plan first and wait for the user's OK; mark C++ edits `// Allies:`.

## 1. Audit procedure (read-only, do it at the start of every update session)
1. **Find the range.** `git -C <plugin> log --first-parent --merges --format="%h %ad %s (%p)"`. The newest merge `M` has parents `M^1` (our fork before) and `M^2` (new upstream tip). The previous merge's `^2` is the old upstream tip `U0`. Upstream's change = `git diff U0 M^2`.
2. **Size and files:** `git diff --stat=200 U0 M^2`. Release notes on Discord are a summary; the diff is the truth.
3. **Nothing of ours lost:** compare `git diff --stat U0 M^1` (our fork diff before) with `git diff --stat M^2 M` (our fork diff after). Same file set = nothing dropped. Then `git grep -c "Allies:" M -- .` and compare per-file counts with the inventory below.
   - Edits that live **inside earlier merge commits** (not in a normal fork commit) still show up in step 3; find their origin with `git diff --stat M^2 M` per merge, or `git log -- <file>`. Example: our 2026-10-22 hop fix (`be5a28c2`) shows as "fork diff" in `UnitSeparationProcessor`, `UnitApplyMassMovementProcessor`, `ActorTransformSyncProcessor`.
4. **Code in the DLL:** `Plugins/RTSRPGUn5ea1cf63ca70V9/Binaries/Win64/UnrealEditor-RTSUnitTemplate.dll` must be newer than the merge.
5. **Blueprint breakers** (most likely way an update breaks the project):
   - new **required** widget bindings: `git diff U0 M^2 -- RTSUnitTemplate/Public | Select-String '^\+.*BindWidget'` → every hit must be `BindWidgetOptional`, otherwise WBP children fail to compile.
   - removed / renamed `UPROPERTY` / `UFUNCTION` in `Public/` (lines starting with `-`): any Blueprint node using them breaks.
   - semantic changes of a flag our Blueprints set (see §4: `bResistPush`). Grep the diff for every property in "Our Blueprint settings that depend on template semantics" below.
6. **New on-by-default behaviour:** `git diff -U0 U0 M^2 -- RTSUnitTemplate/Public | Select-String '^\+\s*(bool\s+b\w+\s*=\s*true|float\s+\w+\s*=)'`. Each new `= true` / non-zero value is live in our game right away.
7. **Missing assets:** the git repo covers **only `Source/`**. The plugin's `Content/`, `Config/`, `Resources/` and `.uplugin` are the Fab copy (Content dated 2026-09-29) and **are never updated by a merge**. Grep new code for hard-coded paths `'"/[A-Za-z]+/[^"]*"'` and test each with `Test-Path` under `Plugins/RTSRPGUn5ea1cf63ca70V9/Content/` (`/RTSUnitTemplate/...` → `Content/...`). Missing = the feature runs without its asset (grid off, no material, etc.). New Content comes only from Silvan (Fab update or his Google link, see the plugin README).
8. **Overlap with our edits:** for every file in the inventory, read upstream's diff of that file next to our `// Allies:` blocks (e.g. `AWorkArea::HandleBuildArea`, `DropWorkAreaForUnit`, the separation processor).
9. Report to the user: verdict (critical or not), what touches our work (with the setting to change if it hurts), what's irrelevant now, what to test in PIE.

## 2. Fork inventory (must survive every merge)
Our own plugin commits (`git log --first-parent --no-merges --author=Orel`), newest first:
| Commit | What | Files |
|---|---|---|
| (2026-12-19) | `Multicast_RegisterBuildingAsObstacle` honours `CanManipulateNavMesh` on every path. The build-finish call (`UnitStateProcessor` ~2887) and `FinishLanding` skipped the flag, so newly built buildings got the orange obstacle; it showed once the box was fitted to the building | `UnitBase.cpp` |
| (2026-12-16) | Vision rule: the drop check reaches as far as the fog mask draws (pixel rounding + 10 % soft edge, `RevealReach`), so a clear ghost at the fog edge is no longer refused; the vision/placement refusal now logs a line (`plugin-cpp` lessons 2026-12-16) | `WorkArea.cpp` (`IsFootprintSeenByTeam`), `ExtendedControllerBase.cpp` (`DropWorkAreaForUnit`) |
| (2026-12-16) | Hand-off bridge at 100 %: work area shows its placeholder (asset materials) until the finished building draws; called at once from the finish block (`construction-site` plugin change 6) | `WorkArea.cpp` (`HideWhenFinishedBuildingVisible`), `UnitStateProcessor.cpp` |
| (2026-12-12) | Heavy standing unit holds vs another heavy (CVar `rts.Separation.HeavyStandingHolds`), §4. Since merge `1ad63121` (2026-12-17) it sits on upstream's weights: after `RTSPushWeight::Shares` it overrides the shares to 0 (standing) / 2 (moving) when both units are `bResistPush` (both weigh 1e6, so weights alone would split the push) | `Mass/Avoidance/UnitSeparationProcessor.cpp` |
| `b02e20ec` | `ACameraBase::MinZoomInArmLength` | `CameraBase.h/.cpp` |
| `93628b32` | Build speed bonus counts only dozers in `Build` state | `UnitStateProcessor.cpp` |
| `8bf22a0e` | Construction site at placement (`bSpawnConstructionUnitOnPlacement`, `SpawnConstructionUnit`, AI orphan cleanup, Dead-handler guard) | `WorkArea.h/.cpp`, `ExtendedControllerBase.cpp`, `UnitStateProcessor.cpp` |
| `967c127c` | Site footprint from the scaled `BoxCollision` box | `ConstructionUnit.cpp` |
| `b22ae895`, `17c79826`, `8c0449e9` | Generals placement rules (red ghost on units / buildings / sites / fog, non-walkable site, terrain rule), ghost rotation with held LMB | `WorkArea.h/.cpp`, `ExtendedControllerBase.h/.cpp` |
| `8d18efe2`, `19651d02` | Hover: no hover over the control bar, fogged enemies not hoverable (fog gate) | `MassUnitHoverProcessor.cpp`, `HUDBase.cpp` |
| `44192c17`, `fcc08653`, `9f48260a` | Minimap: fixed square while rotating, left click sends units, right click pans | `MinimapWidget.cpp`, controllers |
| `d108836b`, `ac71942b`, `1ea9fe97` | One move marker at the click, no selection rings, health bar on hover | `HUDBase`, controllers |
| `be5a28c2` | Anti-hop: no character depenetration on top of Mass, Idle stays in separation, separation every frame (`ExecutionInterval 0`), sidestep capped (`MaxSidestepSpeed`), Mass snaps teleport physics | `UnitBase.cpp`, `UnitSeparationProcessor.h/.cpp`, `UnitApplyMassMovementProcessor.h/.cpp`, `ActorTransformSyncProcessor.cpp` |
| `ee5bcc48`, `273a4c09` | Zoom-out cap `MaxZoomOutArmLength`, follow landscape only, edge scroll ignores height | camera |
| `9d64626c` | Marquee selects on release | `HUDBase`, controllers |
| (GoToBase) | Dozer stops when its site dies (`StopMovement` in the no-base branch) | `GoToBaseStateProcessor.cpp` |
Reverted on purpose (don't bring back): `2d896c09` (refuse/evacuate/block site, replaced by `17c79826`), `e337c25e` + `b9c9cf63` (left-click orders).

**Our Blueprint settings that depend on template semantics** (re-check each one against the diff on every update):
- `bResistPush = true` on the `MassActorBindingComponent` of `BP_VehicleUnitBase`, `BP_Sherman_M4`, `BP_Caterpillar_D7_Dozer` (infantry: false). See §4. Since 2026-12-17 it means weight 1e6 in `FMassAgentCharacteristicsFragment::GetPushWeight`.
- `PushWeight` (same component, default 0 = from the footprint): not set by us anywhere. If we ever set it on a vehicle that has `bResistPush`, it is ignored (`bResistPush` wins).
- `bRequiresLineOfSight` (same component, default **true**): only counts for straight-projectile units; we have none yet. Decide per unit when the first ranged unit exists.
- `DeathShockwaveMaterial` (`APerformanceUnit`): **empty on all our Blueprints**. Setting it also switches on the death blast (damage + push to every team), not just the shock-wave look.
- Work areas: `bHideMeshOnBuildStart`, `bSpawnConstructionUnitOnPlacement`, `ConstructionUnitReachFactor 0.5`, `bConstructionUnitBuildsAlone = false`, `MaxWorkerCount 3`.
- Construction sites: `MinConstructionScale = MaxConstructionScale = 1`, zeroed rotate/oscillate/pulsate.
- Camera (`BP_RTSCameraPawn`): FOV 40, tilt −55, `ZoomPosition` = `MaxZoomOutArmLength` = `ZoomOutPosition` = 7500, `MinZoomInArmLength` 4000, `EdgeScrollSpeedScale` 1.4.
- Placement toggles on `BP_WorkAreaBase` + each child work area (all default off in C++).
- **Building navmesh (2026-12-19, building doc §3.1):**
  - `CanManipulateNavMesh = false` on `BP_BuildingBase` and every building child, so the template's `Multicast_RegisterBuildingAsObstacle` (orange `NavArea_Obstacle`) is off. `NavObstaclePadding` 5.
  - The hole comes from our own Blueprint code. Hidden `NavCollision` / `NavPart` StaticMesh copies of the ISMs are made, then a `NavModifierComponent` is added at BeginPlay.
  - It relies on these template facts:
    - Mass/ISM mode sets building ISMs to NoCollision at runtime (`AMassUnitBase::InitializeAdditionalISM` / `RemoveAdditionalISMInstances`). If upstream stops doing that, the ISMs' own UCX would block as well, which is harmless.
    - The template keeps creating ISMs from `AdditionalISMNames`.
    - The `BoxCollision` box is not used for anything else navmesh-related.
  - On each update, grep the diff for `CanManipulateNavMesh`, `RegisterBuildingAsObstacle`, `NavObstacle`, `SetCanEverAffectNavigation`, `NavModifier`. If upstream adds a new caller of `Multicast_RegisterBuildingAsObstacle`, our guard covers it. If upstream moves the obstacle code into another function, the guard must move with it.
- **Building box (2026-12-19):**
  - `bFitBoxToBuilding = true` on `BP_BuildingBase` + children; `FitBoxToBuilding` / `ApplyBoxFit` set the `BoxCollision` box from the body mesh bounds, scale 1.
  - It relies on these template facts:
    - Mass captures the box at BeginPlay (`InitializeMassEntityStatsFromOwner`, scaled extent + box transform for hover), after the construction script;
    - the HUD bar length is 2 × max(box extent X/Y) × `Scale` and is centred on the actor;
    - the construction site reads the class **template** box (`FindTaggedBoxTemplateOnClass`).
  - Grep for `BoxCollisionTag`, `GetScaledBoxExtent`, `GetUnscaledBoxExtent`, `IndicatorFootprint`.
- `BP_RTSHudDrawer`: `BuildingHealthBarSettings.Scale` and `ConstructionHealthBarSettings.Scale` = 0.8 (2026-12-19).

## 3. Update log — what upstream added (check here before building anything)
### 2026-12-12 merge `1f66d279` (upstream `7d1f9752` → `390034ba`, 144 files, +12.3K lines)
| Feature | Where (class / property) | Default | Notes for Allies |
|---|---|---|---|
| **Placement grid** (red/green cells + orange offset arrow while dragging) | `UBuildPlacementPreviewComponent` (created on the local controller), `AExtendedControllerBase::bShowBuildPlacementPreview`, `BuildPlacementPreviewClass`, `ComputeBuildPlacementMask` | on | Needs `/RTSUnitTemplate/RTSUnitTemplate/Materials/BuildGrid/M_BuildPlacementGrid` — **missing in our Content** → log `[BuildPreview] grid material missing`, grid off, arrow stays. Console `RTS.BuildGrid 0`. Grid only reads the drop rules, it doesn't add any. |
| **Player cliff rule** | `AExtendedControllerBase::PlayerCliffClearance` (250), `BuildCliffCellSize` 100, `BuildCliffObstacleMargin` 450, `IsTooCloseToBuildCliff`, `GetBuildCliffRule` | **on (250)** | Drop refused if no navmesh within 2.5 m of the footprint. Gaps made by buildings/work areas don't count; rocks, trees, water, map edges may. Overlaps our terrain rule. Open: test near cliffs/rocks/coast; 0 on our controller BP turns it off. |
| **Placement hook** | `AWorkArea::IsPlacementAllowed(FText& OutReason)` BlueprintNativeEvent, asked while dragging (flash) and in `DropWorkAreaForUnit` (reject) | returns true | Future: our placement rules could move into a Blueprint override here and shrink our C++ diff. |
| Build material tint per area | `AWorkArea::BuildColorTint`, `ColorTintParameterName` | alpha 0 = off | — |
| Extensions auto-fit per side, mirrored side offset | `ABuildingBase::GetExtensionSideDistances`, `bExtensionMirrorSideOffset` | — | — |
| Relocating (flying) bases update roads + workers | `ABuildingBase::WatchBaseRelocation` | — | — |
| **Helpers join a site already being built** | new branch in `AWorkArea::HandleBuildArea` (`AddWorkerToArray`) | active for us | Fits our design (`MaxWorkerCount 3`, +50 % per extra dozer, counted only in `Build` state). One dozer per building = `MaxWorkerCount 1` or `AllowAddingWorkers false`. |
| Worker fixes | `GoToBuildStateProcessor` (SwitchingState watchdog; near + stuck 1.5 s = arrived), `GoToBase` (no shuttle when the building stands), `BuildingAvailable` counts `bFinalBuildingSpawned`, workers resume the job after combat (`PlaceholderSignal = GoToBuild`), fixed repair slots (`RepairSlot`) | — | All good for dozers. |
| Followers fight within a leash and return | `FollowEngageLeash` 2500, `PassiveFollowEngageLeash` 1200, `IdleStateProcessor::FollowReturnHysteresis` | — | Followers used to only follow; now they engage enemies within the leash, then go back to their slot. |
| **Leader ring** (the unit others follow) | `UFollowedUnitMarkerProcessor` (new), drawn by `AHUDBase::DrawFollowedLeaders`: thin ring + three turning chevrons; settings in `DefaultGame.ini` `[/Script/RTSUnitTemplate.FollowedUnitMarkerProcessor]` (line width, update interval, ...) | on, own team only | Summoned units (e.g. a leader's interceptors) don't count. The follow **order** itself is old (see "Existed before" below). |
| Idle allies react to a spotted enemy | `UDetectionProcessor::AllyAlertRadius` 900 | on | — |
| Flyers formation above ground units | `AControllerBase::bLayerFlyersAboveGround` | on | Mixed groups: flyers take slots of their own layer above the ground units (also in drawn formation lines). |
| Air height avoidance | `UUnitSeparationProcessor::bAirHeightAvoidance` + `AirAvoid*` | on | — |
| Separation by box footprint | `UUnitSeparationProcessor::bUseBoxShapeForSeparation` (units with a `BoxCollision`-tagged box) | on | — |
| Smooth separation push (spread over frames) | `SpreadPush` in `UnitSeparationProcessor` | — | Overlaps our anti-hop fix (`ExecutionInterval 0` → share = dt/0.01, so weaker above 100 FPS). Works; candidate to drop ours later. |
| **`bResistPush` rule changed** | `UnitSeparationProcessor` yield rule | — | **Broke our vehicles**, see §4. |
| **Flamethrower** (cone damage + burn) | `AUnitBase::Flamethrower` (`FFlamethrowerSettings`: `bEnabled`, `ConeHalfAngle`, `BurnDuration`, `BurnDamageFraction`, `FlameMaterial`, `FlameSound`, ...), `UFlamethrowerProcessor`, `UFlamethrowerSubsystem` | off | WW2: M2 flamethrower, Crocodile. Fires no projectile when enabled. |
| **Turrets / aim / sway in one mesh, driven by the material** (vertex animation via ISM custom data) | `UMassActorBindingComponent::VertexTurret` (yaw turret), `VertexTurrets3D` (ball turrets, air/ground filter, alternating barrels), `VertexAim` (pitch), `BodySway` (hover bob, tilt, recoil, banking); `MulticastAimTurretsAt`; `UGameplayAbilityBase::bAimVertexTurretsAtCastTarget` | off | **Sherman turret/gun:** check this before building our own turret logic. Needs a material that reads the custom-data indices (25+, 36, 37, 40). |
| **Death VFX overhaul** | `APerformanceUnit::LayeredDeadVFX` (`FLayeredDeathVFX`), shock-wave decal (`DeathShockwave*`), blast, `UDeathVFXBudgetSubsystem` (`rts.DeathVFX.*`) | empty = legacy | Old `DeadVFX` / `DeadVFXArray` still work (moved to "Legacy"). Shock-wave material `M_DeathShockwave_AH` is upstream Content. |
| Flying transporters land to load/unload | `ATransportUnit::LandingMode`, `bLandToLoad`, `LandingDustMaterial`, `Landed/TakeOffAnimationTable` | off | — |
| Boss roars | `AUnitBase::RoarSound`, `bRoarOnSight` | on, but no sound = nothing | — |
| Twin shots aligned to shooter, crash pose on ground hit | `AProjectile` | — | — |
| Queue-once abilities, activation montage | `UGameplayAbilityBase::bQueueOnlyOnce`, `ActivationMontage` | off | — |
| Pixel-accurate hover | `AUnitBase::bPreciseHover` (ray vs. mesh triangles, needs Chaos/PhysicsCore) | off (opt-in) | Useful for odd-shaped buildings. Our fog gate still applies. |
| Player colours, patterns, crests, glow, vividness + 3D preview | `AResourceGameState::TeamColors`, `TeamEmissiveColors`, `TeamColorVividness`, `CrestPlacementTable`, `APlayerColorPreviewActor` | — | Needs upstream Content. |
| Language selection, localized ability texts | `URTSLanguageSubsystem`, `UMenuButtonLayout` | — | — |
| Defeat screen: Spectate, Retry Nearby (same seed), Exit; instant surrender | `UWinLoseWidget`, `ACameraControllerBase::RequestRetryNearby`, `MatchEndServerTime`, `MatchEndKills` | — | Needs upstream widgets. |
| Difficulty paces enemy waves | `StartLoadoutTypes`: `EnemyWaveIntervalMultiplier`, `EnemyCountMultiplier`, `EnemyGraceSeconds` | — | — |
| Solo: no countdown for selection / talent pause | `bTimeLimitOnlyInMultiplayer`, `bTalentPauseTimeLimitOnlyInMultiplayer` | on | — |
| **"Select Army"** key/button (Zero Hour's Q) | `AExtendedControllerBase::SelectAllCombatUnits`, `ERTSKeyAction::SelectAllCombat`, button in `TaggedUnitSelector` | — | Use instead of writing our own. |
| Ctrl+click on unit buttons, camera speed sliders | `ACameraBase::GetUserPanSpeed/SetUserPanSpeed` (GameUserSettings `[RTSUnitTemplate] CameraKeySpeed/CameraEdgeSpeed`, 0.25–3, default 1) | 1 | Pan acceleration now scales with the speed factor (our `EdgeScrollSpeedScale` 1.4 → edge scroll ramps 1.4× faster). |
| Build-placement zoom | `ACameraBase::BuildZoomPositionScale` 1.5 (zoom-in to `ZoomPosition` × 1.5 while dragging) | 1.5 | **No-op for us**: `ZoomInToPosition` only zooms in; 7500 × 1.5 > our max arm. |
| CameraUnit steering with right mouse | `ACameraControllerBase::bSteerCameraUnitWithRightMouse` | off | — |
| Story portraits lip-sync | `UStoryWidgetBase` | — | For campaigns later. |
| Letterboxed loading screen (ultrawide) | `ULoadingWidget` | — | — |
| Loss condition counts early deaths, match clock freezes | `TagsEverAliveMap`, `GameTimerWidget` | — | — |
| **Diagnostics** | console `RTS.Diag.Unit` (`UnitDiagCommand.cpp`), `RTS.SeparationDiag 1`, `[HotkeyDiag]` log on Tab | — | Use these before adding our own logs. |
| Build.cs | + `Chaos`, `PhysicsCore` | — | — |

**Existed before this update, noticed by the user 2026-12-12 (don't re-implement):**
| Feature | Where | Since | Notes |
|---|---|---|---|
| **Draw a formation** (hold RMB with units selected, draw a path, the units line up along it; hold LMB = attack-move line) | `ACustomControllerBase::BeginFormationLineDrag` / `UpdateFormationLineDrag` / `FinishFormationLineDrag`, `BuildFormationLineOrder`, preview drawn by `AHUDBase` (`bFormationLineActive`, `ClearFormationLine`). Settings on the controller: `FormationLineHoldTime` 0.25 s, `FormationLineDragThreshold` 150, `FormationLineDragThresholdPixels` 30, `FormationLineMaxLength` 20000, `bFormationLineEnforceMinSpacing` true | `9dcdacb4` 2026-07-31 "Formations and more" | Needs at least 2 selected units. |
| **Follow a leader** (units selected, RMB on one of your own units: the selection follows it) | `ACustomControllerBase::ExecuteFollowCommand` → `Server_SetUnitsFollowTarget` (+ `ScheduleFollowRetry`), `AUnitBase::ApplyFollowTarget`, Mass `FriendlyTargetEntity`, signals `HandleUpdateFollowMovement` / `HandleCheckFollowAssigned` in `UnitStateProcessor` | 2026-06 | The ring and the leash fighting are new (table above). |

**To handle later (the user's list, 2026-12-12):**
- Decide how we use the drawn formation and follow-a-leader in Allies (keep as is, tune the settings, or turn off).
- RMB on a friendly unit now means "follow". When we add repair, healing or loading into transports, check which command wins for each unit type (e.g. a dozer right-clicking a damaged tank must repair, not follow).
- Placement: test the cliff rule near rocks/cliffs/coast; decide on the grid (needs Silvan's Content) and the `IsPlacementAllowed` hook for our rules.
- Separation: our anti-hop fix vs upstream's `SpreadPush` (candidate to drop ours after a test).
- WW2 features to use later: turrets/aim/recoil in one mesh (Sherman), flamethrower, Select Army key, death VFX, player colours, languages, defeat screen.
- (2026-12-17) When the Sherman/first ranged unit fires: decide whether finished buildings may block its shots (`bRequiresLineOfSight` per unit; Zero Hour mostly shoots over buildings). Artillery/mortars use arc projectiles and skip it anyway.
- (2026-12-17) When vehicles/buildings get explosion VFX: setting `DeathShockwaveMaterial` also turns on the death blast for that unit. Tune `rts.DeathBlast.*` then (friendly fire included), or set `Enable 0`.
- (2026-12-17) Planes: try `AirGroundAttackMode` (`MeleeDescendOnGround` + `GroundAttackFlyHeight`) for strafing.
- (2026-12-17) With auto weight, a vehicle without `bResistPush` is already ~10–15× a soldier. `bResistPush` is still needed between vehicles (our heavy-standing rule only looks at `bResistPush` units). Keep it on vehicles.

### 2026-12-16 wiki refresh (docs 6.8.19, no code merge)
The wiki moved to tabs; now kept as an offline folder `Source/Wiki/` (see `rts-template`). Compared with the old single-file export: all 269 old sections are still there, the 39 Reference chapters are almost unchanged, plus a new **QuickStart** (12 steps) and **Overview**. News from `03_Guide.md` "New in 6.8" and the Reference (classes checked in our source the same day):
| Feature | Where | In our fork? | Notes |
|---|---|---|---|
| Plugin project settings (AI time scale, travel, formation keeping `bFormationEnabled`, `FormationBoostNear`, …) | `URTSUnitTemplateSettings` (*Project Settings → Plugins → RTS Unit Template*) | yes | Not looked at yet. |
| **Formation keeping** while moving + picker widget | `UUnitFormationSubsystem`, `UUnitFormationGatherProcessor` / `SteerProcessor`, `UFormationSelectorWidget` | yes | Not the same as the drawn formation line (§3 above). |
| **Capacity perf test** | console `RTS.PerfTest.Capacity` (`URTSPerfCapacityTest`) | yes | Use it for the planned stress test. |
| **Attribute tree** (2nd upgrade track, own point pool, radial UI) | `UAttributeTreeWidget`, DataTable `FAttributeTreeNodeRow`, `ALevelUnit::InvestInAttributeTreeNode` / `GrantAttributeTreePoints`; tests `RTS.AttributeTree.Test`, `RTS.Speed.Test` | yes | Candidate for veterancy / upgrades. |
| Tutorial, survival, boss waves | `ATutorialActor`, `UTutorialWidget`, `USurvivalScoreSubsystem`, `ABossWaveSpawner` | yes | Tutorial for campaigns later. |
| New abilities | `UFlyingBuildingAbility`, `USupplyBoostAbility`, `UAreaBuffAbility`, `UFrontalSlashAbility`; `UAutoAbilitySubsystem`, `UAbilityTemplateSubsystem` | yes | Look at `USupplyBoostAbility` when we build the supply system. |
| **Line of sight** | `URTSLineOfSightSubsystem` | yes since merge `1ad63121` (2026-12-17) | See the 2026-12-17 table below. |
| Removed: unit AI controllers (Apr 2026; logic now in Mass state processors) and `ASelectionCircleActor` (May 2026; HUD draws the rings: `SelectionColor`, `SelectionThickness`, `SelectionSizeMultiplier`) | Reference `11_ai-controller`, `01_actors` | already gone | Project assets checked: none referenced them. |
Still not documented: turrets in one mesh, flamethrower, `IsPlacementAllowed` / grid, death VFX, `bResistPush`, Select Army.

### 2026-12-17 merge `1ad63121` (upstream `390034ba` → `cf78c50c`, branch `feat/los-push-weight-death-blast`, 30 files, +1.6K lines)
Audit result: not critical. Fork diff unchanged (same files, same `Allies:` counts), no `BindWidget`, nothing removed from `Public/`, no hard-coded asset paths, DLL newer than every source file. Wiki checked the same day: still docs 6.8.19 and none of the names below are in it (only a one-line "Line of sight" in `03_Guide.md`), so the offline copy was not refreshed.
| Feature | Where (class / property) | Default | Notes for Allies |
|---|---|---|---|
| **Unit weight** (heavy units aren't shoved by light ones; light ones slide around them) | `UMassActorBindingComponent::PushWeight` (0 = auto: footprint area / a 40 uu soldier circle), `FMassAgentCharacteristicsFragment::GetPushWeight` (`bResistPush` = 1e6), `RTSPushWeight::Shares` (`UnitMassTag.h`, `HeavyRatio` 2: 2× heavier = doesn't move at all, between that by ratio). Used in `UnitSeparationProcessor` (push + nudge), `UnitMovingAvoidanceProcessor` (`WeightScale`: a heavy unit no longer steers around light ones), attack nudges in Chase/Pause | on | Replaces the 2026-12-12 `bResistPush` yield rule. Our heavy-standing fix was re-fitted on top during the merge (§2). Tanks/dozer now drive through infantry and the soldiers make way (Zero Hour feel). |
| **Line of sight** for direct-fire ranged units | `URTSLineOfSightSubsystem` (`Core/RTSLineOfSight.h`), `UMassActorBindingComponent::bRequiresLineOfSight`, `FMassCombatStatsFragment::bRequiresLineOfSight`; console `RTS.LOS.*` (`Debug`, `CacheSeconds`, `MoveTolerance`, `MaxTracesPerFrame`) | **on** (only `UseProjectile` + projectile without arc) | Blockers: landscape (trace) and living `ABuildingBase` shapes (`BoxCollision` box + mesh box, math, no collision channel). Units, energy walls, our construction sites (`AConstructionUnit` is not `ABuildingBase`) and work areas never block. Arc projectiles (`ArcHeight` / `ArcHeightDistanceFactor` > 0, e.g. artillery) skip it. |
| **Air/ground attack modes** | `AUnitBase::AirGroundAttackMode` (`Default` / `GroundProjectileAirMelee` / `MeleeDescendOnGround`), `GroundAttackFlyHeight` 150, `UsesProjectileAgainstCurrentTarget`, `GetEffectiveFlyHeight` | `Default` (old behaviour) | Candidate for planes (strafing runs that dive onto ground targets). |
| **Death blast** (exploding buildings/vehicles damage + push nearby units of **all** teams, scaled by `ScaleDeadVFX`) | `URTSDeathBlastSubsystem` (`Core/RTSDeathBlast.h`), queued from `AUnitBase::DeadMultiCast`; CVars `rts.DeathBlast.Enable` 1, `Radius` 220, `Damage` 45, `Push` 260, `EdgeFactor` 0.35, `MinDamageFraction` 0.3, `PushTime` 0.35, `Debug` | on, but only for units with a `DeathShockwaveMaterial` | **Inactive for us** (no Blueprint sets that material, and `M_DeathShockwave_AH` is upstream Content we don't have). Buildings are never damaged or pushed by it. |
| Varied death explosions; building explosions start near the ground | `APerformanceUnit` death VFX, `rts.DeathVFX.Variation` | on | Only with `LayeredDeadVFX` / death VFX set. |
| Abilities: aimed casts track a moving unit; queue bypass | `FMassAITargetFragment::AbilityTargetEntity` (`CastingStateProcessor`), `UGameplayAbilityBase::bSkipsAbilityQueueLimit` | off | — |
| ESC menu pauses single player; Pause button hidden in SP/replays | `UMapMenuWidget` | — | Only if we use their map menu. |
| Fix: extension build ability unlocked after the extension dies | `ABuildingBase::RefreshExtensionBuildAbility`, `NotifyOriginExtensionGone`; called from `AConstructionUnit::EndPlay` and `UnitStateProcessor` (dead site, `HandleStartDead`) | — | Touches the same `UnitStateProcessor` block as our site code; no conflict. |
| Fix: losing the base ends the match at once | `ARTSGameModeBase::CheckWinLoseCondition` (lose check opens at start + 10 s; `AllBuildingsDestroyed` only after the team ever had buildings) | — | New `[WinLose]` log line. |
| Fix: reinforcement armies go to the rally point | `UStartLoadoutComponent` | — | — |

Older updates (before this skill existed) already brought: start loadout, difficulty and lobby AI slots, key layouts, auto abilities, weather actor, logistics roads/pipelines, procedural maps, talent pause, under-attack minimap alerts, unit stats tooltip, story widgets. Grep the source before building any of these.

## 4. Problems found after updates, and fixes
### 2026-12-12: tanks float sideways when a dozer drives into them
- **Symptom:** a dozer touching infantry makes the soldier step aside (fine), but a dozer touching a Sherman pushes the tank sideways ("floating").
- **Our earlier fix (before the update):** `bResistPush = true` on the vehicles' `MassActorBindingComponent` (a Blueprint setting, not code). Old rule: a `bResistPush` unit is **never** pushed.
- **Cause:** upstream (`ecc4cf09`, 2026-12-11) changed the rule in `UUnitSeparationProcessor::Execute` to `bAYields = !A.bResistPush || B.bResistPush`: it only protects against **lighter** units; two heavy units both make way (so two heavy units can't stay stuck inside each other). Dozer and Sherman are both heavy → both pushed. Turning the flag off doesn't help either: then both are normal units and both make way, and the dozer would also hop away from infantry.
- **Fix (plugin `.cpp` only, Live Coding, tested OK by the user):** `FClumpUnitInfo::bIsStanding` (only computed for `bResistPush` units: Idle, Build, Repair, ResourceExtraction, or Attack/Pause without `bCanMoveWhileAttacking`). Between two heavy units where exactly one stands, the standing one holds and only the moving one makes way. Both standing or both moving → upstream rule (both make way). Switch: console `rts.Separation.HeavyStandingHolds` (1 = ours, default; 0 = upstream).
- **Why a CVar, not a UPROPERTY:** Mass processors are not edited in Blueprint (their CDO settings live in ini), and a CVar keeps the change `.cpp`-only (no header → no full build) and lets the user compare both rules live in PIE.
- **Lesson:** an update can change what a flag **means** without renaming it. Keep the list "Our Blueprint settings that depend on template semantics" (§2) and grep the diff for each one.

## 5. Lessons
- The Discord notes are short and sometimes pasted twice or with stray lines. Audit the diff, not the post.
- The user's editor is live: values can change between two reads (the user toggled `bResistPush` while we talked). Re-read right before advising, and say when a value differs from what was read earlier.
- A parent Blueprint default doesn't reach children that store their own value. Set flags like `bResistPush` on the base and on each existing child, compile, save, check in PIE (see `allies-unreal`).
- The wiki is kept offline in the plugin repo at `Source/Wiki/` (one file per tab and Reference chapter; downloaded by Claude, last 2026-12-16, docs 6.8.19). Since 2026-12-16 the site uses tabs, so the user can no longer copy-paste it: Claude refreshes it (recipe in `Wiki/README.md` and the `rts-template` skill). On every update: refresh the folder, `git diff` it in the plugin repo, and log the news in §3. The online wiki lags behind the code, so §3 + the source headers stay the reference for new features; grep the folder for a few new property names (e.g. `Flamethrower`, `VertexTurret`, `IsPlacementAllowed`) to see whether Silvan has documented them yet.
