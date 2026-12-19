---
name: vehicle-pipeline
description: Creating RTS vehicles — TripoAI generation settings, segmentation, and producing the four damage-state meshes (Pristine, Damaged, Heavily, Wreck — industry names, same as buildings but Wreck instead of Rubble) in Blender via MCP, then bringing them into Unreal on one unit Blueprint. Use for any new vehicle (tank, truck, jeep, dozer…) or damage-state work.
---

# Vehicle pipeline

**Sources of truth:** `Content/Workflows/Generate units in TripoAI - Vehicles.md` (generation) and `Content/Workflows/Create units state versions - Vehicles.md` (damage states). Read them for the full wording. Summary below.

## 1. Generate (done by the user in TripoAI)
- Write the prompts for multiview images (front/side/back/top of the vehicle, WW2-accurate, RTS-readable silhouette).
- TripoAI: **Multiview to 3D → Model tab → HD Model**. Geometry & Texture: **Texture 4K, Triangles 12,000**. Leave the rest default.
- Segmentation tool, then export to the Desktop. That export is the **Pristine** state.

## 2. Damage states (AI in Blender via MCP)
**Names (industry standard, agreed 2026-12-17, same as buildings):** `Pristine → Damaged → Heavily → Wreck`. Buildings end in Rubble, vehicles in **Wreck**. Pristine, Damaged and Heavily are the living vehicle; Wreck is what stays after it dies.
Each state is a **duplicate of the previous one**, never re-made from scratch.
Across all states, keep **part names (plus the state suffix), origins/pivots, UVs and hierarchy identical**, so the game can swap meshes on one Blueprint. Metallic and normal maps are shared.
- Mesh names: Pristine has no suffix (`SM_<Short>_Hull`); the others add the state (`SM_<Short>_Hull_Damaged`, `_Heavily`, `_Wreck`). One `.blend` per vehicle, one collection per state (`<Short>_Pristine`, `<Short>_Damaged`, …), like buildings (building doc §0.5). The vehicle short code and folder are still open (below).

| State | Mesh | Paint / roughness |
|---|---|---|
| **Damaged** (from Pristine) | No subdivision. Shallow dents, small bent panels, one smashed or missing light. Still driveable. | Keep the camo. Short tan scratch ticks and dark impact specks, scattered (not stripes or a grid). Light dirt. Roughness raised only on the chips. |
| **Heavily** (from Damaged) | Subdivide only large panels. Real dents, bent metal, cuts, scorch craters readable from the RTS camera. May delete 1–2 wheels or running gear (put a couple back if a whole side goes missing). Looks immobilized. | Keep the scratches. Add blotchy orange rust and dark soot in organic patches (redo if it looks stamped or ruler-straight). Original paint still dominates. Broader dull areas. |
| **Wreck** (from Heavily) | Burnt-out wreck, still recognizable. Blow off or slump a main moving part (turret, hood, cab). Cut a real hole in the deck or engine bay. Cave in a big body section. Open hatches. Delete more wheels and fenders, but keep the silhouette. | Darken and desaturate everything (char), keep rust and soot, no fresh-paint read. Dirtier, even dullness. |

Export **one FBX per state**, same pivots, and texture paths relative (`//Textures/...`).

## 3. Unreal
- Unit Blueprint from `BP_VehicleUnitBase` (see the `rts-template` skill). Import is done by the user, then wire-up goes through the `allies-unreal` skill.
- Health-based mesh swapping between the states is Blueprint logic: make it its own roadmap step (event graph).
- **FBX-reserved letters (2026-12-19):** Unreal's FBX importer skips any object whose name **contains** `UCX`, `UBX`, `USP`, `UCP` or `MCDCX` (treated as collision), so the import "produces no assets". Check every unit name before adopting it (e.g. a `US` + `P…` code such as a "USP…" vehicle). If it hits, keep the real names and export with temporary safe names (`USP` → `US_P`), then rename the assets after import: building doc §0.2 ⚠ and §4.2 step 4.
- **Heavy unit flag:** every vehicle needs `bResistPush = true` on its `MassActorBindingComponent` (set on `BP_VehicleUnitBase` **and** on the child, because a child keeps its own value; compile, save, check in PIE). Then infantry steps aside for it, and a parked vehicle holds when another vehicle drives into it (our separation rule, see `upstream-update` §4). Without it, vehicles hop/float aside when touched.
- **Turret, gun pitch, recoil, body sway:** the template can animate these inside one mesh through the material (`MassActorBindingComponent` → `VertexTurret`, `VertexTurrets3D`, `VertexAim`, `BodySway`, added 2026-12-11). Check that option before building our own turret logic for the Sherman or other tanks. Flamethrower vehicles: `AUnitBase::Flamethrower`.

