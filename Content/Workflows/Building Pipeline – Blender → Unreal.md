# Building Pipeline – Blender → Unreal (RTS Unit Template, ISM mode)

> **Purpose:** A proven, step-by-step workflow for taking a single, merged building model (e.g. a downloaded/generated FBX/GLB) and turning it into a fully set-up, animation-ready RTS building Blueprint in Unreal, using the RTSUnitTemplate plugin's **instanced (ISM) mode**.
>
> **Read first:** `Content\Workflows\Template Preffix.md` (project context) and the plugin wiki in `Plugins\RTSRPGUn5ea1cf63ca70V9\Source\Wiki\` (one file per wiki tab and C++ Reference chapter).
>
> **Tools used by the AI:** the Blender MCP (`execute_blender_code`, `look`) and the Unreal MCP (`ProgrammaticToolset.execute_tool_script`, ObjectTools, ActorTools, BlueprintTools, StaticMeshTools, MaterialTools, MaterialInstanceTools, AssetTools, SceneTools, EditorAppToolset).
>
> **Overview of the steps**
> | Step | Where | Who |
> |---|---|---|
> | 0 – Conventions + Tripo recipe and budget (§0.4) + damage-state rules (§0.5) | Tripo | **user generates**, AI checks |
> | 1 – Segmentation (per the user's demands) | Blender | AI |
> | 2 – Make it export-ready: scale, **size approval by eye in Unreal (§2.1a)**, pivots, hierarchy | Blender + Unreal | AI, **user approves the size** |
> | 3 – Collision boxes & sockets | Blender | AI |
> | 4 – Export FBX + Textures folder | Blender | AI |
> | 5 – Import via MCP (§5) | Unreal | AI |
> | 6 – Wire it up: materials, Blueprint, Nanite, template assets + full dozer flow (§6.7), static extras such as a crane cable (§6.8), verification | Unreal | AI, **user play-tests** |
>
> **Ask the user before starting each building:** which parts move and how, whether the building has doors that let units in/out (and which unit is the biggest to pass), whether it has a flag/cloth, and which construction scenery suits it (crane or not, prop types).

## Fast path: one building, start to finish (checklist)
Learned on the US Base Headquarters (2026-12-04 → 12-13), the US Supply Depot (2026-12-15, one long session) and the US Power Plant (2026-12-19, one session, no doors). Tick these in order; each line points to the details.

**Blender**
1. Gate check: Tripo recipe, 4 PBR maps at 4K, ~200K tris, texture paths relative (§1.1, §4.1).
2. Cleanup + straighten to the front (door) wall + segmentation agreed with the user (§1.1–1.7).
3. First scale to cm (§2.1) → **size approval by eye in Unreal (§2.1a)** → apply the approved scale. *Never skip: the SD had to be redone after the full Unreal setup.*
4. Pivots, hierarchy, pivot table (§2.2–2.3).
5. Collision: ground-level boxes, or convex hulls for skewed Tripo footprints (§3.2 Case C); door lane only as deep as the unit needs.
6. Sockets (§3.3) — sockets for parts (e.g. `SOCKET_CableTop`) go on the part.
6a. **Names check** (§0.2, "one name everywhere"): run `.claude\skills\building-pipeline\check_names.py -- <Short>` headless on the `.blend`. It must print `NAMES OK` before any export.
6b. **Merged placeholder object** `SM_<B>_Placeholder` built and kept hidden **in the `.blend`** (§3.4; every building has one, the name check fails without it).
7. Export `SM_<B>.fbx` + `SM_<B>_Placeholder.fbx` (from that object) into `<B>\Export\` (§4, §6.7), backups first. If the name check printed `NAMES NOTE fbx-reserved` (a name contains `USP`/`UCX`/`UBX`/`UCP`), export with temporary safe names (§4.2 step 4), or Unreal imports nothing.

**Unreal (all via MCP)**
8. Import + fix-ups: names, missing Metallic map, socket roll, placeholder material (§5).
9. Textures 2048 + sRGB off on Roughness/Metallic; MIs of the shared master; Two Sided if the shell is hollow behind a door; Nanite (§6.2, §6.3, §6.5).
10. Building Blueprint in ISM mode (§6.4): every ISM with Can Ever Affect Navigation off, `CanManipulateNavMesh` false, the user unticks the `Box`'s Can Ever Affect Navigation, `bFitBoxToBuilding` true. The navmesh hole and the box size then come from `BP_BuildingBase` on their own (§3.1, §6.7 table).
11. Template assets + tags + dozer ability → full flow: ghost, placement with rotation, construction site with scenery (§6.7). Ghost = `(L.y, −L.x, 0)`, re-set whenever the body moves; hand-off test with `slomo 0.1` (no blink, no jump).
12. Static extras such as a crane cable (§6.8).
13. Preview capture (§6.6), Build Paths + save the map, user play-test in PIE with `show Navigation` (hole, no orange, placed = newly built), report (§6.9).
14. Lessons into this doc / the skills, commit message for the user.

**Habits that saved time**
- **Re-read Blueprint values right before computing anything from them.** The user tweaks things by hand in the open editor (the SD body, door and boom were moved by (−68.9, +103.8) mid-session; positions computed from older values were wrong).
- **Body ISM moved → move the work area ghost in the same step** (§6.7 step 4, formula `(L.y, −L.x, 0)`). The SD move above updated the parts but not `BP_WorkArea_USSupplyDepot.Mesh`; ghost and building then stood 1.25 m apart, and at 100 % the building visibly jumped (found 2026-12-16). Check it with the ghost-match test in §6.7 step 8.
- **Placed copies keep old component values** after Blueprint edits (and a newly added component gets plain defaults on them). Always check on a freshly placed copy, and tell the user to replace older copies in the level.
- Save each asset right after the MCP change, and confirm with the file time on disk.
- Small, isolated steps; the user tests each before the next.

---

# STEP 0 – Conventions

## 0.1 Folder layout
- **Blender / source side (in the repo since 2026-12-16):** `<Repo>\SourceArt\Factions\<Faction>\Buildings\<BuildingName>\`
  - `<BuildingName>.blend` – the working file, **the master copy of the building** (damage versions and every later fix start here). It also holds a hidden copy of the original Tripo model and the merged placeholder.
  - `Textures\` – **every** texture the `.blend` uses (original + newly generated), linked with relative paths.
  - `Origin\` – the original Tripo download as it came (`tripo_convert_<id>.fbx` + its `.fbm\` texture folder). **Committed as a backup (since 2026-12-18)**, so the exact source model is never lost, even if Tripo changes or removes it. Never edit it; copy its textures into `Textures\` with the right names (§4.1). Once the `.blend` is done the user may delete the folder (LFS keeps the committed copy in history).
  - `.blend`, `Textures\` and `Origin\` are committed. `.blend` goes through Git LFS; commit it at milestones (building done, damage version done), not after every save, because LFS keeps every pushed version.
  - `Export\` – **temporary, deleted after the Unreal check**. Git ignores only `SourceArt/**/Export/`; FBX files anywhere else in `SourceArt` are no longer ignored (since 2026-12-18), so **every export goes here**: `SM_<BuildingName>.fbx`, `SM_<B>_Placeholder.fbx`, `SM_<B>_SizeTest.fbx`, `SM_<BuildingName>_backup_<what>.fbx` (a copy of the previous export, made before every re-export). `.blend1` files are ignored too.
  - `SourceArt` is outside `Content`, so Unreal never sees it.
- **Unreal side:** `/Game/Factions/<Faction>/Buildings/<B>/` (`<B>` = PascalCase name, e.g. `USSupplyDepot`, see §0.2). The full set, made by the AI via MCP (§6.4, §6.7):
  - `BP_<B>` – the building Blueprint (child of `/Game/Bases/BP_BuildingBase`)
  - `BP_WorkArea_<B>` (child of `BP_WorkAreaBase`) – placement ghost + build settings
  - `BP_Construction_<B>` (child of `BP_ConstructionUnitBase`) – the construction site
  - `GA_Build_<B>` (child of `BP_BuildBuildingBase`) – the dozer's build ability
  - `GE_<B>_Defaults` – attribute defaults (copy of the Base Headquarters's)
  - `T_<B>_Thumbnail` – icon for the ability, the building and the site
  - `Meshes/` – imported static meshes, `SM_<B>_Placeholder`, material instances, textures
- All USA buildings use this naming since 2026-12-16 (`USBaseHeadquarters`, `USSupplyDepot`, `USBarracks`, `USArmorFactory`; added 2026-12-18: `USPowerPlant`, `USTacticalWarfareCenter`, `USInfantryBunker`, `USM1AntiTank`, `USM45Maxson`). Short codes: `USBHQ`, `USSD`, `USBK`, `USARF`, `USPP`, `USTWC`, `USIB`, `USAT`, `USAA` (roster in the `building-pipeline` skill). The Base Headquarters's meshes lost their import numbers (`SM_USBHQ_Body`, not `SM_CC_Body_001`). Since 2026-12-16 the short name carries the faction (`USBHQ`, `USSD`), so a Russian Base Headquarters (`RUBHQ`) never clashes with ours.

## 0.2 Naming
**One name everywhere (rule since 2026-12-16).** A thing has the same name in every place it exists: the Blender object, its mesh data, its material, its image, the texture file on disk, the FBX and the Unreal asset. The faction is always part of it (`<Short>` = `USSD`, never `SD`), so no two factions can ever clash. This applies to every `.blend` from the start, not as a clean-up at the end. The project goal is one unique pattern for every asset type (buildings, infantry, tanks, air units, ships, subs); today it is written down for buildings and scenery kits only.

| Thing | Pattern | Example |
|---|---|---|
| `.blend` file + folder | `SourceArt\Factions\<Faction>\Buildings\<B>\<B>.blend` | `...\USSupplyDepot\USSupplyDepot.blend` |
| Main body mesh | `SM_<Short>_Body` | `SM_XX_Body` |
| Moving parts | `SM_<Short>_<Part>[_N]` | `SM_XX_Door_L`, `SM_XX_Wheel_1`, `SM_XX_Dish` |
| Collision | `UCX_SM_<Short>_Body_NN` (a part's own: `UCX_SM_<Short>_<Part>_NN`) | `UCX_SM_XX_Body_01` |
| Merged placeholder (work area) | `SM_<B>_Placeholder` + `UCX_SM_<B>_Placeholder_NN` | `SM_USSupplyDepot_Placeholder` |
| Hidden source backup (never exported) | `<Short>_Original_Backup` | `USSD_Original_Backup` |
| Sockets | `SOCKET_<Name>` (empty) | `SOCKET_VehicleSpawn`, `SOCKET_VehicleExit` |
| Mesh data (inside each object) | same as its object, no `.001` | object `SM_XX_Door_L` → mesh `SM_XX_Door_L` |
| Materials | `M_<Short>_<Name>` | `M_XX_Main` |
| Textures (Blender image **and** file on disk) | `T_<Short>_<Name>_<Map>`; file `//Textures/T_<Short>_<Name>_<Map>.<ext>` (relative path) | `T_XX_Main_BaseColor` / `Textures\T_XX_Main_BaseColor.jpg` |
| BP ISM components | `ISM_<Part>` | `ISM_Door_L` |
| Asset base name (since 2026-12-15) | PascalCase, faction prefix, no underscores; `_` only separates parts | `USSupplyDepot` → `BP_USSupplyDepot`, `GA_Build_USSupplyDepot`, `GE_USSupplyDepot_Defaults`, `T_USSupplyDepot_Thumbnail` |
| Short name (mesh/material/texture prefix, since 2026-12-16) | faction code + 2–3 letters of the building, **always with the faction** so names never clash between factions | `USBHQ`, `USSD` → `SM_USSD_Body`, `M_USSD_Main`, `T_USBHQ_Main_BaseColor`; later `RUBHQ`, `GEBHQ`, `JPBHQ`, `GBBHQ` |
| Unit type tag | `Unit.Type.Building.<B>` (in `Config/Tags/Allies.ini`) | `Unit.Type.Building.USSupplyDepot` |

