---
name: building-pipeline
description: Turning a building 3D model into a working RTS building — the locked TripoAI generation recipe and texture/triangle budget (4K PBR, 200K, Triangle; Max Texture Size 2048 in Unreal; never decimate), damage-state rules and names (Pristine → Damaged → Heavily → Rubble, made in Blender, never in Tripo; folders and shared damage assets), Blender segmentation, pivots, scale, collision (UCX) and sockets, FBX export, Unreal import, PBR materials, ISM-mode Blueprint, Nanite, verification, and door/part animation. Use for any new building, generating a building in Tripo, questions about building textures/triangles/VRAM/Nanite cost, building damage states, the USA building roster and short codes, or when fixing or re-exporting an existing one (Base Headquarters, Supply Depot, Barracks, Armor Factory, Power Plant, Tactical Warfare Center, Infantry Bunker, M1 Anti-Tank, M45 Maxson, Naval Shipyard, War Operations Center, …).
---

# Building pipeline (Blender → Unreal)

**The source of truth is** `Content/Workflows/Building Pipeline – Blender → Unreal.md` (Steps 0–6 + Pitfalls). Read the step you're working on from it. Don't work from memory. This skill adds the session routine and lessons not yet in the doc.

## Generation standard (locked 2026-12-13; details and test data in doc §0.4–0.5)
- **Tripo:** HD Model, H3.1 "Refined & Reliable", **4K**, **PBR ON**, **Triangle**, **200K**. The same for every building.
- **Never decimate a Tripo mesh** (no Decimate, Remesh or Voxel): its texture is baked to those exact triangles and gets stretched. For fewer triangles, regenerate in Tripo. Cut, separate, delete and push are fine.
- **Unreal:** `MaxTextureSize = 2048` on every building texture (4K master kept inside), Nanite on for rigid parts.
- **Damage states (names agreed 2026-12-17, industry standard; full rules and naming table in doc §0.5):** never from Tripo. Made in Blender as a chain **Pristine → Damaged → Heavily → Rubble**, same UVs, same texture set, plus a shared tileable damage material, a second slot for cut faces, and decals. Discrete mesh swap at health thresholds, with effects layered on top.
  - Pristine meshes have no suffix (`SM_USBHQ_Body`). Damaged/Heavily add the state (`SM_USBHQ_Body_Damaged`, `SM_USBHQ_Body_Heavily`), only for parts that change. Rubble is one merged mesh with the full base name (`SM_USBaseHeadquarters_Rubble`).
  - All states live in the building's one `.blend`, one collection per state (`USBHQ_Pristine`, `USBHQ_Damaged`, `USBHQ_Heavily`, `USBHQ_Rubble`). In Unreal, damaged meshes go in `Meshes/Damage/` (the user may revisit this once they see it).
  - Shared damage materials, decals and Niagara: `/Game/Assets/BuildingDamage/{Materials,Decals,FX}` (kept in git by a `.gitignore` exception); Blender textures in `SourceArt\Shared\BuildingDamage\Textures\`.
  - `check_names.py` accepts the state suffixes, the Rubble mesh and the shared `M_/T_BuildingDamage_*` names.
- **Death and Rubble (agreed 2026-12-17, doc §0.5a):** effects + Chaos collapse of about **10 big pieces** (the user rejects "300-chunk jigsaw" fracture) + Rubble that units drive over and that can be built on; it sinks away later.
  - `GC_<B>_Collapse` is made in **Unreal Fracture Mode** (hand-placed planar cuts on the Heavily body, plus the existing parts), **no Blender**. The user doesn't want Blender rework after the four states. Blender is only a per-building fallback if cut faces on a Tripo open shell look bad, and it never redoes the state meshes.
  - **To do first:** a Fracture Mode test on the Base Headquarters body before any damage work, to learn whether Tripo shells cut cleanly.
  - Fallback = the whole building sinks (off-screen or fogged deaths, Low setting, simultaneous-collapse cap from the stress test).
  - Event-graph / Blueprint work for death is its own roadmap step.
- Don't argue for lower triangle counts or 4K-in-game again without new evidence. The user approved this standard after testing it.

## Routine
**Start from the doc's "Fast path" checklist** (top of the doc): it is the whole building in order, with section pointers. The steps below are the session rules around it.

0. **Gate check (doc §1.1 step 0)** before any Blender work: Tripo recipe used, 4 PBR maps at 4K, Blender count ~200K.
1. **Ask the user first** (the doc requires it): which parts move and how, whether doors let units in/out, whether there is a flag/cloth.
2. Present the roadmap using the doc's steps, with event-graph or animation logic as separate steps. **Wait for the OK.**
3. Blender work goes through the `blender` MCP (`execute_blender_code`, `look`). Check `get_scene_info` first and the file path (`bpy.data.filepath`).
3a. **Size approval before pivots, collision and sockets (doc §2.1a, since 2026-12-15).** Export only the merged placeholder, import it into `/Game/_SizeTest/`, place it next to the HQ and a D7, and let the user scale it by eye at the game camera. Apply that scale in Blender, delete the test assets, and only then measure pivots, hulls and sockets and export once. Never pick the size as a number alone: the Supply Depot at ≈ 8 m footprint, inside the standard's range, read far too small because it is low, and had to be rescaled ×1.4/×1.6 after the full Unreal setup.
4. **Step 5 (import) is done by Claude via MCP** (since 2026-12-15, unless the user says otherwise). Recipe, fix-ups and mesh replacement: doc §5.
5. Unreal work goes through the `unreal-engine` MCP (see the `allies-unreal` skill). Template rules (ISM mode, `AdditionalISMNames`, capsule) are in the doc §6.4 and the `rts-template` skill. **Re-read Blueprint values right before computing from them**, and verify on a freshly placed copy.
6. **Full dozer flow (doc §6.7):** tag, GE copy, building CDO settings, work area, construction site, GA (parent `BP_BuildBuildingBase_C`), D7 `DefaultAbilities`. Static extras (crane cable) → doc §6.8.
7. Finish with the doc's §6.9 report and a screenshot.
8. **Construction site (every building gets one):** once the building and its work area work, follow the recipe in the `construction-site` skill. In short:
   - create `BP_Construction_<B>` as a child of `BP_ConstructionUnitBase` and set on it the building's capsule, health-bar height and thumbnail, plus `Min/MaxConstructionScale 1` and `RiseFoundationFraction 0.03`;
   - point both `GA_Build_<B>` and `BP_WorkArea_<B>` at it;
   - on `BP_WorkArea_<B>` set `bHideMeshOnBuildStart` and `bSpawnConstructionUnitOnPlacement` to true.
   - the construction scenery (fence, props, scaffolding, crane) comes automatically and sizes itself to the building's placeholder mesh, so a clean, correctly placed `SM_<B>_Placeholder` matters for it too.
   
   It needs the work area's merged placeholder mesh (`SM_<B>_Placeholder` in the building's `Meshes/` folder, never `_Ghost`, one material slot, positioned to match the spawned building), because the site rises that mesh. **Plan for it in Blender:** keep the placeholder as a **hidden object `SM_<B>_Placeholder` in the `.blend`** (every building, the user's rule 2026-12-19; recipe in doc §3.4), one merged mesh whose pivot and placement match the finished building, and export it from that object. Rebuild it whenever the body or a part changes. `check_names.py` fails without it.
   - ⚠ **Ghost position rule (doc §6.7 step 4):** `BP_WorkArea_<B>.Mesh` location = `(L.y, −L.x, 0)` with `L` = the body ISM location in `BP_<B>`. **Whenever the body ISM moves (by us or by the user in the editor), set this again in the same step.** A stale value shows nothing wrong until 100 %, when the building jumps away from the site (SD 2026-12-16: 1.25 m). Audit = read both locations and compare; test = `slomo 0.1` at ~90 % in PIE.

## USA building roster (2026-12-18)
Short codes agreed 2026-12-18 (faction + building letters, doc §0.2). Size class drives the scale guide (doc §2.1) and the site layout (`construction-site` skill).
| Building | Short | Role (Zero Hour counterpart) | Size class | Status 2026-12-18 |
|---|---|---|---|---|
| `USBaseHeadquarters` | `USBHQ` | HQ, builds dozers (Command Center; renamed from `USCommandCenter` / `USCC` 2026-12-18) | big | done (full flow + site) |
| `USSupplyDepot` | `USSD` | supply drop-off (Supply Center) | big, low | done (full flow + site); door/crane anims parked |
| `USBarracks` | `USBK` | trains infantry (Barracks) | big | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USArmorFactory` | `USARF` | builds vehicles/tanks; door ≈ 3–3.2 m (War Factory; renamed from `USWarFactory` 2026-12-18 to avoid the C&C name) | big | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USPowerPlant` | `USPP` | base power (Cold Fusion Reactor) | medium | done 2026-12-19 (full flow + site with crane); 2 fans + vent spin parked (step 11, needs the fork's multi-slot/spin change); FX sockets ready for Niagara; `Origin\` deleted |
| `USTacticalWarfareCenter` | `USTWC` | late-game battle plans / upgrades (Strategy Center) | big | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USInfantryBunker` | `USIB` | garrisonable infantry defense (bunker) | small | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USM1AntiTank` | `USAT` | anti-tank defense, M1 57 mm gun emplacement | small | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USM45Maxson` | `USAA` | anti-air defense, M45 quad .50 cal mount (Patriot) | small | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USNavalShipyard` | `USNS` | builds ships (no Zero Hour counterpart; added 2026-12-19) | big, shoreline | Tripo `Origin\` + tag + button-only GA + thumbnail |
| `USWarOperationsCenter` | `USWOC` | buys reinforcements = Allies' "General's powers" (the user's own idea; added 2026-12-19) | big | Tripo `Origin\` + tag + button-only GA + thumbnail |
- **D7 build menu order (the user's Zero Hour-style order, 2026-12-18, extended 2026-12-19):** `DefaultAbilities` slots 0–10 = Power Plant, Supply Depot, Barracks, Infantry Bunker, M1 Anti-Tank, M45 Maxson, Armor Factory, Naval Shipyard, Tactical Warfare Center, War Operations Center, Base Headquarters (slots 11–13 None). Production buildings sit together, and so do the two "special" ones. Keep this order when a building's GA changes; a new building is placed where the user says.
- **Button-only GA** (all buildings not yet through the pipeline): `GA_Build_<B>` with parent `/Script/RTSUnitTemplate.GameplayAbilityBase`, only `AbilityIcon` = `T_<B>_Thumbnail`, an EventGraph comment saying so. The D7 shows the thumbnail; clicking does nothing. In the pipeline, re-parent it to `BP_BuildBuildingBase_C` (`BlueprintTools.set_parent`) and fill it in (doc §6.7 step 6); its D7 slot stays.
- The defense codes name the **role** (`USAT`, `USAA`), not the weapon model, so `SM_USAT_Body` reads clearly. Base names keep the weapon (`BP_USM1AntiTank`).
- Tripo names its textures generically (`industrial_factory_3d_model_basecolor.jpg` is the Barracks, `artillery_bunker_…` the M1 AT, `military_turret_…` the M45, `industrial_warehouse_…` the Naval Shipyard, `military_radio_station_…` the War Operations Center). Rename them on copy into `Textures\` (doc §4.1); never trust the Tripo name for which building it is.
- Defenses (bunker, AT, AA) will need turret/weapon parts and garrison logic later: ask the user about moving parts (Routine step 1) before cutting them.
- **Tactical Warfare Center vs War Operations Center (the user's split, 2026-12-19, no overlap):** TWC = special upgrades only. WOC = reinforcements the player buys by clicking the building. Each one costs money and has a countdown. If the unit dies, the player buys it again; if it survives, the countdown starts again. Reinforcements come from the air (planes, artillery strikes) or the sea (large ships, aircraft carrier…), which Zero Hour doesn't have. Expect an antenna/radio mast as a moving part (ask first).
- **Naval Shipyard:** the first naval building. It needs a placement rule for the shoreline (half on land, half on water), which the template doesn't have yet, and naval units sized by eye like the others (scale standard). Check the template's placement code and the `rts-template` skill before planning it. Its construction site needs its own layout (`construction-site` skill).

## Paths
- Blender side (in the repo since 2026-12-16): `<Repo>\SourceArt\Factions\<Faction>\Buildings\<BuildingName>\` with the `.blend`, `Textures\` and `Origin\` (doc §0.1).
  - `Origin\` = the untouched Tripo download (`tripo_convert_<id>.fbx` + `.fbm\` textures), **committed as a backup since 2026-12-18** (the user removed `SourceArt/**/*.fbx` from `.gitignore`). Never edit it; the user may delete it once the `.blend` is done.
  - **FBX exports go into `<BuildingName>\Export\` only** (the one git-ignored place; an FBX next to the `.blend` would now show up for commit). Temporary: export, import, check, delete.
  Today: `USBaseHeadquarters\USBaseHeadquarters.blend` and `USSupplyDepot\USSupplyDepot.blend` (folders and files renamed 2026-12-16 to match the Unreal names).
  Since 2026-12-16 every name inside both `.blend` files (objects, mesh data, UCX boxes, materials, images, texture files) uses the faction short name `USBHQ` / `USSD` (doc §0.2); the HQ ghost object is `SM_USBaseHeadquarters_Placeholder` (+ `UCX_SM_USBaseHeadquarters_Placeholder_01..03`). Both pass `check_names.py`.
- **One name everywhere (doc §0.2).** Name things correctly in Blender from the first cut. Never plan to "fix names in Unreal after import": the `.blend`, the texture files and Unreal must use identical names, always with the faction short code (`USSD`, never `SD`). Before every export run the checker that lives next to this skill:
  `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b <B>.blend --python .claude\skills\building-pipeline\check_names.py -- <Short>` → must print `NAMES OK`. It is read-only and lists every object, mesh data, material, image, texture file or path that breaks the rule. Mesh data that doesn't match its object is fixed with one rename per mesh (`o.data.name = o.name`, via a temporary name first when names collide).
- **Python path pitfall:** in Blender on Windows, `os.path.basename('//Textures/x.png')` returns `''`, because `ntpath` reads the `//` as a network share. Use `bpy.path.basename` / `bpy.path.abspath` for `.blend`-relative paths. This cost one broken re-point on 2026-12-16.
- Blender can be scripted **without an open window** for checks and path fixes: `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b <file.blend> --python <script.py>` (`bpy.ops.wm.save_mainfile()` to save; delete the `.blend1` it leaves).
- Unreal side: `/Game/Factions/<Faction>/Buildings/<BuildingName>/`.

