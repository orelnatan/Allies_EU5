---
name: scenery-kit
description: Faction looks for the construction-site scenery in Allies — how the USA kit was made (Phase 3b, 2026-12-09) and the step-by-step recipe to give another faction (Germany, Japan, Russia, Britain) its own scenery kit: the 16-piece list and design sizes, Blender modelling at real size + normalised 100 cm export with SOCKET_ empties, the texture atlas and shared Common textures, the tiling / masked / cable master materials and their instances, Unreal import settings and folders, the faction child Blueprint BP_ConstructionScenery_<Faction> with its Kit slots, pointing a building's site at it (SceneryClass), and every pitfall found. Use when creating or changing a faction scenery kit, re-exporting a kit piece, adding a new kit piece, fixing a scenery mesh/material/socket/texture, or when a site shows the wrong faction look or plain engine shapes.
---

# Faction scenery kits (construction-site look per faction)

Built 2026-12-09 for the USA (Phase 3b of the construction sites). The **logic** lives in `BP_ConstructionSceneryBase` (see the `construction-site` skill); a faction kit only supplies **meshes + materials**. A new faction needs **no graph work at all**.

## How it fits together
```
BP_Construction_<Building>  (site, child of BP_ConstructionUnitBase)
   └─ Class Default "SceneryClass" ─► BP_ConstructionScenery_<Faction>  (child of BP_ConstructionSceneryBase)
                                        └─ Class Defaults "Kit": 16 meshes + KitCableMaterial
BP_ConstructionSceneryBase.BuildLayoutFromSize ─► ApplyKit (first call)
   ApplyKitPiece(Component, Mesh): if Mesh valid → SetStaticMesh + clear material overrides on slots 0/1
                                   (so the mesh's own MIs show)
   ApplyKitCable: if KitCableMaterial valid → CraneCableSim material
```
- An empty Kit slot keeps the base component's engine shape (cube/cylinder) with the default material — that's what a site shows if `SceneryClass` is left at the base class.
- Layout, rise/sink, crane animation, hook/cable behaviour and all sizes come from the base and work for every kit.
- **Kit = look, site = layout (since 2026-12-11):** which parts show, which pile types, how many props, the sizes and the variety come from each site's `SceneryLayout` (`S_SceneryLayout`, applied by `ApplyLayout` at spawn; see `construction-site`). So a kit never needs a per-building child (`BP_ConstructionScenery_<Faction>_<Building>` is not used), and its own "Scenery" size values only matter for the editor preview. A new kit must still have meshes for all 6 pile types, because any site may allow any type.

## Folders and names
**One name everywhere (since 2026-12-16, same rule as the building doc §0.2):** a kit piece has the same name in the `.blend` (object and mesh data), the FBX and Unreal, and the faction is always in it:
- kit pieces: `SM_Scenery<Faction>_<Piece>`
- faction materials: `M_Scenery<Faction>[_<Variant>]` in Blender, `MI_Scenery<Faction>[_<Variant>]` in Unreal
- faction textures (image and file): `T_Scenery<Faction>_{BC,N,ORM}`
- only faction-free shared things use `Common` instead of the faction (`T_SceneryCommon_*`, `M_SceneryCommon`, `MI_SceneryCommon*`).

Name a new faction's kit like this from the first copy; never rename in Unreal only. Helper objects that are never exported (`REF_*`, `LBL_*`) are exempt.

