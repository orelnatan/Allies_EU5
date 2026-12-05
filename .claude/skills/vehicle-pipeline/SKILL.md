---
name: vehicle-pipeline
description: Creating RTS vehicles — TripoAI generation settings, segmentation, and producing the four damage-state meshes (Brand New, Light damage, Heavy damage, Skeleton/wreck) in Blender via MCP, then bringing them into Unreal on one unit Blueprint. Use for any new vehicle (tank, truck, jeep, dozer…) or damage-state work.
---

# Vehicle pipeline

**Sources of truth:** `Content/Workflows/Generate units in TripoAI - Vehicles.md` (generation) and `Content/Workflows/Create units state versions - Vehicles.md` (damage states). Read them for the full wording. Summary below.

## 1. Generate (done by the user in TripoAI)
- Write the prompts for multiview images (front/side/back/top of the vehicle, WW2-accurate, RTS-readable silhouette).
- TripoAI: **Multiview to 3D → Model tab → HD Model**. Geometry & Texture: **Texture 4K, Triangles 12,000**. Leave the rest default.
- Segmentation tool, then export to the Desktop. That export is the **"Brand New"** state.

## 2. Damage states (AI in Blender via MCP)
Each state is a **duplicate of the previous one**, never re-made from scratch:
`Brand New → Light → Heavy → Skeleton`.
Across all states, keep **part names, origins/pivots, UVs and hierarchy identical**, so the game can swap meshes on one Blueprint. Metallic and normal maps are shared.

| State | Mesh | Paint / roughness |
|---|---|---|
| **Light** (from Brand New) | No subdivision. Shallow dents, small bent panels, one smashed or missing light. Still driveable. | Keep the camo. Short tan scratch ticks and dark impact specks, scattered (not stripes or a grid). Light dirt. Roughness raised only on the chips. |
| **Heavy** (from Light) | Subdivide only large panels. Real dents, bent metal, cuts, scorch craters readable from the RTS camera. May delete 1–2 wheels or running gear (put a couple back if a whole side goes missing). Looks immobilized. | Keep the scratches. Add blotchy orange rust and dark soot in organic patches (redo if it looks stamped or ruler-straight). Original paint still dominates. Broader dull areas. |
| **Skeleton** (from Heavy) | Burnt-out wreck, still recognizable. Blow off or slump a main moving part (turret, hood, cab). Cut a real hole in the deck or engine bay. Cave in a big body section. Open hatches. Delete more wheels and fenders, but keep the silhouette. | Darken and desaturate everything (char), keep rust and soot, no fresh-paint read. Dirtier, even dullness. |

Export **one FBX per state**, same pivots, and texture paths relative (`//Textures/...`).

## 3. Unreal
- Unit Blueprint from `BP_VehicleUnitBase` (see the `rts-template` skill). Import is done by the user, then wire-up goes through the `allies-unreal` skill.
- Health-based mesh swapping between the states is Blueprint logic: make it its own roadmap step (event graph).

## Open questions (resolve with the user, then record here)
- Blender folder convention for units (likely `...\RTS_Project\Factions\<Faction>\Units\Vehicles\<Name>\`).
- Mesh/Blueprint naming for the states (e.g. `SM_<Name>_New/_Light/_Heavy/_Wreck`).
- Scale standard for vehicles (the building doc §2.1 has the building standard).