## Scale standard (2026-12-11)
- **Zero Hour game sizes (1 unit = 1 cm), approved by eye; real size was tried and rejected as too big:**
  - dozer ≈ 3.4 m
  - medium tank (Sherman) ≈ 3.0 m
  - heavy tank ≈ 4.0 m
  - soldier ≈ 1.45 m

  Buildings are sized around the units, Zero Hour style:
  - **The US Base Headquarters (≈ 7.8 × 7.4 × 7.5 m) is the approved reference building, as is.**
  - Main buildings: about 2–2.5 dozer lengths wide (≈ 7–8.5 m), up to about the Base Headquarters's height.
  - Smaller buildings: scale down from it by eye, by their role.
  - **US Supply Depot (approved 2026-12-15): ≈ 11.1 × 10.0 × 5.1 m**, door ≈ 3.3 × 2.7 m (the D7 fits with a small gap). Low buildings need a bigger footprint than the range above to read right; the eye test (routine 3a) decides.
  - **US Power Plant (approved 2026-12-19, medium): ≈ 6.5 × 6.35 × 5.64 m** (Tripo model × 650). Approved by eye at the first try.
- Doors fit the largest unit the building produces (Base Headquarters: the D7 dozer only; Armor Factory: its biggest tank, ≈ 3–3.2 m door).
- Details and the camera that goes with it: doc §2.1 "Scale standard".
- If a building "looks too big", check the camera first: on 2026-12-11 the old FOV 90° camera was the cause, not the building.