| What | Where |
|---|---|
| Blender working file (in the repo since 2026-12-16) | `<Repo>\SourceArt\Factions\<Faction>\ConstructionScenery\ConstructionKit_<Faction>.blend` + `Textures\T_Scenery<Faction>_{BC,N,ORM}.png`. `Export\` is temporary (git ignores it). |
| Shared (all factions) Blender textures | `<Repo>\SourceArt\Shared\ConstructionScenery\T_SceneryCommon_{BC,N,ORM}.png` (flat, no `Common\Textures` level since 2026-12-16) |
| Source photos the sheets were made from | **Not kept** (deleted 2026-12-16; no kit piece uses them). Free Poly Haven 4K downloads, `polyhaven.com/a/<name>`. Common sheet: `hessian_230`, `plank_flooring_03`, `raw_plank_wall`, `red_brick`, `rough_concrete`. USA sheet: `metal_plate_02`, `rusty_metal_02`. Put them back in a `Sources\` folder next to the sheet only when remaking a sheet. The 7 leftover source materials in the kit `.blend` show missing textures until then; harmless. |
| Faction meshes | `/Game/Factions/<Faction>/ConstructionScenery/Meshes/SM_Scenery<Faction>_<Piece>` (e.g. `SM_SceneryUSA_Barrel`; faction in the name since 2026-12-16 so kits never clash) |
| Faction textures | `/Game/Factions/<Faction>/ConstructionScenery/Textures/T_Scenery<Faction>_{BC,N,ORM}` |
| Faction material instances | `/Game/Factions/<Faction>/ConstructionScenery/Materials/MI_Scenery<Faction>*` |
| Faction scenery Blueprint | `/Game/Factions/<Faction>/ConstructionScenery/BP_ConstructionScenery_<Faction>` |
| Shared masters (generic, no faction textures) | `/Game/Assets/ConstructionScenery/Materials/M_Scenery_{Opaque,Masked,Cable}` |
| Shared textures (wood, brick, sandbag, concrete) | `/Game/Assets/ConstructionScenery/Textures/T_SceneryCommon_{BC,N,ORM}` |
| Shared-texture MIs (used by every kit) | `MI_SceneryCommon`, `MI_SceneryCommon_ScaffoldPlank` in `/Game/Assets/ConstructionScenery/Materials/` (moved there 2026-12-16; no faction in the name, every kit reuses them) |

Texture paths inside the `.blend` must be **relative** (`//Textures/...`, `//..\..\..\Shared\ConstructionScenery\...`). Re-importing exported FBX files into the kit `.blend` for a check creates duplicate image entries (`T_SceneryUSA_BC.001`…) with absolute paths: delete those imports afterwards (fixed once on 2026-12-16).

## The 16 pieces (design size in cm, how the layout uses them)
Model each piece at its **real design size**; the export normalises it. Budget is low-poly (USA kit: 8–240 trg per piece). Mould = the box in `REF_Moulds` and the object's custom property `mould_cm`.

| Piece (`SM_Scenery<Faction>_…`) | Mould cm (X,Y,Z) | Layout | Material slots (USA) |
|---|---|---|---|
| FencePanel | 148 × 10 × 140 | stretched along X to each fence segment | 0 wood (Common), 1 barbed wire (faction, **masked**) |
| FencePost | 14 × 14 × 154 | fixed | Common |
| Crate | 100³ | fixed, faction stencil | faction |
| Sandbag | 58 × 34 × 28 | fixed | Common |
| SteelTube | 30 × 30 × 320 | fixed | faction |
| Plank | 320 × 30 × 8 | fixed | Common |
| BrickStack | 100 × 100 × 70 | fixed | Common |
| Barrel | 60 × 60 × 95 | fixed, faction stencil | faction |
| ScaffoldPole | 8 × 8 × 802 | stretched in Z to the scaffold height | faction, tiles along Z |
| ScaffoldPlank | 916 × 60 × 6 | stretched in X around the ring | Common, tiles along X |
| CraneTower | 120 × 120 × 927 | stretched in Z (lattice) | faction **masked**, tiles along Z |
| CraneArm | 1373 × 70 × 70 | stretched in X (lattice) | faction **masked**, tiles along X |
| CraneCounterweight | 240 × 150 × 140 | fixed | 0 faction, 1 Common (concrete) |
| CraneTrolley | 100 × 90 × 45 | fixed | faction |
| CraneHook | 60³ | fixed, **pivot at its top eye** | faction |
| CraneCab | 160 × 140 × 190 | fixed, opaque, glass painted into the atlas | faction |
| *(CraneCable)* | 6 × 6 × 417 | **not exported** (`export = False`); only marks the rope strip in the atlas. The cable is a CableComponent. | — |

**Sockets** (the export adds them as `SOCKET_<Name>` empties; design-space positions in `export_scenery_kit.py`):
- `CraneTower` → `Slew` at the top (0,0,+50 after normalising).
- `CraneTrolley` → `Cable` under the trolley (cable start).
- `CraneHook` → `Cable` at the eye = pivot (0,0,0); the cable end is tied here at runtime.
- `CraneCab` → `Mount` on the roof.

If a faction's crane has other proportions, change the positions in `SOCKETS` before exporting. The Blueprint attaches by component layout, so the sockets are documentation + the cable end point.

## Recipe: a new faction kit (e.g. Germany)
**Plan first, show the user the roadmap, wait for the OK.** One step at a time; renders for review after modelling and after texturing.

