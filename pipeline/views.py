"""Blender: clean model.glb into clean.blend and render orthographic measuring views."""
import os, sys
import bpy, mathutils

d = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(d, "model.glb"))
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world = mw
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0002); bpy.ops.object.mode_set(mode="OBJECT")
co = [v.co for v in ob.data.vertices]
lo = [min(c[i] for c in co) for i in range(3)]; hi = [max(c[i] for c in co) for i in range(3)]
print("MESH vertices", len(co), "bounds", [round(x, 3) for x in lo], [round(x, 3) for x in hi])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, "clean.blend"))

sc = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.2  # 1000 px per unit at 1200 px
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "TEXTURE"
sc.render.resolution_x = sc.render.resolution_y = 1200; sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = True


def shoot(name, rotation, position):
    cam.location = position
    cam.rotation_euler = rotation
    sc.render.filepath = os.path.join(d, name + ".png")
    bpy.ops.render.render(write_still=True)


h = 1.5707963267948966
shoot("front", (h, 0, 0), (0, -3, 0))  # image right = +X, up = +Z
shoot("side", (h, 0, h), (3, 0, 0))    # image right = +Y, up = +Z
shoot("top", (0, 0, 0), (0, 0, 3))     # image right = +X, up = +Y