## Folded into the doc (2026-12-16)
The Supply Depot lessons now live in the doc, so read them there:
- relative texture paths, straightening to the door wall, typical cleanup → §1.1
- Two Sided instead of an inward shell, moving parented parts via `matrix_world` → §1.5
- convex-hull collision for skewed footprints, door lane depth → §3.2 Case C
- sockets for parts, the merged placeholder → §3.3–3.4
- import via MCP and its fix-ups, mesh replacement without reimport → §5
- the shared master `M_Building_Master_PBR`, sRGB off, Two Sided and the grey-while-compiling trap → §6.3
- template assets, tags, work area ghost formula, GA parent, D7 `DefaultAbilities` → §6.7
- static crane cable → §6.8
- tween API for later part animation → §6.9

Still only here: Base Headquarters doors (`SM_USBHQ_Door_L` / `_R`) are sliding panels parented to `SM_USBHQ_Body`, pivot at the bottom edge, meeting at X = −36.4. Open = slide ±(their width) along Blender X (actor ±Y in Unreal after BodyYaw +90). Closed positions are stored as the custom property `closed_loc`.


## Lessons log
- **2026-12-19 (later), FitBoxToBuilding + health bars (same branch):** the BoxCollision box now sizes itself (doc §6.7 table).
  - **A bigger box revealed a hidden template bug.** When a site finishes, `UnitStateProcessor` registers the orange obstacle for the new building without checking `CanManipulateNavMesh` (~2887; the landing path in `FinishLanding` is the same). With the old small, lifted box the orange hid inside the wall hole; with the fitted box it filled the whole floor of newly built buildings. Fixed by one guard at the top of `AUnitBase::Multicast_RegisterBuildingAsObstacle_Implementation` (plugin `.cpp`, Live Coding, tested OK).
  - The user saw "gaps" between walls and box. Measured in headless Blender (ground/middle/top bands): the box already touches each side's outermost point (±4 cm); the gaps are the shapes (HQ floors offset, SD 11.1 m at the ground vs ~7.5 m up top). The user accepted that ("the gaps are ok"). The measuring script idea: per Z band min/max + p1/p99 of the body verts, relative to the object origin.
  - Bars were 100 % of the longest box side: `BP_RTSHudDrawer` Building/ConstructionHealthBarSettings.Scale 1 → 0.8 (user: "fine for now").
  - Parked: bar centring on off-centre bodies (memory `parked-healthbar-centering`); the site bar still uses the Blueprint's old Box (memory `parked-site-bar-box`).