1. **Blender file:** copy `ConstructionKit_USA.blend` to `...\Factions\<Faction>\ConstructionScenery\ConstructionKit_<Faction>.blend`, rename the collection `KIT_USA` → `KIT_<Faction>`. `REF_Moulds` (design boxes + a 180 cm human) and `REF_Labels` stay as size references. Check that all image paths are still relative and resolve (`bpy.data.images`, `filepath`).
2. **Re-style the faction pieces** (keep each piece inside its mould, keep the UV layout so the atlas regions still fit): crate and barrel stencils, cab, trolley, hook, counterweight, steel tube, scaffold pole, lattice tower/arm, barbed wire. Common pieces (planks, posts, sandbags, bricks, scaffold planks, fence-panel wood) normally stay as they are — they use the shared Common textures.
3. **Faction atlas:** the Text block `build_usa_atlas` in the `.blend` generates `T_SceneryUSA_{BC,N,ORM}` (4096², PNG, BC sRGB with alpha, N/ORM Non-Color). Duplicate it as `build_<faction>_atlas`, change the colours (`OD` = olive-drab paint), the stencil texts (`U.S.`, `ENGR CORPS`, `No. 7`), the file prefix, the scene key `atlas_<faction>`. Atlas rows (top → bottom, V in `scene['atlas_usa']`): painted metal (400 cm per U), lattice (8 bays per U, alpha = mask), barbed wire (alpha mask), steel tube with clamp bands, **wire rope strip**, then a 1024-high row with crate side, cab panel (window + glass), barrel wrap, barrel top. Keep the row order and sizes and the existing UVs stay valid. Normal maps are **OpenGL** (green up; Poly Haven `nor_gl` sources are flipped once in the script).
4. **Export:** run the Text block / file `export_scenery_kit.py` (a copy lives next to this skill). It exports `Export\SM_Scenery<Faction>_<Piece>.fbx` (the Blender objects carry the same names) for every `KIT_<Faction>` mesh except `export = False`, normalised into a 100 cm box with a centre pivot (hook: pivot at the eye), with sockets, FBX settings of the building pipeline (Unit Scale 1.0, −Z forward, Y up, triangulated, tangents). It never changes the working models. Delete `*_backup_prev.fbx` after the Unreal check.
5. **Import into Unreal (user or MCP):** meshes → `/Game/Factions/<Faction>/ConstructionScenery/Meshes` (Combine Meshes **off**, Auto Generate Collision **off**, Materials: **Do Not Create Material**, Import Textures **off**, scale 1 / Convert Scene on / Force Front X off; then Nanite **off** on each small mesh); textures → `.../Textures`: BC sRGB on (alpha used by the masked master), N `TC_Normalmap` + sRGB off + **no** green flip, ORM `TC_Masks` + sRGB off. Then check per mesh: bounds ≈ 100 cm box (hook: Z 0..−100), the material slot count matches the table, socket names exact (`Cable`, not `Cable.001`) with **rotation 0** (FBX sockets may import with roll −90 — set to 0).
6. **Material instances** (`.../Materials`), parent and parameters:
   - `MI_Scenery<Faction>` ← `M_Scenery_Opaque`: BaseColor/Normal/ORM = faction textures.
   - `MI_Scenery<Faction>_ScaffoldPole` ← `M_Scenery_Opaque`: faction textures, `TileAxisMask (0,0,1)`, `TileByLength 1`.
   - `MI_Scenery<Faction>_Lattice_Tower` ← `M_Scenery_Masked`: faction textures, `TileAxisMask (0,0,1)`, `TileByLength 1`.
   - `MI_Scenery<Faction>_Lattice_Arm` ← `M_Scenery_Masked`: faction textures, `TileAxisMask (1,0,0)`, `TileByLength 1`.
   - `MI_Scenery<Faction>_Wire` ← `M_Scenery_Masked`: faction textures (fence barbed wire).
   - `MI_Scenery<Faction>_WireRope` ← `M_Scenery_Cable`: faction textures **set explicitly**, plus `StripV0/StripV1` if the rope row moved (USA = master defaults 0.46240234375 / 0.47802734375).
   - Reuse `MI_SceneryCommon` / `MI_SceneryCommon_ScaffoldPlank` for Common slots.
   - Assign them to each mesh's material slots (by slot name) and save the meshes.
   - **Always override all three textures** in every MI: the masters' defaults are the Common textures, not a faction's.
