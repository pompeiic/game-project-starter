"""Blender background worker. Reads a local manifest, never user-supplied Python."""
import json
from math import radians
from pathlib import Path
import sys
import bpy
from mathutils import Vector

manifest=Path(sys.argv[-1])
folder=manifest.parent
job=json.loads(manifest.read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
roots=[]
rigs=[]
for i,part in enumerate(job["parts"]):
    f=Path(part["file"])
    before=set(sc.objects)
    if f.suffix.lower()==".glb":
        bpy.ops.import_scene.gltf(filepath=str(f))
    elif f.suffix.lower()==".fbx":
        bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
    elif f.suffix.lower()==".bvh":
        bpy.ops.import_anim.bvh(filepath=str(f),global_scale=.01)
    else:
        raise ValueError("Unsupported file")
    items=[o for o in sc.objects if o not in before]
    if not items:
        raise ValueError("Empty import")
    root=bpy.data.objects.new(f"{i:02} {f.stem}",None)
    sc.collection.objects.link(root)
    for o in items:
        if o.parent is None:
            o.parent=root
    if part["parent"] is not None:
        idx=part["parent"]
        if part["bone"]:
            matches=[r for r in rigs[idx] if part["bone"] in r.data.bones]
            if len(matches)!=1:
                raise ValueError("Expected one armature with requested bone")
            root.parent=matches[0]
            root.parent_type='BONE'
            root.parent_bone=part["bone"]
        else:
            root.parent=roots[idx]
    root.location=part["position"]
    root.rotation_euler=tuple(map(radians,part["rotation"]))
    root.scale=(part["scale"],)*3
    roots.append(root)
    rigs.append([o for o in items if o.type=="ARMATURE"])
sc.frame_set(job["frame"])
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(c) for o in sc.objects if o.type=='MESH' for c in o.bound_box]
if not points:
    raise ValueError("Include at least one visible mesh. A bare skeleton cannot be rendered.")
lo=Vector([min(p[k] for p in points) for k in range(3)])
hi=Vector([max(p[k] for p in points) for k in range(3)])
center=(hi+lo)/2
radius=max((hi-lo).length,.1)
bpy.ops.object.camera_add()
cam=sc.camera=bpy.context.object
cam.data.type="ORTHO"
offset=Vector((-1,1,.8165)).normalized()
cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
cam.location=center+offset*radius*2
cam.data.clip_end=max(100,radius*4)
cam.data.ortho_scale=radius*1.04
bpy.ops.object.light_add(type="SUN",rotation=(-.62,-.54,.12))
bpy.context.object.data.energy=2.8
sc.world=bpy.data.worlds.new("Review")
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.69,.75,.83,1)
sc.render.engine="CYCLES"
sc.cycles.samples=6
sc.cycles.use_denoising=True
sc.render.resolution_x=sc.render.resolution_y=896
sc.render.resolution_percentage=100
sc.render.filepath=str(folder/"preview.png")
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"assembly.blend"))
bpy.ops.render.render(write_still=True)
result={"assembly":folder.name,"scene":str(folder/"assembly.blend"),"preview":str(folder/"preview.png"),
        "bounds_m":list(hi-lo),"bones":[[b.name for r in group for b in r.data.bones] for group in rigs]}
(folder/"result.json").write_text(json.dumps(result),encoding="utf-8")