**⚠ FBX-reserved letters (found 2026-12-19, US Power Plant).** Unreal's FBX importer skips every object whose name **contains** `UCX`, `UBX`, `USP`, `UCP` or `MCDCX` anywhere (not only as a prefix): it treats it as a collision shape (`FbxFactory.cpp` ~140, `FbxStaticMeshImport.cpp` ~2709). A name like `SM_USPP_Body` or `SM_USPowerPlant_Placeholder` then imports **nothing**: "FBXImport: Error: Import failed." with no reason, and the MCP tool says "produced no assets". Any `US` + `P…` name hits it (`USP`), and so would e.g. a code ending in `UC` + `P…`. **Decision (the user, 2026-12-19): keep the names.** Blender, Unreal and the texture files keep the real names. Only the temporary FBX gets safe node names (§4.2 step 4), and the meshes are renamed back after import (the usual §5.1 rename). `check_names.py` flags such names with a `NAMES NOTE fbx-reserved` line. When choosing a new short code or base name, prefer one without these letters.

## 0.3 Axis facts (memorize)
- Blender is Z-up, right-handed. **Front of the building faces Blender −Y.**
- Unreal FBX import flips Y: **Blender (x, y, z) → Unreal (x, −y, z)**. So the building front faces **+Y in Unreal mesh space**.
- Rotations also flip handedness. Convert a Blender world matrix `R` to Unreal with `R_ue = S·R·S` where `S = diag(1,−1,1)`, then extract the rotator (Yaw = atan2(X.y, X.x), Pitch = atan2(X.z, |X.xy|), Roll per `FMatrix::Rotator`).
- The RTS camera default is `SpringArmRotator = (-50, 0, 0)` → camera looks toward **+X**. To make the building's front face the camera, rotate the body **yaw +90°** in the Blueprint (front +Y → −X). Check `CameraBase.h` if this ever changes.

## 0.4 Building standard: Tripo recipe and budget (locked 2026-12-13, proven by tests)
Design target: 8 armies, 5 factions, 15–17 unique buildings per faction (~85 in total), 20–25 active buildings per army. The standard below was proven on the US Base Headquarters (2026-12-13). Use it unchanged for every building, so no segmentation or damage work is ever done twice.

### Tripo generation recipe (the same for every building)
| Setting | Value |
|---|---|
| Mode | HD Model |
| AI model | H3.1 "Refined & Reliable" |
| Texture | **4K** (kept as the master; capped to 2K in Unreal, see below) |
| PBR | **ON**: BaseColor, Normal, Roughness, Metallic |
| Topology | **Triangle** |
| Polycount | **200K** |

### Rules
1. **Triangle count is decided once, in Tripo. Never decimate a Tripo model afterwards** (no Decimate, Remesh or Voxel on a Tripo mesh, its damage states, or the shell behind doors). A Tripo mesh and its texture are a baked pair: removing vertices stretches the texture ("stretched, pixelated, incomplete") and shifts colors. If a building ever needs fewer triangles, regenerate it in Tripo with a lower polycount. Tripo then bakes the texture onto the lighter mesh.
2. **Cutting, separating, deleting and pushing geometry are fine.** These don't rebuild triangles, so the UVs stay valid. Segmentation (STEP 1) and damage states rely on them.
3. **Unreal: Maximum Texture Size = 2048** on every building texture (§6.2). The 4K source stays inside the asset, so setting it back to 0 restores 4K at any time (e.g. a future "Ultra" texture option or close-up campaign cameras).
4. **Nanite on** for all rigid parts, **off** for WPO cloth/flags (§6.5).
5. Check that the generation has **all PBR maps**. A Tripo export with only BaseColor + Normal looks flat and washed out. PBR is what makes metal, glass and concrete react correctly to the game's sun, shadows and explosions.
6. Tripo's quoted triangle count can differ from Blender's (a "73K" export measured 83.8K). Trust the Blender count.
7. Collision: simple UCX boxes (STEP 3).

### Why: test results on the US Base Headquarters (2026-12-13)
| Test | Result |
|---|---|
| **2K vs 4K** (Max Texture Size 2048 vs 0, PIE, closest and default zoom) | No visible difference, even at closest zoom. Math: at our camera (FOV 40, arm 4000–7500) a 1440p screen shows ~88 px/m at closest zoom; 2K gives ~88 texels/m on the HQ, so 2K already matches the screen 1:1. |
| **Decimation** (same file, copies side by side) | Planar / Limited Dissolve barely works on Tripo meshes (179K → 165K at 1°, 138K at 5°), because Tripo's walls are slightly noisy, not flat. Collapse to 100K / 70K kept the silhouette but stretched the texture, made the shading wavy and looked incomplete close up. Only the original looked right. |
| **NaniteStats in PIE** (`NaniteStats` console command, Total row) | Whole frame, not just the HQ: **~125K triangles at closest zoom, ~93K at max zoom-out.** Nanite draws by screen size, so the 200K in the file is never drawn in full, and the whole screen stays bounded by its pixels however many buildings exist. |
| **Blender count of the HQ** | 204.6K in total: body 179K, dish 10K, doors 10K, 4 wheels 4.6K, flag 1K. Unreal's `get_triangle_count` on a Nanite mesh returns only the **fallback** mesh (~39K for the HQ), not the source. |

### What each budget costs
| Who pays | Triangles (with Nanite) | Texture size | Number of buildings on the map |
|---|---|---|---|
| GPU time | Bounded by screen pixels | Small | Some (shadows, lighting) |
| VRAM | A fixed Nanite streaming pool | **Main consumer**, but streaming loads only the mips on screen | No: copies share textures |
| CPU | None | None | **Yes**: actors, AI, GAS, replication |
| Disk | ~14 bytes/triangle (~3 MB per 200K version) | ~11–13 MB per building at 2K (~43–53 MB at 4K) | — |

## 0.5 Damage states (Pristine / Damaged / Heavily / Rubble): fixed rules
**Names (industry standard, agreed 2026-12-17):** Pristine → Damaged → Heavily → Rubble. Pristine, Damaged and Heavily are the living building, swapped at health thresholds. Rubble is what stays after it dies. Vehicles use the same names, with **Wreck** in place of Rubble.

| State | Mesh names (US Base Headquarters as the example) | Blender collection | Unreal folder |
|---|---|---|---|
| Pristine | no suffix: `SM_USBHQ_Body`, `SM_USBHQ_Dish`, … (the normal meshes) | `USBHQ_Pristine` | `Meshes/` |
| Damaged | `SM_USBHQ_Body_Damaged`, … (only parts that change) | `USBHQ_Damaged` | `Meshes/Damage/` |
| Heavily | `SM_USBHQ_Body_Heavily`, `SM_USBHQ_Dish_Heavily`, … | `USBHQ_Heavily` | `Meshes/Damage/` |
| Rubble | `SM_USBaseHeadquarters_Rubble`: one merged mesh. It stands for the whole building, so it takes the full base name, like the placeholder | `USBHQ_Rubble` | `Meshes/Damage/` |

- **One `.blend` holds every state**, like it holds the placeholder: one collection per state (table above). Each state is exported on its own.
- Only parts that visibly change get a damaged mesh. Unchanged parts (doors, wheels, flag) are reused, hidden or knocked off by the Blueprint.
- Collision: Damaged and Heavily reuse the Pristine UCX. Rubble gets its own simple UCX, or none.
- Fire, smoke and spark points are sockets on the damaged meshes, made as empties: `SOCKET_FX_Fire_01`, `SOCKET_FX_Smoke_01`, `SOCKET_FX_Sparks_01`, … Heavily gets more and bigger ones.
- **Shared damage assets** (all factions, all buildings):
  - Unreal: `/Game/Assets/BuildingDamage/` with `Materials/` (`M_BuildingDamage_*`, `MI_BuildingDamage_*`, tileable `T_BuildingDamage_*`), `Decals/` (`DM_*`) and `FX/` (`NS_Building_*`). Git tracks it through the `!Content/Assets/BuildingDamage/` line in `.gitignore` (the rest of `Content/Assets` is ignored).
  - Blender: `SourceArt\Shared\BuildingDamage\Textures\`, linked from building `.blend` files by a relative path (`//../../../../Shared/BuildingDamage/Textures/...`).
- **Never generated in Tripo.** Tripo makes only the Pristine building. A new Tripo generation means a new shape, new UVs and a new texture set, and all segmentation work would be lost.
- Made in Blender as a chain: **Pristine → copy → Damaged → copy → Heavily → copy → Rubble**, so damage builds up. Each copy keeps every part's name (plus its state suffix), pivot, socket and the **same UVs**.
- Finish the Pristine version completely (segmentation, pivots, collision, sockets) before making any damage version, so every copy inherits it.
- Geometry tools: cut holes, break edges, push dents, delete or drop parts (e.g. the dish falls). Keep the silhouette recognizable. **Never use Decimate, Remesh or Voxel.**
- Surfaces: **no new textures per building.** Every damage state uses the Pristine texture set, plus:
  - a **shared tileable damage material set** (soot, scorch, rubble, charred wood, rusty metal), made once for all buildings of all factions, blended on top by a mask (vertex colors or a small grayscale mask);
  - new faces created by cuts (broken wall edges, insides of holes) get the shared rubble/concrete material through a **second material slot**;
  - decals in Unreal (cracks, burns, bullet holes), and later Niagara smoke and fire on Heavily and Rubble.
- Fallback only if the blend isn't good enough for a specific building: repaint BaseColor (and maybe Roughness) on the same UVs, stored at **2K**.

### 0.5a Death and Rubble (agreed 2026-12-17)
Health reaches 0 → Heavily becomes Rubble. Three layers: **effects** (always), **how the building leaves**, **Rubble** (always). Vanilla Zero Hour only hides the building at once behind the effects. We want better than that.