7. **Scenery Blueprint:** `BlueprintTools.create` in `/Game/Factions/<Faction>/ConstructionScenery/`, name `BP_ConstructionScenery_<Faction>`, `asset_type` = `/Game/Bases/BP_ConstructionSceneryBase.BP_ConstructionSceneryBase_C`. On its CDO set the 16 `Kit<Piece>Mesh` slots and `KitCableMaterial` (`ObjectTools.set_properties` on `.../BP_ConstructionScenery_<Faction>.Default__BP_ConstructionScenery_<Faction>_C`). Verify the "Scenery" settings inherited (`CraneScale 0.7`, `CraneHeightFactor 0.85`, `ScaffoldHeightFactor 0.5`, `HookFollowSpeed 4`, `HookMaxSwing 20`, …); parent CDO edits made **after** the child exists don't reach it. Add a 2–3 line comment to its EventGraph and construction script (`CommentTools`), e.g. "Faction scenery: all logic in the base; this child only fills the Kit slots". Compile, save.
8. **Point the faction's sites at it:** on every `BP_Construction_<Building>` of that faction set the class default `SceneryClass` = `BP_ConstructionScenery_<Faction>_C` (category Scenery, on `BP_ConstructionUnitBase`), and check its `SceneryLayout` isn't all false/0 (layout recipe in `construction-site`). Save.
9. **Preview (optional):** place a `TMP_` `BP_ConstructionScenery_<Faction>`, tick `bPreviewInEditor`, set `PreviewFootHalf` / `PreviewHeight`, capture the viewport, delete the actor. **Don't save the level.** Outliner folders made for previews are written to disk immediately as `Content/__ExternalObjects__/Maps/...` files — don't create folders for previews, and never commit such a file.
10. **PIE test (user):** place two buildings of that faction side by side (their sites must look different): fence + props at 0 %, scaffold + crane from 5 %, every piece textured (no grey engine shapes), lattice see-through, barbed wire masked, rope textured, hook hangs at the cable end and follows the trolley softly, cab closed, everything sinks at the end. Stop PIE: no Blueprint runtime errors.
11. **Clean up:** temporary Blender collections (`TMP_*`), backup FBX files; then update this skill's "Kits" list and the lessons below (with the user's OK), give the commit message.

## Kits
| Faction | Status | Notes |
|---|---|---|
| USA | done 2026-12-09 | olive drab, "U.S. / ENGR CORPS / No. 7" stencils, used by `BP_Construction_USBaseHeadquarters` |
| Germany, Japan, Russia, Britain | not started | follow the recipe |

## Pitfalls found while making the USA kit
- **Socket name clash:** exporting several pieces in one run with a `SOCKET_Cable` each made the second one `SOCKET_Cable.001` → Unreal socket `Cable.001`. The export script now deletes each piece's empties before the next piece.
- **Material slot missing:** a face with the wrong `material_index` gave the fence panel one slot instead of two (the wire used wood UVs). Before exporting check each object: every slot is used by at least one face (`len({p.material_index for p in obj.data.polygons}) == len(obj.material_slots)`). Re-import in Unreal keeps the old slot count → **delete and import fresh**.
- **Sockets imported with roll −90** → set rotation to 0 in the Static Mesh editor / via the socket subobject (`Mesh:StaticMeshSocket_N`, `RelativeRotation`).
- **Stretched pieces** need world-length tiling: `M_Scenery_Opaque/Masked` multiply U by the instance's world length along `TileAxisMask` (`TransformVector` instance → world) when `TileByLength = 1`. Without it a stretched lattice/pole smears its texture.
- **Masters must stay faction-free:** their default textures are `T_SceneryCommon_*`. An MI that overrides nothing would silently show the defaults (the USA rope MI did before the 2026-12-09 cleanup).
- **Cab glass:** an opaque cab with the window painted into the atlas looks right at RTS distance; a separate translucent glass slot isn't needed.
- **Parent CDO edits don't reach existing children**, and the child's inherited **component** settings can't be changed via MCP (`allies-unreal` lessons). That's why the hook/cable setup is done at runtime in the base (`AttachHookCable`) and kits only change variables.
- **Hook gap / cable swinging alone:** the CableComponent has no damping and kept swinging on its own, separate from the hook. Fixed in the base (see `construction-site`): the cable end is tied to the hook socket at runtime and the hook follows the trolley with a damped lag. A kit's hook only needs its pivot at the eye and the `Cable` socket at (0,0,0).