- **2026-12-19, navmesh rework (branch `bp-base-buildingbase-runtime-box-colliosion-navmesh-obstacle`, all three USA buildings):** the orange area around buildings is gone. Details are in doc §3.1, §3.2 Case A, §6.4, §6.6 and §6.7.
  - The orange was the template's `NavArea_Obstacle` box (`AUnitBase::Multicast_RegisterBuildingAsObstacle`), sized from the `BoxCollision` box + `NavObstaclePadding`. Recast also grows it by the agent radius. It is now off (`CanManipulateNavMesh` false).
  - The real trap: Mass/ISM mode sets the building ISMs to NoCollision at runtime, so UCX alone gives **no hole** at play (units walk through like ghosts). Hence the hidden `NavCollision` / `NavPart` copies.
  - Placed buildings looked fine before only because the editor bake had cut their holes. Runtime-built ones had none. Now the editor bake ignores buildings (ISM nav flag off) and every building cuts its hole at BeginPlay, so placed and built are the same. In the editor, `show Navigation` shows no holes; that is expected.
  - A NavModifier measures its bounds once, when it registers. An SCS one measured before the construction script had set the mesh. Diagnosed by nudging the building 1 cm in PIE: the hole appeared. Fix: add the modifier at BeginPlay, after the copies.
  - Doors only blocked on placed buildings (editor bake). On runtime ones only the body was copied, so the part copies were added.
  - Parked: the hole lingers a few seconds after destruction (memory `parked-nav-hole-delay`).
  - Not yet testable: units spawning inside a building with closed doors (no unit production yet). Door animation must handle the door's `NavPart` copy (doc §3.2 Case A).