**Death sequence (target):**
1. Explosion, fireball, dust and smoke play. The template already has building death effects: `LayeredDeadVFX`, explosions starting near the ground, `rts.DeathVFX.*`; see the `upstream-update` skill.
2. The Heavily version is hidden at once and its **Chaos collapse** plays: about **10 big pieces** (walls, roof, chimney, dish, doors, flagpole, flag, wheels…), never hundreds of small chunks. Pieces stick until pushed hard enough, tip and fall, then settle.
3. The settled pieces sink into the ground under the smoke. **Rubble** (`SM_<B>_Rubble`) stays.
4. Later, the Rubble slowly sinks away (stays ~2 min, then sinks over ~5–10 s; tune by eye; the scorch decal fades with it). Placing a new building on it makes it sink away quickly (~1–2 s) before the construction site takes the spot.

**The collapse asset (`GC_<B>_Collapse`, in `Meshes/Damage/`):** made in **Unreal Fracture Mode**, with no Blender work. Hand-placed **planar cuts** split `SM_<Short>_Body_Heavily` along its real walls (about 6–10 pieces). The parts that are already separate (dish, doors, flag, wheels) are added as they are. Cut faces get `M_BuildingDamage_Cut`. Full base name, like Rubble, because it stands for the whole building.
- **Risk:** Tripo meshes are often open shells, and cut faces on an open shell can come out wrong or missing. **Test Fracture Mode on the Base Headquarters body before any damage work starts.** Blender fallback, only for a building whose cuts look bad: cut a *copy* of its finished Heavily body into the pieces. The four state meshes are never redone.

**Fallback: sink instead of collapse.** The whole Heavily building (body plus every part, as one unit) sinks into the ground inside dust and smoke, then Rubble. Used when:
- the building dies **off-screen or under fog of war** (no physics nobody sees; it may even swap straight to Rubble);
- the **Low** graphics setting;
- too many buildings collapse at the same moment: a cap on simultaneous Chaos collapses, set by the planned stress test, like the template's `UDeathVFXBudgetSubsystem` for death effects. With ~10 pieces per building, the cap should rarely matter.

At death, stop the part animations (door tweens, flag wind) before the collapse or sink. Buildings draw their parts in the template's ISM mode, so check how the template moves a building before choosing what to lower in the sink.

**Rubble rules:**
- Rubble is **its own actor**, spawned at death. The template removes the building actor after its `DespawnTime`.
- Rubble does **not** block units or navigation (no collision with units, no navmesh hole), and the building's navigation hole goes away at death as usual. Keep it low and flat so tanks crossing it look right.
- New buildings **may be placed on Rubble**: the placement check ignores it, and placing removes it (quick sink).
- Effect-only physics: the collapse runs on each player's machine only and isn't replicated. The server decides only the gameplay: dead, footprint free, navigation updated.

---

# STEP 1 – Segmentation (by the user's demands)

Goal: cut each part the user wants to animate in Unreal into its own object, leaving the rest as the body.

## 1.1 Inspect & prepare the source
0. **Gate check before any work:** the model was generated with the §0.4 Tripo recipe, has all four PBR maps at 4K, and Blender's triangle count is ~200K (and the model isn't decimated). If not, regenerate in Tripo now, not after segmentation.
1. Open/import the original model into a new `.blend`. Keep a hidden, non-exported backup copy (e.g. `<Short>_Original_Backup`).
2. Inspect: object count, face count, materials, texture paths, bounding box, rotation, and scale.
   - **Texture paths must be relative** (`//Textures/<file>`). Absolute paths broke when a folder was renamed and everything rendered pink. Check at the start of every Blender session:
     `[(i.name, i.filepath, os.path.exists(bpy.path.abspath(i.filepath))) for i in bpy.data.images]`
