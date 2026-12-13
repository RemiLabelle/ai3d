"""Dragon animations. Worked example; see pipeline/animate.py for the helpers."""
def wings(up, fore, tip, sweep=0.0):
    # positive = raise (rotation about the front-back axis, mirrored per side)
    for side, s in (("L", 1), ("R", -1)):
        rot(f"wing_up.{side}", (Y, -s * up), (Z, s * sweep))
        rot(f"wing_fore.{side}", (Y, -s * fore))
        for k, m in (("f1", 1.0), ("f2", 0.85), ("f3", 0.65), ("f4", 0.45)):
            rot(f"{k}a.{side}", (Y, -s * tip * m * 0.5))
            rot(f"{k}b.{side}", (Y, -s * tip * m * 0.7))

def fly(f):  # 40 frame loop
    w = 2 * math.pi * f / 40
    wings(-16 + 34 * math.sin(w), 4 + 20 * math.sin(w - 0.7), 16 * math.sin(w - 1.4), -6 * math.cos(w))
    move("hips", (0, 0, 0.17 - 0.028 * math.sin(w - 0.3)))
    rot("hips", (X, 24 + 3 * math.sin(w - 0.8)))
    rot("spine", (X, 2 * math.sin(w)))
    rot("neck1", (X, 8 + 3 * math.sin(w - 0.6)))
    rot("neck2", (X, -6 + 3 * math.sin(w - 1.2)))
    rot("neck3", (X, -14))
    rot("head", (X, -10 - 4 * math.sin(w - 1.6)))
    rot("jaw", (X, -4))
    for i in range(1, 8):
        rot(f"tail{i}", (X, (-9 if i < 4 else -2) + 5 * math.sin(w - 0.7 * i)), (Z, 3 * math.sin(w - 0.6 * i)))
    for side, s in (("L", 1), ("R", -1)):
        rot(f"thigh.{side}", (X, 14 + 4 * math.sin(w - 1)))
        rot(f"shin.{side}", (X, 22))
        rot(f"meta.{side}", (X, 30))
        rot(f"foot.{side}", (X, 28))
        rot(f"arm_up.{side}", (X, 16))
        rot(f"arm_fore.{side}", (X, -12 + 4 * math.sin(w - 1.3)))
        rot(f"hand.{side}", (X, 18))

def roar(t):  # 120 frames: breathe, rear back, lunge and roar, settle
    f = t + 1
    breath = math.sin(2 * math.pi * f / 40)
    wind = keys(f, [(1, 0), (20, 0), (40, 1), (50, 0), (120, 0)])
    hit = keys(f, [(1, 0), (40, 0), (52, 1), (88, 1), (112, 0), (120, 0)])
    shake = hit * math.sin(f * 2.1)
    wings(1.5 * breath - 14 * wind + 17 * hit + 3 * shake * 0.5,
          -10 * wind + 8 * hit, -8 * wind + 9 * hit + 2 * shake, 6 * wind - 4 * hit)
    move("hips", (0, 0.020 * wind - 0.022 * hit, 0.002 * breath - 0.006 * hit))
    rot("hips", (X, -5 * wind + 6 * hit))
    rot("spine", (X, 1.2 * breath - 7 * wind + 8 * hit))
    rot("neck1", (X, -14 * wind + 12 * hit))
    rot("neck2", (X, -10 * wind + 7 * hit), (Z, 2.5 * shake))
    rot("neck3", (X, 8 * wind - 16 * hit))
    rot("head", (X, 12 * wind - 28 * hit + 1.5 * breath), (Z, 4 * shake), (Y, 2 * shake))
    jaw = keys(f, [(1, -6), (30, -12), (42, -10), (52, 24), (88, 22), (104, -6), (120, -6)])
    rot("jaw", (X, jaw + 2 * shake))
    for i in range(1, 8):
        sway = 3.5 * math.sin(2 * math.pi * f / 60 - 0.6 * i) * (1 - hit)
        lash = 9 * hit * math.sin(f * 0.22 - 0.75 * i)
        lift = (4 * hit if i > 3 else -3.0 * hit)
        rot(f"tail{i}", (Z, sway + lash), (X, lift))
    for side, s in (("L", 1), ("R", -1)):
        hp = 5 * wind - 6 * hit  # legs counter the body pitch so the feet stay planted
        rot(f"thigh.{side}", (X, hp))
        rot(f"arm_up.{side}", (X, 8 * wind - 22 * hit), (Y, -s * 8 * hit))
        rot(f"arm_fore.{side}", (X, -10 * hit))
        rot(f"hand.{side}", (X, -12 * hit + 3 * shake))

CLIPS = {"fly": (fly, 40, True), "roar": (roar, 120, False)}
STILLS = {"fly": [1, 11, 21, 31], "roar": [1, 40, 60, 100]}
MATERIAL = {"Metallic": 0.0, "Roughness": 0.48}