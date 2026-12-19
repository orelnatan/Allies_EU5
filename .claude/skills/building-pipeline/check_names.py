# Allies – building .blend name check (read-only; changes nothing).
# Rule (doc §0.2): one name everywhere. Every object, mesh, material, image and texture
# file carries the building's faction short code (USBHQ, USSD, later RUBHQ, GEBHQ ...).
#
# Run headless, Blender closed or the file not open:
#   "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b <B>.blend --python check_names.py -- <Short>
#   e.g.  ... -b USSupplyDepot.blend --python check_names.py -- USSD
# <B> (PascalCase base name) is taken from the file name. Prints "NAMES OK" or one "NAMES BAD" line per problem.
# Also fails if the building has a body but no hidden SM_<B>_Placeholder object (doc §3.4).
import bpy, os, re, sys

short = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else None
B = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
if not short:
    print('NAMES BAD pass the short code after --, e.g. -- USSD'); raise SystemExit

ok_obj = [
    rf'^SM_{short}_[A-Z][A-Za-z0-9]*(_[A-Za-z0-9]+)*$',            # body + parts: SM_USSD_Body, SM_USBHQ_Door_L,
                                                                  # damage states: SM_USBHQ_Body_Damaged / _Heavily
    rf'^UCX_SM_{short}_[A-Z][A-Za-z0-9]*(_[A-Za-z0-9]+)*_\d\d$',   # collision of a part
    rf'^SM_{B}_(Placeholder|Rubble)$',                            # merged work-area mesh, merged rubble (doc §0.5)
    rf'^UCX_SM_{B}_(Placeholder|Rubble)_\d\d$',
    r'^SOCKET_[A-Z][A-Za-z0-9]*(_[A-Za-z0-9]+)*$',                # sockets (empties): SOCKET_Door, SOCKET_FX_Fire_01
    rf'^{short}_Original_Backup$',                                # hidden, never exported
]
# Shared damage set (doc §0.5): one for all buildings, textures in SourceArt\Shared\BuildingDamage\Textures\
shared_tex = '//../../../../Shared/BuildingDamage/Textures/'
bad = []
dup = re.compile(r'\.\d{3}$')
for o in bpy.data.objects:
    if o.type in ('LIGHT', 'CAMERA'):
        continue
    if dup.search(o.name) or not any(re.match(p, o.name) for p in ok_obj):
        bad.append(f'object {o.name}')
    if o.type == 'MESH' and o.data.users == 1 and o.data.name != o.name:
        bad.append(f'mesh data {o.data.name} (object {o.name}; should match)')
# Every building .blend keeps its merged placeholder as a hidden object (doc §3.4, the user's rule
# 2026-12-19): the FBX in Export\ is temporary, so without the object the placeholder exists only in Unreal.
if f'SM_{short}_Body' in bpy.data.objects and f'SM_{B}_Placeholder' not in bpy.data.objects:
    bad.append(f'missing object SM_{B}_Placeholder (merged body + parts, hidden; doc 3.4)')
for m in bpy.data.materials:
    if m.users and (dup.search(m.name) or not re.match(rf'^M_({short}|BuildingDamage)_[A-Z][A-Za-z0-9]*$', m.name)):
        bad.append(f'material {m.name}')
for i in bpy.data.images:
    if i.source != 'FILE' or not i.users:
        continue
    f = bpy.path.basename(i.filepath)   # not os.path: ntpath reads //Textures/x as a UNC share and returns ''
    shared = i.name.startswith('T_BuildingDamage_')
    if dup.search(i.name) or not re.match(rf'^T_({short}|BuildingDamage)_[A-Za-z0-9]+_[A-Za-z]+$', i.name):
        bad.append(f'image {i.name}')
    if os.path.splitext(f)[0] != i.name:
        bad.append(f'texture file {f} (image {i.name}; should match)')
    want = shared_tex if shared else '//Textures/'
    if not i.filepath.replace('\\', '/').startswith(want):
        bad.append(f'texture path {i.filepath} (must be {want}...)')
    elif not os.path.isfile(bpy.path.abspath(i.filepath)):
        bad.append(f'texture missing {i.filepath}')
# Unreal's FBX importer skips any node whose name CONTAINS these letters (treats it as collision;
# FbxFactory.cpp ~140). Not an error here (the user keeps the real names, doc §0.2), but the export
# must use temporary safe node names (doc §4.2 step 4) or Unreal imports nothing.
reserved = ('UCX', 'UBX', 'USP', 'UCP', 'MCDCX')
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.endswith('_Original_Backup'):
        continue
    rest = o.name[4:] if o.name.startswith('UCX_') else o.name
    hit = [r for r in reserved if r in rest]
    if hit:
        print('NAMES NOTE fbx-reserved', o.name, 'contains', hit, '-> export with temporary names (doc 4.2 step 4)')
for b in bad:
    print('NAMES BAD', b)
print('NAMES OK' if not bad else f'NAMES {len(bad)} problem(s) in {B}.blend')