3. **Straighten the building.** If the model is slightly rotated, measure the angle of the **front (door) wall** (fit a line to the front-wall vertices or raycast) and rotate around Z so the front faces exactly −Y. Apply the rotation. Tripo buildings made from an angled image may not be rectangular at all (SD: front −11°, sides −7°, back +9°): straighten to the door wall and leave the others skewed; collision then uses hulls (§3.2 Case C).
   - Typical cleanup the user asks for: remove the ground pad, ramps and loose props baked into the model, seal the walls, give a poor interior floor its own material (§1.6). Flags only on important buildings (the user's choice).
4. Save.

## 1.2 Agree on the parts with the user
- List every part and how it moves:
  - **Sliding** (doors, gates, hatches)
  - **Spinning** (wheels, fans, radar, gears)
  - **Rotating/aiming** (dishes, turrets, cranes, antennas)
  - **Deforming** (flags, cloth) → separate mesh + its own material + vertex-color mask (§1.7)
- Clarify sub-parts: e.g. "the dish rotates **with** its mount, but the pole/stand stays with the building." Ask when in doubt.

## 1.3 Locate the geometry
- Use **BVH raycasting** (`mathutils.bvhtree.BVHTree`) from in front of the building to find surfaces. Vertex scans alone are too sparse on low-poly walls.
- For round parts (wheels, dishes), fit a **robust circle** to the rim vertices to find the true center and axis. Don't trust a first estimate.
- **Painted-on round parts** (Power Plant roof fans, 2026-12-19: the fan is only a dark disc in the texture, the mesh is flat): sample the BaseColor at each roof face's UV, keep the dark faces, and fit the circle to them. The centres came out 1.5 mm apart from a second fit.

## 1.4 Cut
- Select by region (bounding volume, connected islands, or material), then `Separate (P)`.
- If the part is not a separate island, use an **Exact Boolean** with a cutter box/cylinder (Difference on the body, Intersect on a duplicate for the part).
- **After booleans, fix the cap faces:**
  - New cap faces get material index 0 and **zero UVs**. Detect them by zero-area UVs.
  - Re-texture them by copying the material + UVs from the **nearest original face** (BVH nearest lookup).
- **Flat spinning parts without a Boolean (Power Plant fans, 2026-12-19):** copy the disc's faces into the part, then push the body's own disc ~3 mm down. There is no hole to fill and no cap to re-texture, and the spinning copy covers the body's disc.
- **Filling a hole left by a cut** (e.g. under a vent head): delete the faces that straddle the cut height first (they leave spikes), fill, triangulate, and give all fill faces one UV sample from the neighbouring surface (stretched UVs otherwise). Then run `mesh.validate()` on the body, which repairs invalid geometry left by the fill.
- Delete thin leftover "fins/seams" between parts (e.g. the strip between two doors).
- Delete tiny stray islands left on the body by the cuts.
- Name each part per §0.2.

## 1.5 Openings behind moving parts (doors/hatches)
- If something black or a back layer sits behind a door, **don't just delete it**: in Unreal, backface culling would make the building see-through.
- **Preferred (since 2026-12-15): no extra geometry.** Tripo makes only an outer shell; set **Two Sided** on the main material instance in Unreal (§6.3) and the inside shows like it does in Blender. Approved by the user on the Supply Depot.
- Old way (doubles the triangles, only if Two Sided isn't enough): duplicate the visible interior geometry, **flip its normals** (inward-facing shell), and keep it in the body. Don't decimate it (§0.4).
- **Moving parent parts in Blender:** move parented parts via `matrix_world` (world-space deltas), not `location`.
- Store a door's closed position as a custom property (e.g. `closed_loc`) before testing open positions.

## 1.6 Interior / detail upgrades (optional, on request)
- Poor interior surfaces (e.g. floor) can get a **procedural texture** baked to PNG (e.g. a garage concrete floor: base color + roughness), assigned as a **second material slot** on the body (`M_<Short>_<Name>`).
- Poly Haven may be unavailable; generate textures procedurally in Blender and save them into `Textures\`.

## 1.7 Flag / cloth (if the building has one)
1. Replace the baked/flat flag with a clean **subdivided plane** (e.g. 32×16 quads = 512) at the same place and size. Re-add the pole if the cleanup removed it.
2. UV it 0–1 and give it a crisp texture (generate a new PNG if the original is blurry): `T_<Short>_Flag_BaseColor.png`.
3. Give it **its own material**: `M_<Short>_Flag` (it becomes the two-sided wind material in Step 6).
4. Add a vertex color layer `FlagMask`:
   - **R = 0 at the pole → 1 at the free edge** (wave strength)
   - G = height (optional, for secondary motion)
5. Pivot at the pole edge (Step 2).

---

# STEP 2 – Make it export-ready: pivots, scale, hierarchy

## 2.1 Scale (prevents the "tiny parts" problem) ⚠ proven fix

**Symptom it prevents:** after importing into Unreal with **Bake Meshes OFF** (required so each part keeps its own pivot), the parts are so small they can't be seen.

**Cause:** downloaded/generated models usually come in **meters** and very small (e.g. the whole building ≈ 1 Blender unit wide). With Bake Meshes OFF, Unreal reads each part's vertices as they are, so **1 Blender meter becomes 1 Unreal cm** and everything ends up 100× too small (or worse, if the model itself is undersized).

**Fix (do it in Blender):**
1. Switch the scene to centimeters:
   - `unit_settings.system = 'METRIC'`
   - `unit_settings.scale_length = 0.01`
   - `unit_settings.length_unit = 'CENTIMETERS'`
2. Pick one uniform factor `S` that brings the building to the project's **approved in-game size** in cm, so it looks right at scale **1.0** in Unreal (see the scale standard below).
   - Target sizes come from the **scale standard** below: Zero Hour game sizes, with buildings wide and low around the units.
   - Example: a ~0.92-unit-wide model × `S = 840` → ≈ 7.8 m building.
   - Measure the body's `dimensions` before and after.
3. **Scale the mesh data, not the objects**, so every object keeps scale 1 and every pivot stays correct:
   - For every mesh in the hierarchy (body, parts, UCX boxes, plus the hidden backup), apply `mesh.transform(Matrix.Scale(S, 4))`, once per unique mesh datablock.
   - For every **child** object (parts, sockets, UCX), multiply its `location` by `S`, so each pivot moves out with its geometry. The body stays at (0, 0, 0).
   - For empties (sockets), multiply `empty_display_size` by `S` so they stay visible.
   - Don't use object scale + `Ctrl+A`; if you already did, make sure every object ends at scale 1.0 with origins still at the pivots.
4. Increase the viewport clip range so the big model is visible (`clip_start = 1`, `clip_end = 1e6`).
5. Put the building's **ground contact at Z = 0**, roughly centered on X/Y, body origin at (0, 0, 0).

**Scale standard (agreed 2026-12-11, replaces the old "0.7 of real life" rule):**
It was decided after a scale test on DesertMountains that compared our assets with a Zero Hour screenshot, and then tested unit by unit in PIE.

**Units use *Generals: Zero Hour* game sizes, approved by eye, not real-world sizes.** Zero Hour compresses vehicles: a main battle tank is about the size of the dozer, and class is shown by a step in size, not by real proportions. The same day we tried real size, and the user rejected both as "way too big":
- the D7 dozer at 4.1 m
- the Sherman at 4.0 m

Our existing units are the references (1 Unreal unit = 1 cm):

| Class | Approved example | Game size | Zero Hour equivalent |
|---|---|---|---|
| Soldier | Glados (Manny ×0.8) | ≈ 1.45 m tall | infantry |
| Dozer / worker | D7 dozer (`StaticMesh` ×3.5) | **≈ 3.4 m long** | dozer |
| **Medium / main tank** | **Sherman M4** (hull ×3.5) | **≈ 3.0 m long** (slightly smaller than the dozer, approved) | Battlemaster / Crusader |
| **Heavy tank** | Tiger, King Tiger, Pershing, IS-2 (to come) | **≈ 4.0 m long** (the Sherman tested at hull ×4.6 looked right for this class) | Overlord |
| Light vehicles (jeep, truck) | to come | smaller than or about the dozer; decide by eye | Humvee / supply truck |

- New units: size by class from this table, then confirm by eye in PIE next to the dozer.
- Infantry may later get a small readability boost (×1.1–1.2); decide that with real infantry gameplay.
- **Buildings are sized around the units, Zero Hour style.** **The US Base Headquarters is the approved reference building:** ≈ 7.8 × 7.4 × 7.5 m, about 2.3 dozer lengths wide. The user approved it as is with the new camera, so it needs no rework.
  - Main buildings (Base Headquarters, Armor Factory, Barracks…): footprint ≈ 2–2.5 dozer lengths (≈ 7–8.5 m). Height up to about the Base Headquarters's.
  - Smaller buildings (power plant, defenses): scale down from the Base Headquarters by eye, by their role.
  - **US Supply Depot (approved 2026-12-15): ≈ 11.1 × 10.0 × 5.1 m**, with a 3.3 × 2.7 m garage door (the D7 fits through with a small gap, so a supply truck will too). Exported first at ≈ 8 × 7 × 3.2 m (inside the footprint range above), it looked far too small next to the HQ, because it is low and flat. The user scaled it by eye to 1.4 (X/Y) × 1.6 (Z). **Footprint numbers alone don't predict how big a building reads from the RTS camera: low buildings need more footprint. Always do the size approval (§2.1a).**
  - If a building looks too big from the RTS camera, check the camera view first; that, not the building's size, was the cause on 2026-12-11.
- **Doors fit the largest unit the building produces, and nothing more:**
  - Base Headquarters: produces only the D7 dozer (≈ 2.1 m tall in game), so ≈ 3.1 m is enough.
  - Armor Factory: produces tanks, so size its doors for the biggest tank it builds (a heavy tank at ≈ 4 m long is ≈ 2.3 m tall in game): ≈ 3–3.2 m.
  - Each building is sized on its own.
- **Export at that final size**, so the building comes into Unreal at **scale 1.0 with every scale = 1** and the Blueprint needs no resizing.
- **The camera is tuned to match** (`BP_RTSCameraPawn`, approved 2026-12-11):
  - FOV 40°, tilt −55°
  - starting zoom = furthest zoom = arm 7500 (≈ 55 m of ground across)
  - closest zoom: arm 4000 (`MinZoomInArmLength`), so the player can't zoom into roofs
  - edge scroll speed scale 1.4
  - The view ≈ 2·arm·tan(FOV/2) across. The old camera (FOV 90°, arm 2500) made everything look big and distorted.
- **Status (2026-12-11): the scale work is complete.** The camera, the unit sizes and the Base Headquarters are all approved.
- **Future unit types** (ships, submarines, aircraft, heavy/"Overlord" units): size them with the same method.
  1. Pick the Zero Hour class it plays.
  2. Start from the nearest reference in the table (the dozer, the Sherman, or the heavy tank at ≈ 4 m).
  3. Have the user confirm by eye in PIE.

  Ships and aircraft are compressed even more than in reality, to stay readable at a 55 m view.

## 2.1a Size approval by eye in Unreal (before pivots, collision and sockets) ⚠ added 2026-12-15
**Why:** a size picked as a number in Blender can't be judged; only the user's eye at the game camera next to the real units and the HQ decides. Skipping this cost a full rescale, re-export and Blueprint rework on the Supply Depot.
1. After cleanup and the first scale (§2.1 steps 1–5), export **only the merged placeholder** (one mesh, one material slot) as `<B>\Export\SM_<B>_SizeTest.fbx`.
2. Import it via MCP into a temporary folder `/Game/_SizeTest/` (no materials needed).
3. Place it in the level with `SceneTools.add_to_scene_from_asset` (`snap_to_ground`) next to the Base Headquarters and a D7 dozer, rotated like the real building (BodyYaw +90).
4. The user scales the actor by eye in the viewport and in PIE at the game camera (X/Y and Z may differ). For a building with a door, check that the largest unit it produces fits.
5. Read the actor's `RelativeScale3D`, apply it in Blender to the mesh data (as in §2.1 step 3; X/Y and Z separately if they differ), then delete the test actor, the `/Game/_SizeTest/` folder and the test FBX. Don't save the level.
6. Only now do pivots (§2.2), collision (§3) and sockets (§3.3), all at the final size, and export once.

**Resizing later in Unreal (if needed):** don't rely on the actor scale. Finished buildings are spawned with a fixed transform (`SpawnSingleUnit` in `UnitStateProcessor.cpp`), so scaling a placed actor doesn't carry over to newly built ones. Instead scale **inside the Blueprint**, all components together, by the same factor `K`:
- every ISM component (`ISMComponent` + all `AdditionalISMNames` parts): `RelativeLocation × K` and `RelativeScale3D × K` (the parts shrink toward the actor center and stay assembled)
- the capsule: `CapsuleRadius × K` first, then `CapsuleHalfHeight × K` (the half-height is clamped to ≥ the radius, so set the radius first or set the half-height twice). Body Z must stay = −half-height.
- Collision, navmesh padding, door collision and sockets come from the meshes, so they scale automatically.
- **Never** scale only some components, or scale components without scaling their locations.

Reference script (Blender MCP):
```python
import bpy
from mathutils import Matrix
S = 840.0                                    # choose per building (target ≈ the scale standard)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.01
sc.unit_settings.length_unit = 'CENTIMETERS'
body = bpy.data.objects['SM_<Short>_Body']
objs = [body] + list(body.children)          # add the hidden backup object too, if any
done = set()
for o in objs:
    if o.type == 'MESH' and o.data.name not in done:
        o.data.transform(Matrix.Scale(S, 4)); done.add(o.data.name)
    if o is not body:
        o.location = o.location * S
    if o.type == 'EMPTY':
        o.empty_display_size *= S
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D': sp.clip_start = 1.0; sp.clip_end = 1e6
bpy.context.view_layer.update()
print('body dims cm', tuple(round(x, 1) for x in body.dimensions))
```

## 2.2 Pivots (so each part knows its center) – very important
Set each part's **object origin** to the point it must move around:
| Part type | Pivot location |
|---|---|
| Sliding door | Bottom-center of the door (on the slide track) |
| Wheel / spinner | Exact hub center (from circle fit) |
| Dish / turret | On the rotation axis, at the joint with the fixed stand |
| Flag | At the pole edge, top corner (wave starts here) |

- Keep part rotations at **0** and scale at **1** whenever possible. Only keep a rotation when the part is genuinely tilted (e.g. a flag); note it, because it must be converted for Unreal (§0.3).
- Remove any leftover test rotations (e.g. a stray Z rotation on a dish).

## 2.3 Hierarchy
```
SM_<Short>_Body              (root, origin 0,0,0)
 ├─ SM_<Short>_Door_L
 ├─ SM_<Short>_Door_R
 ├─ SM_<Short>_Wheel_1..N
 ├─ SM_<Short>_Dish
 ├─ SM_<Short>_Flag
 ├─ SOCKET_<Name> (empties)          ← Step 3
 └─ UCX_SM_<Short>_Body_01..NN       ← Step 3
```
- Parent with **Keep Transform**.
- Record a **pivot table** (name, location in cm, rotation) and keep it in the chat. It is needed in Step 6 (§6.4).

---

# STEP 3 – Collision boxes & sockets

## 3.1 How collision is used in this project (why the rules below exist)
- The `UCX_` boxes become the body mesh's **simple collision**. Units physically can't pass them.
- **Navmesh hole (reworked 2026-12-19, all automatic from `BP_BuildingBase`, nothing to set per building):** the building cuts a hole shaped like its collision. Paths run along the edge of that hole, so the boxes' padding is the clearance units keep from the walls.
  - Why it needs a trick: in Mass/ISM mode the template switches every building ISM to `NoCollision` in the game world (`AMassUnitBase::InitializeAdditionalISM`), so the UCX on the ISMs blocks nothing at runtime.
  - `SetupNavCollision` (construction script) copies the body mesh and transform into a hidden `NavCollision` StaticMeshComponent (OverlapAll, QueryOnly, Can Ever Affect Navigation on).
  - `AddAllPartNavCollisions` (BeginPlay) adds the same kind of hidden copy (tag `NavPart`) for every part ISM (doors, fans, wheels…).
  - `AddWallNavModifier` (BeginPlay, **after** the copies) adds a `NavModifierComponent` (`NavArea_Null`). It measures the collision of those copies and cuts the hole. It must be added at BeginPlay: a modifier measures its bounds once, when it registers, and an SCS modifier did that before the construction script had set the mesh (runtime-built buildings got no hole).
  - `RuntimeGeneration=DynamicModifiersOnly` (`DefaultEngine.ini`), and every building ISM has Can Ever Affect Navigation **off**, so the editor bake ignores buildings. **The editor (`show Navigation`) shows no building holes; they appear at play**, the same way for placed and newly built buildings.
  - The template's own obstacle (`CanManipulateNavMesh`, the orange `NavArea_Obstacle` box sized from the `BoxCollision` box) is **off** on `BP_BuildingBase` and every child. The `Box` no longer has anything to do with the navmesh.
  - When the building is destroyed, the hole goes a few seconds later (parked, to revisit with Rubble).
- Mouse selection and right-click commands are traces under the cursor against **simple collision** (`GetHitResultUnderCursor(..., false, ...)` in the controllers). Any box high up makes clicks hit the building far from the visible mesh, which is **not wanted**.

## 3.2 The approved collision layout (use this for every building)
- **Only ground-level boxes. No upper/roof/tower boxes.**
- **Padding: 50 cm** outward from the real wall line on every side. This is the tested, approved value: it was tuned as 70 cm on the original 1.0 model and then scaled by 0.7 (200 cm and 100 cm were too big; tight/inside-the-wall boxes made units scrape and clip).
- **Height:** from Z = 0 to just above the top of the doorway (≈ 3.1 m on a ~3.1 m vehicle door). For buildings without doors use ≈ 3–3.2 m, or whatever covers the tallest vehicle.
- **Measure the wall line from the mesh, not from the overall bounds:** take the body vertices in the ground band (Z below the doorway top, ≈ 0–200 cm) and use their min/max X/Y. Overall bounds include roof overhangs, dishes, flags, etc.
- Boxes are axis-aligned, 8 verts each, convex, named `UCX_SM_<Short>_Body_NN`, parented to the body (Keep Transform), display as wire, hidden in render.

### Case A – building with doors that let units in/out (by user demand)
Leave a **door corridor**: the doorway width (jamb to jamb) stays open from the front edge of the padding all the way into the interior.
```
P = 50
X0, X1 = wallMinX - P, wallMaxX + P
Y0, Y1 = wallMinY - P, wallMaxY + P          # front is −Y in Blender
JL, JR = left jamb X, right jamb X           # doorway edges
Ybk    = interior back wall Y (front face of the back wall)
H      = top of doorway (≈ 310)

UCX_..._01  left  : (X0, Y0, 0) → (JL, Y1, H)
UCX_..._02  right : (JR, Y0, 0) → (X1, Y1, H)
UCX_..._03  back  : (JL, Ybk, 0) → (JR, Y1, H)
```
- The doors themselves get **no UCX in Blender**. Unreal auto-generates one convex collision per door mesh on import. At play, the door's hidden `NavPart` copy (§3.1) cuts it into the navmesh, so closed doors block. **When door animation comes:** an open door must also switch off or destroy its `NavPart` copy (tag `NavPart`, same mesh as the door) and refresh the hole. The copy doesn't follow the ISM by itself. (Test: with the doors moved open in the Blueprint, units drive in and out freely.)
- Keep the vehicle spawn socket inside the open interior and the exit socket in front of the corridor, outside every box.

- **Door lane depth:** only as deep as the produced unit needs (SD: 4.2 m for one truck), not all the way to the back wall, so units can't wander into the hollow shell.

### Case C – skewed / non-rectangular footprint (Tripo from an angled image) ⚠ added 2026-12-15
Axis-aligned boxes leave 2–3 m of empty padding at the corners of a skewed building. Use **convex hulls** instead (still `UCX_SM_<Short>_Body_NN`, still ground-level only, 50 cm padding, open door lane):
1. Take the body's ground-band vertices (Z 2–180 cm).
2. Split them per region: left of the door lane, right of it, behind the lane.
3. 2D convex hull per region; grow it by 50 cm (offset each hull point in 16 directions, hull again); clamp to the lane edges.
4. Extrude 0 → H (top ≈ 180 cm was enough on the SD) and build each as one convex mesh.
5. When the building is rescaled later, pull the outer outline back to 50 cm padding (scaling scales the padding too) and leave the lane lines alone.

### Case B – building with no doors / units don't enter (by user demand)
Wrap the whole footprint in **one box**:
```
UCX_..._01 : (wallMinX - 50, wallMinY - 50, 0) → (wallMaxX + 50, wallMaxY + 50, H)
```

Reference script (Case A):
```python
import bpy, bmesh
body = bpy.data.objects['SM_<Short>_Body']
for o in [o for o in bpy.data.objects if o.name.startswith('UCX_SM_<Short>_Body')]:
    me = o.data; bpy.data.objects.remove(o)
    if me.users == 0: bpy.data.meshes.remove(me)
P = 50.0
X0, X1, Y0, Y1 = WALL_MIN_X - P, WALL_MAX_X + P, WALL_MIN_Y - P, WALL_MAX_Y + P
JL, JR, YBK, H = LEFT_JAMB_X, RIGHT_JAMB_X, INTERIOR_BACK_Y, DOOR_TOP_Z
boxes = [('01', (X0, Y0, 0), (JL, Y1, H)),
         ('02', (JR, Y0, 0), (X1, Y1, H)),
         ('03', (JL, YBK, 0), (JR, Y1, H))]
for n, mn, mx in boxes:
    me = bpy.data.meshes.new('UCX_SM_<Short>_Body_' + n)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])]
    bmesh.ops.convex_hull(bm, input=vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(me.name, me)
    for c in body.users_collection: c.objects.link(o)
    o.parent = body; o.matrix_parent_inverse = body.matrix_world.inverted()
    o.display_type = 'WIRE'; o.hide_render = True
```
- Check with `look` (top + three_quarter, solid shading): even padding all around, corridor open in front of the doors.

## 3.3 Sockets
- Add **empties** named `SOCKET_<Name>`, parented to the body, with **local +X pointing in the direction of use**.
- Typical building sockets:
  - `SOCKET_VehicleSpawn` – inside, where produced units appear
  - `SOCKET_VehicleExit` – outside the door, where units drive to (rotate so +X points out of the door, e.g. Z −90°)
- Sockets must sit outside the collision boxes.
- **Sockets for a part go on the part** (parent the empty to it), e.g. `SOCKET_CableTop` on the crane boom tip, where a cable starts (§6.8). Note: Unreal's import also copies such a socket onto the body, at the wrong place (§5).

## 3.4 The merged placeholder (needed by every building)
Export a second FBX, `SM_<B>_Placeholder.fbx`: the body + all parts joined into **one mesh with one material slot**, no UCX, no sockets, same pivot and orientation as the body. It is the placement ghost, the rising construction-site mesh, and the size reference for the construction scenery, all at once (construction-site skill). It must line up exactly with the finished building (§6.7).

**Every building keeps it in its `.blend` (the user's rule, 2026-12-19).** The placeholder is a permanent object in the `.blend`, like on the Base Headquarters and the Supply Depot, never only a temporary copy made for the export (the FBX in `Export\` is deleted after import, so it would then exist only in Unreal). Object and mesh data `SM_<B>_Placeholder`, no parent, at the origin, scale 1, rotation 0, one slot `M_<Short>_Main`, **hidden** (`hide_set(True)`), in the same collection as the body. Build it from **copies**, so the real parts stay untouched:
```python
import bpy
bpy.context.view_layer.update()                     # matrix_world is stale otherwise
parts = ['SM_<Short>_Body', 'SM_<Short>_<Part>', ...]  # body + every moving part, no UCX, no sockets, no backup
coll = bpy.data.objects[parts[0]].users_collection[0]
copies = []
for n in parts:
    o = bpy.data.objects[n]
    me = o.data.copy(); me.transform(o.matrix_world)   # bake the parent/child transform into the copy
    c = bpy.data.objects.new(n + '_PHTMP', me); coll.objects.link(c); copies.append(c)
bpy.ops.object.select_all(action='DESELECT')
for c in copies: c.select_set(True)
bpy.context.view_layer.objects.active = copies[0]
bpy.ops.object.join()
ph = bpy.context.view_layer.objects.active
ph.name = ph.data.name = 'SM_<B>_Placeholder'
while len(ph.data.materials) > 1: ph.data.materials.pop()
for p in ph.data.polygons: p.material_index = 0
ph.hide_set(True)
```
- Check: its bounds equal the body + parts (Power Plant: −325.1…324.9 × −317.5…317.5 × 0…563.8, the same as the imported Unreal placeholder), triangles = body + parts.
- **Whenever the body or a part changes, rebuild it** (delete the old object and its mesh, run the recipe again), or the ghost/site and the finished building stop matching.
- For the export, select only this object (unhide it for the export, hide it again after).
- `check_names.py` fails with `missing object SM_<B>_Placeholder` if a building `.blend` has a body but no placeholder.

---

# STEP 4 – Export one FBX + a Textures folder next to it

## 4.1 Textures folder
1. Create `<BuildingName>\Textures\` next to the FBX.
2. Copy **all original textures** the model uses (from the origin `.fbm` folder) and rename them per §0.2 (`T_<Short>_Main_BaseColor/Normal/Roughness/Metallic`).
3. Save **all generated textures** there too (interior floor, flag…).
4. Re-point every Blender image node to the files in `Textures\` (relative paths).
5. Packed maps (e.g. `_rm` = R unused, G roughness, B metallic) are not needed when separate Roughness/Metallic maps exist. Mention it to the user rather than copying silently.

## 4.2 Safe export
1. If an FBX already exists, **copy it first** to `SM_<BuildingName>_backup_<what>.fbx` (e.g. `_backup_3boxes_100cm`), then overwrite the main file. The user can roll back by reimporting a backup.
2. Select **only** the body + all its children (not the hidden backup object, not the placeholder). The placeholder FBX is a second export of the `SM_<B>_Placeholder` object alone (§3.4).
3. `bpy.ops.export_scene.fbx` settings:
   - `use_selection=True`, `object_types={'MESH','EMPTY'}`
   - `global_scale=1.0`, `apply_unit_scale=True`, `apply_scale_options='FBX_SCALE_UNITS'`
   - `axis_forward='-Z'`, `axis_up='Y'`, `bake_space_transform=False`
   - `mesh_smooth_type='FACE'`, `use_tspace=True`, `use_triangles=True`, `use_mesh_modifiers=True`
   - `colors_type='LINEAR'`, `prioritize_active_color=True` (keeps vertex colors such as `FlagMask`)
   - `path_mode='RELATIVE'`, `embed_textures=False`
   - `add_leaf_bones=False`, `bake_anim=False`, `use_custom_props=False`
   - Output: `<BuildingName>\Export\SM_<BuildingName>.fbx` (never next to the `.blend`: only `Export\` is git-ignored)
4. **Only if a name contains `UCX`/`UBX`/`USP`/`UCP`/`MCDCX` outside the real `UCX_` prefix** (§0.2 ⚠, e.g. `USPP`): in the same script, rename the objects **and their mesh data** temporarily just before the export, export, and rename them back in a `finally`, so the `.blend` never keeps the temporary names (don't save in between). Rule: insert `_` to break the letters (`USP` → `US_P`): `SM_USPP_Body` → `SM_US_PP_Body`, its boxes `UCX_SM_US_PP_Body_01` (the box name must still be `UCX_` + the renamed mesh name), `SM_USPowerPlant_Placeholder` → `SM_US_PowerPlant_Placeholder`. Also pass a safe `asset_name` to the import (e.g. `SM_US_PowerPlant`). After import, `AssetTools.move` the meshes to the real names (`SM_USPP_Body`, …), as in §5.1.

## 4.3 Verify the export
- Read the FBX bytes:
  - `UnitScaleFactor` ≈ 1 (cm): `data.find(b'UnitScaleFactor')`
  - texture paths: `re.findall(rb'Textures[\\/][A-Za-z0-9_]+\.(?:png|jpg)', data)` → all textures listed
  - collision: `re.findall(rb'UCX_SM_<Short>_Body_\d\d', data)` → exactly the expected boxes
- Re-import into a temp scene (`scale_length = 0.01`) and check: hierarchy, names, pivot locations match the table, every scale = 1.000, body at real size in cm. Then delete the temp scene and its orphan data.
- Re-hide the backup object and save the `.blend`.

---

# STEP 5 – Import into Unreal (the AI does it via MCP, since 2026-12-15)

## 5.1 First import (MCP)
1. `StaticMeshTools.import_file {folder_path: '/Game/Factions/<F>/Buildings/<B>/Meshes', asset_name, source_file, import_materials: true, import_textures: true, combine_meshes: false}` for `SM_<B>.fbx`.
   There is no Bake Meshes / collision / socket option, but the defaults work: **pivots are kept**, the UCX shapes become the body's convex collision, sockets are imported.
2. The placeholder: the same tool with `combine_meshes: true`, `import_materials: false` → asset `SM_<B>_Placeholder`.
3. **Check after every import:**
   - `get_bounds` per part: each part sits around its own pivot (door: Z from its bottom; the body from Z = 0).
   - Body `bodySetup` → `aggGeom` → number of `convexElems` = number of UCX shapes.
   - Sockets are subobjects `<Mesh>:StaticMeshSocket_N` (read `SocketName`, `RelativeLocation`, `RelativeRotation`; the `Sockets` array itself can't be read). Read only indices that exist: one failing read hides the whole script result.
4. **Fix-ups needed every time:**
   - Meshes come in as `<asset_name>_<ObjectName>` → rename with `AssetTools.move` to `SM_<Short>_<Part>`.
   - **The Metallic texture is skipped** → import it with `TextureTools.import_file`.
   - **Sockets get roll −90°** (axis conversion) → set `RelativeRotation` roll 0, keep the yaw.
   - A socket parented to a part in Blender is **also copied onto the body**, at the wrong place. No tool deletes sockets: the user deletes it in the body's Socket Manager (harmless if left).
   - The placeholder comes in without a material → `StaticMeshTools.set_material` on its slot (a ghost MI from `/Game/Assets/GhostDragMaterails`, or the main MI).
5. Then §6.2–6.5 (textures, MIs, Nanite), `save_assets`, and confirm the file times on disk.

## 5.2 Replacing a mesh after a Blender fix (no reimport tool in MCP)
MCP has no reimport. Replace the meshes like this, checking `AssetTools.get_referencers` after each step:
1. Import the new FBX into a temporary folder `Meshes/_New/`.
2. Do the §5.1 fix-ups there (names, socket roll, materials → point the slots at the **existing** MIs, Nanite on).
3. Point every user (BP ISM components, the work area's mesh, the construction site if set) at the new meshes; compile and save.
4. Delete the old meshes (they now have no referencers).
5. `AssetTools.move` the new meshes to the canonical names in `Meshes/`, then delete `_New`.

If the user prefers, they can still do an in-place **Reimport** by hand (right-click → Reimport, same FBX); that keeps every setting. After collision changes: open the mesh → **Show → Simple Collision**; if the navmesh hole doesn't update in the editor: **Build → Build Paths**.

---

# STEP 6 – Wire it up in Unreal (AI via MCP)

## 6.1 Verify meshes
- `StaticMeshTools.get_bounds` per mesh. The body should start at Z = 0 at the real size in cm, and each part's bounds should sit around its pivot (door: Z 0 → height; wheel: centered on 0).
- `get_material_slots` / `get_material` – confirm the slot assignments.
- Sockets aren't readable through properties; the user checks them in the Static Mesh editor (or test in play).

## 6.2 Textures
- Normal map: `CompressionSettings = TC_Normalmap`, `SRGB = false` (usually automatic).
- Roughness / Metallic / masks: `SRGB = false`.
- Base color: `SRGB = true`.
- **Every building texture: `MaxTextureSize = 2048`** (§0.4). Set it with `ObjectTools.set_properties` and check it with `get_properties`. The texture editor overlay then shows "Displayed: 2048x2048" while "Imported" stays 4096. The user saves the textures. Small textures (≤ 2K, e.g. the flag or a procedural floor) need nothing.
  ```python
  for t in TEXTURES:   # '/Game/.../Meshes/T_<Short>_Main_BaseColor.T_<Short>_Main_BaseColor', ...
      execute_tool(OT+'set_properties', json.dumps({'instance':{'refPath':t},'values':json.dumps({'MaxTextureSize':2048})}))
  ```

## 6.3 Materials (one shared master for every building, since 2026-12-15)
- Every building material is a **Material Instance** of `/Game/Assets/BuildingsMaterails/M_Building_Master_PBR` (tracked in git). Parameters: textures `BaseColor`, `Normal`, `Roughness`, `Metallic`, scalar `MetallicScale`.
  - Main slot `M_<Short>_Main`: all 4 maps, `MetallicScale` 1.
  - Interior floor / extra slot (e.g. `M_<Short>_GarageFloor`): BaseColor + Roughness, `Normal` = `/Engine/EngineMaterials/FlatNormal`, `MetallicScale` 0.
1. Never keep what the import creates (plain `Material` assets, or Interchange's `FBXLegacyPhongSurfaceMaterial` MIs, which are wrong for PBR). Rename the imported ones `_Imported` first so the MI can take the clean name, `MaterialInstanceTools.create` the MIs, `set_texture_parameter` each map, `StaticMeshTools.set_material` on every slot, then delete the imported ones.
2. **Roughness and Metallic textures must be `SRGB = false`.** The import marks them sRGB; the master samples them as Linear Color, so an sRGB map makes the material fail to compile and the default grey material shows.
3. **Hollow Tripo shell behind a door → Two Sided on the main MI** (`BasePropertyOverrides`: read the whole struct, set `bOverride_TwoSided` + `twoSided` true, write it back). See §1.5.
4. **After Two Sided (or any base-property override) the MI compiles its own shader.** Until that finishes, every mesh using it renders the **default grey material**, and thumbnails saved in that window stay grey. Wait for the shaders, then check with `CaptureAssetImage` on the MI and on a small part. Tell the user before they look.

### Flag material (if any)
Create `M_<Short>_Flag_Wind`:
- `TwoSided = true`
- `BaseColor` texture parameter → Base Color; scalar `Roughness` ≈ 0.85
- World Position Offset:
  ```
  phase  = Time * WindSpeed  −  VertexColor.R * WaveFrequency
  wave   = Sine(phase)              (Sine Period = 6.283185)
  offset = wave * VertexColor.R * WaveAmplitude
  dir    = TransformVector Local→World (0,1,0)    // flag plane normal in local space
  WPO    = dir * offset
  ```
  Defaults: WindSpeed 5, WaveFrequency 9, WaveAmplitude 16 (cm).
- Reparent the imported flag MI to it.
- Note: Sine/Transform nodes report their single input as `"None"`; connecting to `"None"` works. Verify with `get_expression_inputs`.

## 6.4 Build the Blueprint (ISM mode)

### The template rule (important)
- Buildings use the template's **instanced mode** (`bUseSkeletalMovement = false`). In this mode the runtime **ignores the Blueprint component hierarchy**.
- The **main body** goes on the inherited `ISMComponent`.
- **Each moving part is its own `InstancedStaticMeshComponent`, a sibling of `ISMComponent`**, directly under the root capsule (`CollisionCylinder`). **Not** children of the ISM.
- Each part's Relative Transform must be its **full transform relative to the actor** (the body ISM's offset, yaw and scale already applied to the part's pivot).
- All part component names go into the CDO array `AdditionalISMNames`.
- Runtime math: `FinalTransform = Instance.CurrentRelativeTransform * BaseTransform` (`MassUnitPlacementProcessor.cpp`).
- `YawChaseISMName` + `MulticastRotateISMYawToChase` rotate exactly **one** ISM around its own pivot (useful for a dish/turret).

### Create / inspect first
- New building: `BlueprintTools.create {folder_path: '/Game/Factions/<F>/Buildings/<B>', asset_name: 'BP_<B>', asset_type: '/Game/Bases/BP_BuildingBase.BP_BuildingBase_C'}`.
- CDO path: `/Game/.../BP_<BuildingName>.Default__BP_<BuildingName>_C`
- Read: the component list (`ActorTools.get_components`), the `ISMComponent` mesh/transform, the `CollisionCylinder` `CapsuleHalfHeight`/`CapsuleRadius`, `AdditionalISMNames`, `bUseSkeletalMovement`.
- Read properties **one class at a time**. An unreadable property raises an error that hides the script's return value. `run()` must return a **dict**.

### Capsule & body placement
- The template's ground alignment places the actor at **ground + CapsuleHalfHeight**, so the body ISM sits at **Z = −CapsuleHalfHeight**.
- Capsule size: the radius is **clamped to ≤ half-height**. The radius is also used for building snapping/footprint and for attack range ("distance to capsule"), so a radius much smaller than the footprint makes attackers push toward the walls. Agree the values with the user (they may tune them by hand).
- Body ISM transform:
  - Rotation: yaw = `BodyYaw` (+90 so the front faces the default camera; see §0.3)
  - Location: `(−Rz(BodyYaw)·C_xy, −CapsuleHalfHeight)`, where `C_xy` = the mesh bounds' XY center (this centers the footprint on the actor)
  - Scale 1 (the size was fixed in Blender)
  - Collision: keep the inherited `BlockAllDynamic` (uses the UCX boxes in the editor; at runtime the `NavCollision` copy does the navmesh job, §3.1)
  - **Can Ever Affect Navigation = off** (on the body and every part ISM)

### Part transforms
For each part, with `p` = the pivot in Unreal mesh space (Blender pivot with **Y negated**) and `L` = the body ISM location:
```
loc   = L + Rz(BodyYaw) · p
rot   = (pitch_p, yaw_p + BodyYaw, roll_p)   // part rotation converted per §0.3; usually (0, BodyYaw, 0)
scale = 1
```
Compute these in the script, not by hand. If the user later moves the body ISM, move every part by the same offset, **and set the work area's placeholder mesh to `(L.y, −L.x, 0)` with the new `L` in the same step** (§6.7 step 4): the ghost must still land on the finished building. Forgetting this is invisible until 100 %, when the building jumps (SD, 2026-12-16).
- **Re-read the current component locations right before computing anything** (parts, sockets, cable): the user may have moved things by hand in the editor since the last read.
- A part's socket in actor space = part location + Rz(BodyYaw)·(socket location on the mesh).

### Part collision
- **Every part ISM: Can Ever Affect Navigation = off.** The collision preset doesn't matter at runtime (Mass sets ISMs to NoCollision); use **NoCollision** for all parts.
- Each part mesh needs a simple collision (Unreal's auto convex on import is enough). Its `NavPart` copy (§3.1) cuts that shape into the navmesh: doors block, fans/vents/wheels add their small footprint.
- A part that units must pass under or through (e.g. a high crane boom) still gets a copy and so blocks the ground below its convex. If that is ever a problem, delete the part mesh's collision or add a skip tag to `AddAllPartNavCollisions`.

### Script pattern (ProgrammaticToolset)
```python
import json
OT='editor_toolset.toolsets.object.ObjectTools.'
AT='editor_toolset.toolsets.actor.ActorTools.'
BT='editor_toolset.toolsets.blueprint.BlueprintTools.'
BP='/Game/Factions/<F>/Buildings/<B>/BP_<B>'
BPA={'refPath':BP+'.BP_<B>'}
CDO=BP+'.Default__BP_<B>_C'
def setp(p, props):
    return execute_tool(OT+'set_properties', json.dumps({'instance':{'refPath':p},'values':json.dumps(props)}))
def run():
    setp(CDO+':CollisionCylinder', {'CapsuleHalfHeight':HH,'CapsuleRadius':RAD})
    setp(CDO+':ISMComponent', {'StaticMesh':{'refPath':MESH},'RelativeLocation':L,'RelativeRotation':{'pitch':0,'yaw':YAW,'roll':0},'RelativeScale3D':{'x':1,'y':1,'z':1}})
    setp(CDO+':ISMComponent', {'bCanEverAffectNavigation':False})
    for name, mesh, loc, rot in PARTS:
        c = execute_tool(AT+'add_component', json.dumps({'owner':BPA,
              'component_type':{'refPath':'/Script/Engine.InstancedStaticMeshComponent'},'name':name}))['returnValue']['refPath']
        setp(c, {'StaticMesh':{'refPath':mesh},'RelativeLocation':loc,'RelativeRotation':rot,'RelativeScale3D':{'x':1,'y':1,'z':1}})
        setp(c, {'BodyInstance':{'CollisionEnabled':'NoCollision','CollisionProfileName':'NoCollision'}})
        setp(c, {'bCanEverAffectNavigation':False})             # the NavPart copy does the navmesh (§3.1)
    setp(CDO, {'AdditionalISMNames':[p[0] for p in PARTS]})
    setp(CDO, {'bUseSkeletalMovement':False})
    execute_tool(BT+'compile_blueprint', json.dumps({'blueprint':BPA}))
    return {'ok':True}
```
- New components appear as `BP+'.BP_<B>_C:<Name>_GEN_VARIABLE'` and are parented to `CollisionCylinder` automatically. Verify with `get_parent_component`.
- If `AdditionalISMNames` already has entries, shrinking it may need two steps (overwrite, then set the exact list).
- Save with `AssetTools.save_assets` (all assets in the building folder).

## 6.5 Nanite
- `StaticMeshTools.set_nanite_enabled(mesh, True)` for the body, doors, wheels, dish… (rigid meshes).
- **Leave Nanite OFF** for WPO/deforming meshes (flag/cloth).
- `get_triangle_count` on a Nanite mesh returns the **fallback** mesh only (HQ body: 27K of 179K). For the real count use Blender. For what is actually drawn, use `NaniteStats` in PIE (Total row → Tris).
- Leave the Nanite settings at default (`keepPercentTriangles` 1, fallback Auto).

## 6.6 Visual verification
1. `SceneTools.add_to_scene_from_asset` with `BP_<BuildingName>`, a temp name (e.g. `TMP_<Short>_Preview`), and `snap_to_ground=True`.
2. Check that the actor Z ≈ ground + CapsuleHalfHeight.
3. `EditorAppToolset.CaptureViewport` from the front (camera on the −X side looking +X), saved with `write_to_file`. Decode the base64 `"data"` to PNG and view it.
4. Confirm: the body sits on the ground, the front faces the camera, each part is exactly in place (doors in the frame, wheels on their hubs, the dish on its stand, the flag on its pole).
5. `SceneTools.remove_from_scene` on the temp actor. Don't save the level.
6. The user then play-tests: units path around the building with ~50 cm clearance, closed doors block, open doors let units through, clicks hit only near the building.
   - Check the navmesh **in PIE** with `show Navigation` (and `nav.DrawDistance 100000`): a black hole around the walls, **no orange area** around the building. In the editor buildings show no hole at all; that is correct (§3.1).
   - Test a **placed** copy and a **newly built** one; both must look the same. An orange floor on a newly built building = the template obstacle came back (the build-finish path; fixed in the plugin by the `CanManipulateNavMesh` guard in `Multicast_RegisterBuildingAsObstacle`, see the `upstream-update` fork inventory).
   - Box checks: the health bar is 80 % of the building's longest side (`BP_RTSHudDrawer` `BuildingHealthBarSettings.Scale` 0.8); hovering anywhere on the building, roof included, highlights it; a ghost dragged over it turns red over the whole overlap; units still pass open doors.
   - After adding the building to a map (or changing anything nav-related), run **Build → Build Paths** and save the map.
   - Placed copies keep old per-instance values when the Blueprint gets a new component or a changed default. If a placed copy behaves differently from a fresh one, delete and re-place it.

## 6.7 Template assets and the full dozer flow ⚠ added 2026-12-15
Goal: the dozer offers the building, the ghost can be dragged and rotated, the construction site appears with suitable scenery, and the finished building swaps in. All via MCP, compile with `warnings_as_errors`, save each asset right away. Proven on the Supply Depot in one pass.

**1. Gameplay tag** (`GameplayTagsToolset`): `AddTag {tagName: 'Unit.Type.Building.<B>', comment: '', tagSource: 'Allies.ini'}`. To rename an old tag use `RenameTag` (it writes a `GameplayTagRedirects` line), then set the new tag on that building's `UnitTags`.

**2. Attribute effect:** `AssetTools.duplicate` the Base Headquarters's `GE_USBaseHeadquarters_Defaults` → `GE_<B>_Defaults`. Tune health etc. later with the user.

**3. Building Blueprint CDO** (`BP_<B>`, on top of §6.4):
| Property | Value |
|---|---|
| `UnitTags` | `Unit.Type.Building.<B>` |
| `DefaultAttributeEffect` | `GE_<B>_Defaults_C` |
| `UnitIcon` | `T_<B>_Thumbnail` |
| `BaseType` | None (only the Base Headquarters is a base) |
| `DefaultAbilities` | empty until the building produces something |
| `VisibilityOffset` | copy from the Base Headquarters (2500) |
| `NavObstaclePadding` | 5 (unused: the template obstacle is off; keep it small in case it is ever switched back on) |
| `MassActorBindingComponent.CanManipulateNavMesh` | **false** (inherited from `BP_BuildingBase`; check it on the child, the orange box comes back if it is on) |
| `Healthbar` / `Timer` relative Z | just above the roof (SD: 182.4 / 126.4 with half-height 257) |
| BoxCollision `Box` | **Can Ever Affect Navigation off** (the user unticks it in the child's Details panel; MCP can't reach a child's override). **Size: automatic** (2026-12-19). `FitBoxToBuilding` (construction script of `BP_BuildingBase`, after `SetupNavCollision`) sets it to the body mesh bounds: centred on the body, axis-aligned in the actor frame, ground to roof, scale 1, plus `BoxFitPadding` (0) on X/Y. Switch: `bFitBoxToBuilding` (on; turn off only for a building that needs a hand-made box). The box serves the health bar, hover, projectile hits, placement (red ghost) and line of sight; it no longer touches the navmesh. Gaps between walls and box where the building narrows (upper floors, skewed Tripo shapes) are expected: a straight box can only touch the widest point on each side. The construction site still reads the Blueprint's own Box values for its bar (parked, memory `parked-site-bar-box`). |
| `bFitBoxToBuilding` on the child CDO | **true**: set it on every new child via MCP and compile. A parent default doesn't reach existing children; new children made from the base get it. |

**4. Work area** `BP_WorkArea_<B>` (create with parent `BP_WorkAreaBase_C`):
- `Type` BuildArea, `BuildingClass` = `BP_<B>_C`, `BuildTime` (SD: 15 s), **`BuildZOffset` 0**, `ConstructionUnitReachFactor` 0.5, `ConstructionUnitClass` = `BP_Construction_<B>_C`, `bHideMeshOnBuildStart` true, `bSpawnConstructionUnitOnPlacement` true.
- `Mesh` component: `SM_<B>_Placeholder`, **Object Type WorldDynamic**, collision QueryOnly / Custom, yaw 0.
  - ⚠ A freshly created `BP_WorkArea_<B>` child came out **WorldStatic** (Power Plant, 2026-12-19), even though the Supply Depot's is WorldDynamic. Always read `Mesh.BodyInstance` back; to fix it, read the whole `BodyInstance`, change only `objectType` to `ECC_WorldDynamic` and `set_properties` the whole struct (a partial struct would reset the rest). Compare `objectType`, `collisionEnabled`, `collisionProfileName` and `collisionResponses` with the Supply Depot's.
- Mesh location = **(L.y, −L.x, 0)**, where `L` is the body ISM location in `BP_<B>` (the work area has no BodyYaw, and the finished building is spawned with the actor turned by it). Same pattern as the HQ (body (−167.76, −3.74) → ghost (−3.74, 167.76)). The placeholder must have the **same pivot as the body mesh** (§3.4; compare `StaticMeshTools.get_bounds {mesh}` of both: the `min` must match), otherwise the formula doesn't hold.
- ⚠ **This value goes stale silently.** The ghost, the construction site's risen mesh and the scenery all come from this mesh; the finished building comes from the body ISM. If they differ, nothing looks wrong until 100 %, when the site vanishes and the building appears shifted ("location glitch"). Every time the body ISM moves, recompute and set it in the same step. Supply Depot 2026-12-16: the body was moved by (−68.9, +103.8) after the work area was made; ghost (2.01, −4.76) instead of (105.79, 64.15) → 1.25 m jump; fixed by setting the formula value.
- Quick audit for any building (read-only): read `BP_<B>:ISMComponent.RelativeLocation` (= L) and `BP_WorkArea_<B>:Mesh.RelativeLocation`, check the second equals `(L.y, −L.x, 0)`.

**5. Construction site** `BP_Construction_<B>`: the recipe in the `construction-site` skill (capsule, health bar, thumbnail, `Min/MaxConstructionScale` 1, `RiseFoundationFraction` 0.03, `SceneryClass`, `SceneryLayout` for this building type).
- Crane height: the arm sits at `building height × CraneHeightFactor`. "A bit higher than the building" = **1.15** (Power Plant 5.64 m → arm 6.48 m, about the HQ's crane height). The HQ/SD use 0.85 because they are taller/wider.
- Preview before PIE (construction-site recipe step 5) with the layout values set on the `TMP_` scenery: a `TMP_` `BP_<B>` (snap to ground) + a `TMP_` `BP_ConstructionScenery_<Faction>` at the same X/Y, Z = ground, then two `CaptureViewport` shots from the side. Delete both, don't save the level, check `git status`.

**After the play-test (clean-up):** delete `<B>\Export\`, the `.blend1`, and (the user's call) `<B>\Origin\`. `Origin\` is committed, so its deletion goes into the commit and git history keeps a copy. Before deleting, check that the `.blend` holds the placeholder object (§3.4) and that `Textures\` has every map the `.blend` uses.

**6. Build ability** `GA_Build_<B>`: parent **`/Game/Bases/BP_BuildBuildingBase_C`** (if it was made with another parent, `BlueprintTools.set_parent` fixes it). Set `WorkAreaClass` = `BP_WorkArea_<B>_C`, `ConstructionUnitClass` = `BP_Construction_<B>_C`, `AbilityIcon` = `T_<B>_Thumbnail`.

**7. The dozer offers it:** add `GA_Build_<B>_C` to the D7's CDO `DefaultAbilities` (`BP_Caterpillar_D7_Dozer`; the array has fixed slots, so fill the first `None`). Compile and save the dozer.
- Since 2026-12-18 every USA building already has a **button-only `GA_Build_<B>`** (parent `GameplayAbilityBase`, icon only) in the D7 list, in the user's Zero Hour order (roster in the `building-pipeline` skill). For those, steps 6–7 = re-parent that GA to `BP_BuildBuildingBase_C` with `BlueprintTools.set_parent`, set its classes, update its EventGraph comment; the D7 slot and order stay as they are.

**8. User play-test:** select the D7 → the new button → drag the ghost, rotate, place → 0 % site with scenery → dozer builds → finished building sits exactly on the ghost's spot, door/parts in place, units path around it, the biggest unit fits through the door.
- **Hand-off test (the swap at 100 %):** open the console (`~`) at ~90 % and type `slomo 0.1`, watch the swap, then `slomo 1`. It must be seamless: no blink (that was a template gap, fixed in the plugin 2026-12-16, see the `construction-site` skill) and no jump (= the ghost formula above is stale). Test once unrotated and once rotated.

## 6.8 Static crane cable (CableComponent) ⚠ added 2026-12-15
For a building with a crane boom + hook (SD). The animated version comes later; this is the still cable.
- Add a `CableComponent` (e.g. `Cable_Crane`) under `CollisionCylinder`. Settings that worked: `CableWidth` 6, `NumSegments` 2, `NumSides` 4, `TileMaterial` 1.35, `bAttachStart` / `bAttachEnd` true, `bEnableCollision` false, `bSkipCableUpdateWhenNotVisible` true, collision NoCollision, material `/Game/Factions/USA/ConstructionScenery/Materials/MI_SceneryUSA_WireRope` (the faction's wire-rope MI).
- **Start** (`RelativeLocation`): the boom's `SOCKET_CableTop` in actor space (§6.4 formula), then **pushed ~25 cm up into the boom**, and moved onto any rope piece that is part of the boom model (measure that piece's vertices in Blender). Otherwise a visible gap shows between the model's rope and the cable.
- **End** (`EndLocation`): with `AttachEndTo` empty it is **relative to the actor root, not to the cable**. Set it to the hook's top, ~2 cm into the hook, in actor space.
- **Never exactly vertical:** a perfectly vertical cable is not drawn. Offset the end **5 cm** sideways (2 cm was not always enough on a 162 cm cable). Invisible at game zoom.
- `CableLength` = the start–end distance (SD: 162).
- Place the hook ISM straight under the cable end (its top center, measured in Blender, at the end's XY).
- Make the hook hang low enough for a readable cable (SD: lowered 90 cm, ~1.6 m of cable).
- **Editor-only quirk:** a freshly placed copy may show no cable in the editor (it's placed in the air and snapped down, and the editor doesn't tick the cable). Changing any cable value refreshes it; in PIE/game it always updates. Don't chase this as a bug.

## 6.9 Final report to the user
- the mesh list with sizes, plus any import suffixes
- texture/material fixes (master material, reparented MIs, sRGB changes)
- the capsule values, body ISM transform, and part list with transforms and collision settings
- `AdditionalISMNames`, `bUseSkeletalMovement = false`, Nanite status
- the screenshot
- **animation axes** for later work, in actor space after BodyYaw = +90:
  - sliding doors slide along actor ±Y (mesh X)
  - wheels spin around actor X (mesh Y)
  - a dish/turret yaws around its own Z → candidate for `YawChaseISMName`
  - a roll-up door: scale its ISM in Z toward ~0.03 (pivot at the top of the door)
  - a crane: boom yaw + hook move, with the cable end updated alongside (§6.8)
- **Template tween API for part animation** (`MassUnitBase.h`), for when the animation step comes:
  - `MulticastScaleISMLinear(NewScale, Duration, Ease, ISM)`, `MulticastRotateISMLinear`, `MulticastMoveISMLinear`.
  - Each building has **one** slot per kind (location, rotation, scale), so two moves at once on different parts collide; plan the timing.
  - Avoid `MulticastISMTransformSync`: it overwrites all three slots.
  - `GetMassVisualInstance` returns the pooled ISM + instance index.
  - Event-graph work is its own roadmap step, in small functions (allies-unreal skill).
- follow-ups: the healthbar/Niagara heights for a tall building, the capsule radius vs footprint, checking the sockets in the Static Mesh editor (delete a stray copied socket), the BoxCollision box (user), and that the building lands on the ghost

---

# Pitfalls Seen So Far

**Blender**
- Vertex-only scans miss large flat faces → use BVH raycasts.
- The first circle-center estimate can be off → use a robust rim fit.
- Boolean caps get material 0 + zero UVs → detect and re-texture from the nearest face.
- Deleting the black layer behind a door makes the interior see-through → Two Sided on the main MI (§1.5, §6.3); an inward-facing copy only if that isn't enough.
- Decimating a Tripo mesh stretches its baked texture (tested 2026-12-13, HQ at 100K/70K) → never decimate; regenerate in Tripo instead (§0.4).
- Judging sharpness in Tripo's or Blender's close-up viewport is misleading → judge textures and detail in PIE at the game camera.
- A cleanup filter can delete newly added geometry (e.g. a flag pole) → re-check after each cleanup.
- Leftover test rotations on parts → reset them to 0 before export.
- Parts tiny in Unreal with Bake Meshes OFF → source was in meters. Fix per **§2.1** (cm units, scale mesh data + child locations, object scale 1, `FBX_SCALE_UNITS`). Proven.
- The first building was exported at ~11 m and scaled to 0.7 in Unreal. On 2026-12-11 that 0.7 result (≈ 7.8 m) was approved as the reference size. → Export at the **scale standard** (§2.1), so Unreal scale 1.0 is already correct. When a building "looks too big", check the camera (FOV/distance) before rescaling anything.
- Resizing by the actor scale doesn't carry over to newly built buildings → scale all Blueprint components + capsule together (§2.1).
- A size picked as a number (SD ≈ 8 m footprint, inside the standard's range) looked far too small next to the HQ, because the building is low → **size approval by eye in Unreal before pivots/collision/sockets (§2.1a)**. Cost: a full rescale, re-export and mesh replacement.
- Absolute texture paths broke after a folder rename (everything pink) → relative paths (§1.1).
- Object `dimensions` can be stale inside a script → measure real vertex bounds. A check that assumes rotation 0 trips on sockets (yaw −90) → limit such checks to meshes.
- `matrix_world` reads as zero/identity right after creating or parenting objects in the same script → `bpy.context.view_layer.update()` first.
- The placeholder was made only as a temporary copy for the export (Power Plant, 2026-12-19), so once `Export\` was cleaned it existed only in Unreal → keep it as a hidden object in the `.blend` (§3.4); `check_names.py` now fails without it.
- Socket height on angled pipe mouths came out at the rim (381 instead of ~370) → use the middle of the pipe's Z range. A box filter for a transformer also caught wall bricks → measure with an outward offset greater than the brick relief (> 8 cm).
- The blender MCP `look` tool in a cm scene: its `distance` is in metres and gives empty renders → aim it at small vertex-only helper meshes (empties aren't drawn), delete them after.

**Collision**
- Boxes placed from rough estimates ended up **inside** the walls → units scraped and clipped. Always measure the ground-band wall line and pad outward (§3.2).
- Padding of 200 cm and 100 cm made the hole around the building too big → **50 cm** is the approved value (70 cm on the original oversized model × 0.7).
- Upper/roof/tower boxes made clicks hit the building far from the mesh → **ground boxes only**.
- Forgetting the door corridor blocks the doorway; a door mesh without simple collision lets units drive through closed doors → corridor in the UCX layout + a convex on every door mesh (its `NavPart` copy blocks at play, §3.1).
- An orange navmesh area around a building = the template obstacle is on (`CanManipulateNavMesh`) → set it false. No hole at all on a newly built building = the NavModifier measured before the meshes were set → it must be added at BeginPlay after the copies (already so in `BP_BuildingBase`; don't add an SCS NavModifier back).
- Axis-aligned boxes on a skewed Tripo footprint left 2–3 m of padding at the corners → convex hulls (§3.2 Case C).

**Unreal / MCP**
- FBX import fails with "Import failed." and no reason, MCP says "produced no assets", while a test cube imports fine → an object name contains `UCX`/`UBX`/`USP`/`UCP`/`MCDCX` (US Power Plant, 2026-12-19: `USPP`, `USPowerPlant`). Not the mesh, not the settings. → temporary safe FBX names (§0.2 ⚠, §4.2 step 4).
- Imported materials / Interchange Phong MIs → MIs of the shared `M_Building_Master_PBR` (§6.3).
- Roughness/Metallic imported as sRGB → material fails to compile, grey mesh → sRGB off.
- Grey meshes right after setting Two Sided → the MI is still compiling its shader; wait, don't "fix" it.
- MCP scripts: an unreadable property error swallows the output; `run()` must return a dict.
- The capsule radius is clamped to the half-height.
- After reimporting collision, the editor navmesh may need **Build Paths**.
- No reimport tool → replace meshes via `Meshes/_New` + move (§5.2).
- Positions computed from old values after the user moved components by hand → re-read right before computing (§6.4).
- Testing on an older placed copy showed old, wrong values (e.g. a diagonal cable) → always check on a freshly placed copy.
- `GA_Build_<B>` created with the wrong parent (`GameplayAbilityBase`) → `BlueprintTools.set_parent` to `BP_BuildBuildingBase_C` (§6.7).
- Crane cable: diagonal (end treated as cable-relative; it is root-relative), invisible (exactly vertical, or only 2 cm off), gap at the top (start beside the model's rope piece) → §6.8.
- MCP argument names that tripped: `BlueprintTools.create` takes `folder_path` / `asset_name`; `remove_from_scene` takes `actor` (one); `StartPIE` playMode is `PlayMode_InViewPort`; `CaptureViewport` is in `EditorToolset.EditorAppToolset`; `StaticMeshTools.get_bounds` takes `mesh`; `CaptureAssetImage` takes `assetPath` (string); `AssetTools.write_file` takes `file_path`; `BlueprintTools.set_parent` takes `blueprint` + `parent_class`; `AssetTools` has no `list_assets` (list the folder on disk).
- The interchange material made at import (`M_<Short>_Main_Imported`) still showed referencers after the slots were re-pointed → save the meshes first, then delete it.
- A new `BP_WorkArea_<B>` child's `Mesh` came out WorldStatic → read `BodyInstance` back and fix (§6.7 step 4).
