---
name: building-pipeline
description: Turning a building 3D model into a working RTS building — Blender segmentation, pivots, scale, collision (UCX) and sockets, FBX export, Unreal import, PBR materials, ISM-mode Blueprint, Nanite, verification, and door/part animation. Use for any new building, or when fixing or re-exporting an existing one (Command Center, Barracks, Supply Center, War Factory, …).
---

# Building pipeline (Blender → Unreal)

**The source of truth is** `Content/Workflows/Building Pipeline – Blender → Unreal.md` (Steps 0–6 + Pitfalls). Read the step you're working on from it. Don't work from memory. This skill adds the session routine and lessons not yet in the doc.

## Routine
1. **Ask the user first** (the doc requires it): which parts move and how, whether doors let units in/out, whether there is a flag/cloth.
2. Present the roadmap using the doc's steps, with event-graph or animation logic as separate steps. **Wait for the OK.**
3. Blender work goes through the `blender` MCP (`execute_blender_code`, `look`). Check `get_scene_info` first and the file path (`bpy.data.filepath`).
4. **Step 5 (import) is done by the user.** Give exact import instructions and wait.
5. Unreal work goes through the `unreal-engine` MCP (see the `allies-unreal` skill). Template rules (ISM mode, `AdditionalISMNames`, capsule) are in the doc §6.4 and the `rts-template` skill.
6. Finish with the doc's §6.7 report and a screenshot.

## Paths
- Blender side: `C:\Users\Orel Natan\Desktop\RTS_Project\Factions\<Faction>\Buildings\<BuildingName>\` (the `.blend`, the `SM_<Building>.fbx`, `Textures\`, `Origin\`).
  The Command Center's working folder is currently `US_Command_Center - 200K TRG`.
- Unreal side: `/Game/Factions/<Faction>/Buildings/<BuildingName>/`.

## Lessons not yet in the doc (fold them into the doc when the user agrees)
- **Texture paths must be relative** (`//Textures/<file>`). Absolute paths broke when the folder was renamed, and everything rendered pink. Check at the start of every Blender session:
  `[(i.name, i.filepath, os.path.exists(bpy.path.abspath(i.filepath))) for i in bpy.data.images]`
- Command Center doors (`SM_CC_Door_L` / `_R`) are sliding panels parented to `SM_CC_Body`, with their pivot at the bottom edge. They meet at X = −36.4. Open = slide ±(their width) along Blender X, which is actor ±Y in Unreal after BodyYaw +90. The original closed positions are stored as the custom property `closed_loc`.
- In Blender, move parented parts via `matrix_world` (world-space deltas), not `location`.