- **2026-12-19, US Power Plant (third building, one session, no doors; spin parked):**
  - **Placeholder in the `.blend` for every building (the user's rule).** I had made the merged placeholder only as a temporary copy for the export; after `Export\` was cleaned it existed only in Unreal, and the user noticed it missing from the `.blend` (the HQ and SD have it). It is now rebuilt as a hidden `SM_USPowerPlant_Placeholder` object, the recipe is in doc §3.4, and `check_names.py` fails if a building `.blend` has a body but no placeholder.
  - A new `BP_WorkArea_<B>` child came out with its `Mesh` **WorldStatic**: read `BodyInstance` back and fix it as a whole struct (doc §6.7 step 4).
  - Crane "a bit higher than the building" = `CraneHeightFactor` 1.15 (the arm sits at height × factor). Checked with a `TMP_` building + scenery preview before PIE (doc §6.7 step 5).
  - Blender tricks that worked, now in the doc (§1.3, §1.4, Pitfalls): circle fit on the painted texture for flat fans; copy the disc and push the body's disc 3 mm instead of a Boolean; `mesh.validate()` after filling a hole; `view_layer.update()` before reading `matrix_world`; `look` helper meshes in cm scenes.
  - Clean-up after the play-test: `Export\`, `.blend1` and `Origin\` deleted (the user's call; `Origin\` was committed, so history keeps it). Check the placeholder and `Textures\` first.
- **2026-12-19, FBX-reserved letters (US Power Plant):** Unreal's FBX importer skips every object whose name **contains** `UCX`/`UBX`/`USP`/`UCP`/`MCDCX` (treated as collision; `FbxFactory.cpp` ~140). `SM_USPP_*` and `SM_USPowerPlant_*` imported **nothing** ("Import failed." with no reason). It took a bisect to find: a cube imported, the identical fan mesh failed when named `SM_USPP_…` and passed as `TMP_…`. **The user's decision: keep the real names everywhere** and export with temporary safe node names (`USP` → `US_P`), then rename the meshes back after import (doc §0.2 ⚠, §4.2 step 4). `check_names.py` prints `NAMES NOTE fbx-reserved` for such names. Of the USA roster only the Power Plant is affected; check new short codes and base names (any faction, units too) for these letters before adopting them.
- **2026-12-16, flicker / jump at 100 % (both buildings):**
  - Blink on both buildings = a template hand-off gap (site destroyed before the building draws), fixed in the plugin; details in the `construction-site` skill. The user first suspected the renames; they were innocent (runtime code, assets unchanged).
  - Remaining jump on the SD only = stale ghost: the body was moved after the work area was made, the ghost wasn't. Fixed by `(L.y, −L.x, 0)`. Now a rule in doc §6.7 and step 8 above.
  - `slomo 0.1` in the PIE console made both problems easy to tell apart by eye (A: disappears = gap; jumps = position mismatch). MCP has no console-command tool, so the user types it.
  - To see when a value changed in a committed `.uasset` (LFS): `git show <rev>:<path> | git lfs smudge > file`, then search the bytes for the double (`BitConverter.ToDouble`).
- **2026-12-15/16, US Supply Depot (first building through the whole pipeline in one session):**
  - Everything worked in one pass except the size: picked as a number, rejected by eye after the full Unreal setup → the size-approval step (§2.1a) now comes before pivots/collision/sockets.
  - The user worked in the open Blueprint at the same time (moved body/door/boom); values computed from earlier reads were wrong once. Re-read first.
  - The crane cable took four rounds (diagonal, invisible, gap); the recipe in §6.8 gets it right the first time.
  - Older placed copies in the level kept old values and caused false "still broken" reports. Use a fresh copy, and tell the user to replace older ones.
  - The user wants the pipeline to get faster from building to building: after each building, fold new lessons into the doc (not only here) and keep the Fast-path checklist current.
- **2026-12-13, texture/triangle standard (US Base Headquarters):**
  - 2K vs 4K: Max Texture Size 2048 ↔ 0 switched live via `ObjectTools.set_properties`; it applies at once (the texture editor shows "Displayed 2048"). The user saw no difference in PIE, even at closest zoom.
  - Decimate test in a copy `.blend`: Planar barely reduces Tripo meshes (noisy surfaces); Collapse to 100K/70K stretched the texture and made the shading wavy. Only the original looked right.
  - `NaniteStats` in PIE: the whole frame draws ~125K triangles at closest zoom and ~93K zoomed out.
  - `StaticMeshTools.get_triangle_count` on Nanite meshes returns the fallback count (HQ ~39K total), not the source (~205K). Use Blender for the real count.
  - The user's eyes are the final judge, but only at the game camera in PIE. Tripo and Blender close-ups mislead in both directions.

## Open issue: projectiles and air units hitting buildings (solve when artillery / air units exist)
Investigated 2026-12-06, deliberately postponed by the user until it can be tested with real artillery, missiles and air units. **Blender needs nothing for this:** keep the current rule (ground-level UCX boxes only, no roof boxes). Roof collision would not help and would break clicks.
- **How hits work:** template projectiles never touch mesh collision.
  - Mass projectiles (`MassProjectileImpactProcessor`) test 2D distance against the target's capsule, or its box tagged `BoxCollision` (`FMassAgentCharacteristicsFragment::GetRadiusInDirection`, measured from the actor center). Height is ignored for ground targets.
  - Actor projectiles (`AProjectile`) overlap the Pawn channel, which means the capsule.
  - The explosion is placed by `FCollisionUtils::ComputeImpactSurfaceXY` on the box (or capsule) edge facing the shooter. Its height is the shooter's Z for a ground shooter, or the target's center Z for a flying one. **Never on the roof.**
- **The problem:**
  - With the current BoxCollision box (a 64 cm cube lifted to (−261, −10.5, 268)) or the capsule (r 164.5), hits register and explode **about 2–3 m inside** the Base Headquarters's walls (≈ 7.8 × 7.3 m). The walls hide the explosion.
  - The body also sits about 1.24 m off the actor center, toward the door side.
- **Why the obvious fix failed in 2026-12-06** (tried and reverted): the BoxCollision box had three jobs:
  - the navmesh obstacle hole (`AUnitBase::Multicast_RegisterBuildingAsObstacle`);
  - hover/click picking (`MassActorBindingComponent` hover shapes);
  - the projectile footprint.
  Sizing it to the walls made a big no-walk zone, blocked the doors, and caught clicks far from the building. The user's small, lifted box was a workaround for the first two jobs.
- **Update 2026-12-19:** the navmesh job is gone. The template obstacle is off, and the hole now comes from the real walls (doc §3.1). So the box can be fitted to the building without touching paths or doors. Still check what a wall-sized box does to hover/click, Mass separation (`bUseBoxShapeForSeparation`, default on: units near the doors may be pushed), the health-bar width and the placement footprint. That is the planned `FitBoxToBuilding` step (construction script, box from the mesh bounds). With it, the `ImpactBox` below may only be needed for roof hits.
- **Done 2026-12-19:** `FitBoxToBuilding` is live. Hover, red ghost and doors were checked by the user in PIE, and all were fine. So ground shots should now explode on the wall line (`ComputeImpactSurfaceXY` uses the box transform). Still open for the artillery/air test:
  - roof hits (`ImpactBox` or `VisualTopOffset`);
  - the Mass hit test `GetRadiusInDirection` measures from the **actor centre** and ignores the box offset, so the HQ (~1.4 m) and SD (~1.2 m) register hits slightly skewed.
- **What the template author does (2026-12-06):** in Silvan's sample building (`BP_BuildingBase_Singularian_Antimatter`), the `Box` tagged `BoxCollision` **wraps the whole building**. So the template expects that box to be the full footprint, which makes projectiles hit the walls. It works for him because units don't drive into his buildings. Ours have doors, hence the user's small, lifted box. The user plans to ask Silvan how he handles BoxCollision on a building with doors that units drive through. Check for his answer before building the `ImpactBox` fix.
- **Planned fix (plugin, opt-in):** a second box with its own tag (e.g. `ImpactBox`), used only for:
  - the projectile hit test and impact position;
  - roof-height impacts for top-down hits (artillery arcs, bombers, missiles), using `VisualTopOffset`;
  - probably also our ghost placement footprint, which currently measures buildings with the small BoxCollision box.
  Buildings without it keep today's behavior. It's a header change, so the user does a full build.
- **Must cover:** projectiles (Mass and actor) **and air units**, including a missile that is itself an air unit (e.g. a kamikaze or flying unit that strikes a building). Test that each one explodes on the wall or roof, never inside.
