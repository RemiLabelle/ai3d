"""Dragon skeleton, measured from front_grid / side_grid / top_grid. Worked example."""
# name: (head, tail, parent). Joint positions measured from the orthographic views; head faces -Y.
BONES = {
    "hips":  ((0, -0.135, -0.100), (0, -0.215, -0.062), None),
    "spine": ((0, -0.215, -0.062), (0, -0.285, 0.000), "hips"),
    "neck1": ((0, -0.285, 0.000), (0, -0.308, 0.085), "spine"),
    "neck2": ((0, -0.308, 0.085), (0, -0.295, 0.165), "neck1"),
    "neck3": ((0, -0.295, 0.165), (0, -0.335, 0.222), "neck2"),
    "head":  ((0, -0.335, 0.222), (0, -0.485, 0.190), "neck3"),
    "jaw":   ((0, -0.385, 0.196), (0, -0.475, 0.143), "head"),
}
tail = [(-0.135, -0.100), (-0.060, -0.140), (0.020, -0.195), (0.110, -0.238), (0.215, -0.246), (0.320, -0.212), (0.410, -0.163), (0.498, -0.172)]
for i in range(len(tail) - 1):
    BONES[f"tail{i+1}"] = ((0, *tail[i]), (0, *tail[i+1]), "hips" if i == 0 else f"tail{i}")

for side, s in (("L", 1), ("R", -1)):
    p = lambda x, y, z: (s * x, y, z)
    def add(n, a, b, parent, own=True):
        BONES[f"{n}.{side}"] = (p(*a), p(*b), parent if not own else f"{parent}.{side}")
    add("wing_up", (0.048, -0.250, -0.005), (0.152, -0.185, 0.090), "spine", False)
    add("wing_fore", (0.152, -0.185, 0.090), (0.202, -0.275, 0.248), "wing_up")
    add("f1a", (0.202, -0.275, 0.248), (0.305, -0.262, 0.318), "wing_fore")
    add("f1b", (0.305, -0.262, 0.318), (0.495, -0.238, 0.285), "f1a")
    add("f2a", (0.202, -0.275, 0.248), (0.330, -0.245, 0.243), "wing_fore")
    add("f2b", (0.330, -0.245, 0.243), (0.485, -0.210, 0.195), "f2a")
    add("f3a", (0.202, -0.275, 0.248), (0.290, -0.220, 0.182), "wing_fore")
    add("f3b", (0.290, -0.220, 0.182), (0.380, -0.158, 0.092), "f3a")
    add("f4a", (0.202, -0.275, 0.248), (0.228, -0.210, 0.135), "wing_fore")
    add("f4b", (0.228, -0.210, 0.135), (0.265, -0.135, 0.012), "f4a")
    add("arm_up", (0.068, -0.292, -0.015), (0.088, -0.245, -0.085), "spine", False)
    add("arm_fore", (0.088, -0.245, -0.085), (0.068, -0.272, -0.145), "arm_up")
    add("hand", (0.068, -0.272, -0.145), (0.040, -0.258, -0.190), "arm_fore")
    add("thigh", (0.062, -0.150, -0.110), (0.092, -0.200, -0.200), "hips", False)
    add("shin", (0.092, -0.200, -0.200), (0.078, -0.098, -0.250), "thigh")
    add("meta", (0.078, -0.098, -0.250), (0.095, -0.120, -0.312), "shin")
    add("foot", (0.095, -0.120, -0.312), (0.105, -0.200, -0.326), "meta")


def fix_weights(ob, set_only):
    """Head and jaw are rigid, split along the mouth opening."""
    for v in ob.data.vertices:
        x, y, z = v.co
        if y < -0.338 and z > 0.115 and abs(x) < 0.085:
            line = 0.170 + (y + 0.49) * 0.26
            if y < -0.385 and z < line and abs(x) < 0.04:
                k = min(1.0, (-0.385 - y) / 0.02)
                set_only(v.index, {"jaw": k, "head": 1 - k})
            elif y < -0.355 or z > 0.215:
                set_only(v.index, {"head": 1.0})