## Scale standard (agreed 2026-12-11)
**Units use *Generals: Zero Hour* game sizes, approved by eye, not real-world sizes (1 Unreal unit = 1 cm).**
- Zero Hour compresses vehicles: a main battle tank is about dozer-sized, and class shows as a step in size.
- Real size was tested the same day and rejected by the user as "way too big": dozer ×1.2 → 4.1 m, and Sherman hull ×4.6 → 4.0 m.
- Buildings are sized around the units (building doc §2.1 "Scale standard").

| Class | Approved example (Blueprint, mesh component scale) | Game size | Zero Hour equivalent |
|---|---|---|---|
| Soldier | Glados (`CharacterMesh0` ×0.8, capsule 75) | ≈ 1.45 m tall | infantry |
| Dozer / worker | `BP_Caterpillar_D7_Dozer` (`StaticMesh` ×3.5, capsule 100) | **≈ 3.4 m long** | dozer |
| **Medium / main tank** | `BP_Sherman_M4` (`Sherman_Hull` ×3.5; turret, BowMG and gun hang under the hull; capsule 100) | **≈ 3.0 m long**, slightly smaller than the dozer, approved | Battlemaster / Crusader |
| **Heavy tank** | Tiger, King Tiger, Pershing, IS-2 (to come) | **≈ 4.0 m long** (the Sherman tested at hull ×4.6 looked right for this class) | Overlord |
| Light vehicles (jeep, truck) | to come | smaller than or about the dozer; decide by eye | Humvee / supply truck |

- **Size a new vehicle by its class** from the table. Model it in Blender at that size, in cm, so it comes in at scale 1.
- If a mesh is already imported, set the size inside the unit Blueprint:
  - the mesh component's scale
  - every offset × the same factor: the mesh location, the `ISMComponent` location, the capsule (half-height before radius when growing, radius first when shrinking), the health bar and the timer.

  Don't use the actor scale.
- **Measure, then confirm by eye:** mesh bounds × component scale. The user judges the final size in PIE next to the dozer.
- After changing Blueprint defaults: compile, save (check the file time), then check a **newly spawned** unit. Units placed in a map keep their own old component values.
- Only the Sherman's BrandNew (Pristine) meshes matter; its damage-state meshes will be deleted and remade.
- Infantry may later get a small readability boost (×1.1–1.2); decide that with real infantry gameplay.
- **Future unit types** (ships, submarines, aircraft, large "Overlord"-type units): use the same method.
  1. Pick the Zero Hour class it plays.
  2. Start from the nearest reference above.
  3. Compress big real objects (ships, bombers) much more than tanks, so they stay readable in the ≈ 55 m camera view.
  4. Have the user confirm by eye in PIE.

  Record each approved size in the table above.
- The camera the sizes were judged with: FOV 40°, tilt −55°, arm 7500 start/max, 4000 min (building doc §2.1).

## Open questions (resolve with the user, then record here)
- Blender folder convention for units (likely `<Repo>\SourceArt\Factions\<Faction>\Units\Vehicles\<Name>\`, `.blend` + `Textures\` only, like buildings). Note: the D7's old segmented `.blend` was in a Desktop `Draft` folder that the user dropped on 2026-12-16, so D7 Blender work would start again from Tripo.
- Vehicle base/short names (the `<Short>` code, e.g. for the Sherman) and the rest of the unit naming. The state suffixes are settled (§2: none / `_Damaged` / `_Heavily` / `_Wreck`).
