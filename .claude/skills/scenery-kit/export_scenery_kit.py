# Export a faction construction-scenery kit from Blender to one FBX per piece.
# Run inside ConstructionKit_<Faction>.blend (Text Editor > Run Script, or via the Blender MCP).
#
# What it does, per object in the KIT_<Faction> collection:
#   - skips objects with custom property export = False (e.g. the CraneCable reference strip)
#   - copies the mesh and scales it into a 100 cm box using the object's custom property
#     mould_cm = (x, y, z) (the design size in cm); pivot = box centre
#     (exception: the hook, whose pivot is moved to its top eye, so it hangs from the cable)
#   - adds SOCKET_<Name> empties (Unreal reads them as static-mesh sockets)
#   - exports Export/<SM_Scenery<Faction>_Piece>.fbx (FBX settings of the building pipeline, Unit Scale 1.0)
#   - deletes the temporary copy and its sockets BEFORE the next piece
#     (otherwise a second SOCKET_Cable becomes SOCKET_Cable.001 in the FBX)
# The working models are never modified. The .blend is saved at the end.
import bpy, os, shutil
from mathutils import Vector

FACTION = os.path.splitext(os.path.basename(bpy.data.filepath))[0].replace('ConstructionKit_', '')
KIT = 'KIT_' + FACTION
EXP_DIR = os.path.join(os.path.dirname(bpy.data.filepath), 'Export')
os.makedirs(EXP_DIR, exist_ok=True)

# Socket positions in DESIGN space (cm, object local, before normalising). Adjust per kit
# if a faction's tower/trolley/hook/cab has other proportions.
SOCKETS = {
    'CraneTower':   {'Slew':  (0, 0, 927 / 2)},   # top of the tower: slew ring
    'CraneTrolley': {'Cable': (0, 0, -22)},       # under the trolley: cable start
    'CraneHook':    {'Cable': (0, 0, 30)},        # hook eye: cable end
    'CraneCab':     {'Mount': (0, 0, 95)},        # cab roof: mount point
}
PIVOT_SHIFT = {'CraneHook': (0, 0, 30)}           # hook pivot = its top eye

FBX = dict(use_selection=True, object_types={'MESH', 'EMPTY'}, global_scale=1.0,
           apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
           bake_space_transform=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True,
           use_mesh_modifiers=True, colors_type='LINEAR', prioritize_active_color=True, path_mode='RELATIVE',
           embed_textures=False, add_leaf_bones=False, bake_anim=False, use_custom_props=False)

sc = bpy.context.scene
done = []
for src in list(bpy.data.collections[KIT].objects):
    if src.type != 'MESH' or src.get('export', True) is False:
        continue
    piece = src.name.replace('SM_Scenery' + FACTION + '_', '').replace('SM_Scenery_', '')   # SM_SceneryUSA_Barrel -> Barrel
    m = Vector(src['mould_cm'])
    k = Vector((100 / m.x, 100 / m.y, 100 / m.z))
    shift = Vector(PIVOT_SHIFT.get(piece, (0, 0, 0)))

    tmp = bpy.data.collections.new('TMP_Export')
    sc.collection.children.link(tmp)
    me = src.data.copy()
    for v in me.vertices:
        c = v.co - shift
        v.co = Vector((c.x * k.x, c.y * k.y, c.z * k.z))
    final = src.name
    src.name = final + '__work'                      # free the name: the FBX object must carry the asset name
    o = bpy.data.objects.new(final, me)
    tmp.objects.link(o)
    kids = []
    for sname, p in SOCKETS.get(piece, {}).items():
        e = bpy.data.objects.new('SOCKET_' + sname, None)
        c = Vector(p) - shift
        e.location = (c.x * k.x, c.y * k.y, c.z * k.z)
        e.parent = o
        tmp.objects.link(e)
        kids.append(e)

    path = os.path.join(EXP_DIR, final + '.fbx')
    if os.path.exists(path):
        shutil.copy2(path, path.replace('.fbx', '_backup_prev.fbx'))
    bpy.ops.object.select_all(action='DESELECT')
    for x in [o] + kids:
        x.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, **FBX)
    done.append((final, sum(len(pl.vertices) - 2 for pl in me.polygons), [e.name for e in kids]))

    for x in kids + [o]:
        bpy.data.objects.remove(x)
    bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp)
    src.name = final

bpy.ops.wm.save_mainfile()
for d in done:
    print(d)
print('Delete Export/*_backup_prev.fbx once the import in Unreal is verified.')
