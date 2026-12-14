import bpy, sys, math, mathutils
glb, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
print("OBJECTS", len(meshes), "BBOX_m", [round(x, 4) for x in lo], [round(x, 4) for x in hi])
tw = bpy.data.objects.get("Glulam posts E-PST")
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1400, 900
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.88, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 4.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-140)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
def shot(loc, tgt, lens, name):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out + name; bpy.ops.render.render(write_still=True)
shot((1.35, -0.75, 0.62), (0.40, 0.18, 0.16), 32, "_overall.png")
shot((0.62, -0.42, 0.40), (0.14, 0.12, 0.27), 35, "_tower.png")
for o in meshes:
    if "glass" in o.name.lower() or "C-WAL" in o.name or "cladding" in o.name.lower() or "PV band" in o.name: o.hide_render = True
shot((0.62, -0.42, 0.40), (0.14, 0.12, 0.27), 35, "_frame.png")
