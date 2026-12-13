"""Blender: key the clips in <creature>/clips.py, render them and export an animated GLB.

clips.py defines CLIPS = {name: (pose_fn, frame_count, loops)}; pose_fn(t) gets t = 0, 1, 2...
Optional: MATERIAL = {"Metallic": 0.0, "Roughness": 0.48}, STILLS = {name: [frames]}.
Available inside clips.py: rot, move, ease, keys, math, X, Y, Z.
Armature space: the creature faces -Y, +Z is up, +X is its own left.
  rot(bone, (axis, degrees), ...)  rotate about armature-space axes through the bone head
  move(bone, (dx, dy, dz))         offset in armature space
"""
import math, os, runpy, sys
import bpy, mathutils

Q, V = mathutils.Quaternion, mathutils.Vector
d, mode = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=os.path.join(d, "rigged.blend"))
sc = bpy.context.scene
rig = bpy.data.objects["rig"]
ob = [o for o in sc.objects if o.type == "MESH"][0]
pb = rig.pose.bones
rest = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def rot(name, *axis_degrees):
    q = Q()
    for axis, degrees in axis_degrees:
        q = Q(axis, math.radians(degrees)) @ q
    pb[name].rotation_quaternion = rest[name].inverted() @ q @ rest[name]


def move(name, offset):
    pb[name].location = rest[name].inverted() @ V(offset)


def ease(a, b, t):
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t * t * (3 - 2 * t)


def keys(t, table):
    """Smoothly interpolate [(time, value), ...]."""
    if t <= table[0][0]:
        return table[0][1]
    for (t0, v0), (t1, v1) in zip(table, table[1:]):
        if t <= t1:
            return ease(v0, v1, (t - t0) / (t1 - t0))
    return table[-1][1]


spec = runpy.run_path(os.path.join(d, "clips.py"),
                      init_globals=dict(rot=rot, move=move, ease=ease, keys=keys, math=math, X=X, Y=Y, Z=Z))
CLIPS = spec["CLIPS"]


def reset():
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)


for b in pb:
    b.rotation_mode = "QUATERNION"
rig.animation_data_create()
for name, (fn, n, loops) in CLIPS.items():
    action = bpy.data.actions.new(name)
    rig.animation_data.action = action
    last = n + 1 if loops else n
    for f in range(1, last + 1):
        reset()
        fn(f - 1)
        for b in pb:
            b.keyframe_insert("rotation_quaternion", frame=f)
            if not b.parent:
                b.keyframe_insert("location", frame=f)
    action.use_fake_user = True


def use(name):
    action = bpy.data.actions[name]
    rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]


for slot in ob.material_slots:
    tree = slot.material.node_tree
    shader = tree.nodes["Principled BSDF"]
    for socket, value in spec.get("MATERIAL", {}).items():
        for link in list(shader.inputs[socket].links):
            tree.links.remove(link)
        shader.inputs[socket].default_value = value

sc.render.engine = "BLENDER_EEVEE"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.09, 0.11, 0.15, 1); bg.inputs[1].default_value = 1.6
ground = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, ground - 0.001))
floor = bpy.context.object
mat = bpy.data.materials.new("floor"); mat.use_nodes = True
shader = mat.node_tree.nodes["Principled BSDF"]
shader.inputs["Base Color"].default_value = (0.045, 0.042, 0.040, 1); shader.inputs["Roughness"].default_value = 0.95
floor.data.materials.append(mat)
for rotation, energy, color in (((48, 0, -35), 4.0, (1.0, 0.94, 0.86)), ((65, 0, 75), 1.4, (0.7, 0.8, 1.0)),
                                ((-55, 0, 25), 3.0, (1.0, 0.75, 0.55))):
    light = bpy.data.lights.new("s", "SUN"); light.energy = energy; light.color = color; light.angle = math.radians(8)
    o = bpy.data.objects.new("s", light); sc.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rotation]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 70
sc.render.resolution_x, sc.render.resolution_y = 1280, 960
sc.render.fps = 30


def frame_camera(n):
    """One fixed three-quarter camera that keeps every pose of the clip in frame."""
    az, el = math.radians(-38), math.radians(9)
    back = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.rotation_euler = (-back).to_track_quat("-Z", "Y").to_euler()
    points = []
    for f in range(1, n + 1, 3):
        sc.frame_set(f)
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        points += [ev.matrix_world @ me.vertices[i].co for i in range(0, len(me.vertices), 23)]
        ev.to_mesh_clear()
    R = cam.rotation_euler.to_matrix()
    right, up = R @ X, R @ Y
    centre = (V([min(p[i] for p in points) for i in range(3)]) + V([max(p[i] for p in points) for i in range(3)])) / 2
    tx = 18 / cam.data.lens * 0.92
    ty = tx * sc.render.resolution_y / sc.render.resolution_x
    dist = 3.0
    for _ in range(7):
        xs = [((p - centre).dot(right), (p - centre).dot(up), (p - centre).dot(back)) for p in points]
        u = [x / (dist - z) for x, y, z in xs]; v = [y / (dist - z) for x, y, z in xs]
        centre = centre + right * (max(u) + min(u)) / 2 * dist + up * (max(v) + min(v)) / 2 * dist
        xs = [((p - centre).dot(right), (p - centre).dot(up), (p - centre).dot(back)) for p in points]
        dist = max(z + max(abs(x) / tx, abs(y) / ty) for x, y, z in xs)
    cam.location = centre + back * dist


for name, (fn, n, loops) in CLIPS.items():
    use(name)
    frame_camera(n)
    out = os.path.join(d, "frames", name)
    os.makedirs(out, exist_ok=True)
    if loops:
        open(os.path.join(out, "loop"), "w").close()
    default = [1 + n * i // 4 for i in range(4)]
    for f in (spec.get("STILLS", {}).get(name, default) if mode == "stills" else range(1, n + 1)):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)

if mode == "full":
    bpy.data.objects.remove(floor)
    rig.animation_data.action = None
    for name in CLIPS:
        track = rig.animation_data.nla_tracks.new(); track.name = name
        strip = track.strips.new(name, 1, bpy.data.actions[name])
        if bpy.data.actions[name].slots:
            strip.action_slot = bpy.data.actions[name].slots[0]
    reset()
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); rig.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, os.path.basename(d) + "_animated.glb"), export_format="GLB",
                              use_selection=True, export_animation_mode="NLA_TRACKS")
    print("DONE export")
