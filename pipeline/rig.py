"""Blender: build the armature from <creature>/skeleton.py and skin the mesh.

skeleton.py defines BONES = {name: (head, tail, parent_or_None)} and, optionally,
fix_weights(obj, set_only) where set_only(vertex_index, {bone: weight}) overrides a vertex.
"""
import os, runpy, sys
import bpy, mathutils

V = mathutils.Vector
d = sys.argv[sys.argv.index("--") + 1]
spec = runpy.run_path(os.path.join(d, "skeleton.py"))
B = spec["BONES"]
bpy.ops.wm.open_mainfile(filepath=os.path.join(d, "clean.blend"))
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

arm = bpy.data.armatures.new("rig"); rig = bpy.data.objects.new("rig", arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for n, (h, t, _) in B.items():
    e = arm.edit_bones.new(n); e.head = V(h); e.tail = V(t)
for n, (_, _, parent) in B.items():
    if parent:
        arm.edit_bones[n].parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")


def seg_dist(p, h, t):
    s = t - h
    k = max(0.0, min(1.0, (p - h).dot(s) / s.length_squared))
    return (p - (h + s * k)).length


def set_only(i, weights):
    for g in list(ob.data.vertices[i].groups):
        ob.vertex_groups[g.group].remove([i])
    for n, w in weights.items():
        if w > 0:
            (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([i], w, "REPLACE")


# Automatic weights can leave loose parts bare: give those their two nearest bones.
unweighted = [v.index for v in ob.data.vertices if sum(g.weight for g in v.groups) < 1e-4]
segs = {n: (V(h), V(t)) for n, (h, t, _) in B.items()}
for i in unweighted:
    p = ob.data.vertices[i].co
    near = sorted((seg_dist(p, *segs[n]), n) for n in segs)[:2]
    w = [1.0 / (dist + 0.004) ** 4 for dist, _ in near]
    set_only(i, {n: wi / sum(w) for wi, (_, n) in zip(w, near)})
print("RIG bones", len(B), "vertices needing the nearest-bone fallback", len(unweighted), "of", len(ob.data.vertices))

if "fix_weights" in spec:
    spec["fix_weights"](ob, set_only)

bpy.context.view_layer.objects.active = ob
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)  # glTF limit
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, "rigged.blend"))
