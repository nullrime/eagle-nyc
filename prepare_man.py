"""Build data/man.npz and its textures from the CC0 MakeHuman assets. Optional, see DATA.md.
Needs numpy, scipy and Pillow. The mesh is stored in metres, standing, facing -Y, in its rest pose.

    python3 prepare_man.py makehuman-1.x-data makehuman-master-data data
"""

import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

PACK, REPO, OUT = map(Path, sys.argv[1:4])
CLOTHES = "male_casualsuit03"

# Shape of the man: about 55, heavy set, broad face.
OLD, HEAVY, MUSCLE = 0.52, 0.42, 0.30
SHAPE = [("stomach/stomach-pregnant-incr", 0.30), ("head/head-fat-incr", 0.42), ("head/head-age-incr", 0.50),
         ("head/head-rectangular", 0.35), ("stomach/stomach-tone-decr", 0.5),
         ("measure/measure-upperarm-length-incr", 0.55), ("measure/measure-lowerarm-length-incr", 0.45)]
FACE = {
    "Startled": [("eyebrows-left-up", 0.9), ("eyebrows-right-up", 0.9), ("eyebrows-left-inner-up", 1.0),
                 ("eyebrows-right-inner-up", 1.0), ("eye-left-opened-up", 1.0), ("eye-right-opened-up", 1.0)],
    "Mouth open": [("mouth-open", 1.0)],
    "Flinch": [("eye-left-closure", 1.0), ("eye-right-closure", 1.0), ("eyebrows-left-down", 0.55),
               ("eyebrows-right-down", 0.55), ("mouth-retraction", 0.5), ("nose-compression", 0.4)],
    "Lids down": [("eye-left-closure", 0.5), ("eye-right-closure", 0.5)],
}


def read_obj(path):
    v, vt, faces, uvs, groups, g = [], [], [], [], [], ""
    for line in path.open():
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            v.append([float(c) for c in p[1:4]])
        elif p[0] == "vt":
            vt.append([float(c) for c in p[1:3]])
        elif p[0] == "g":
            g = p[1]
        elif p[0] == "f":
            q = [c.split("/") for c in p[1:]]
            faces.append([int(c[0]) - 1 for c in q])
            uvs.append([int(c[1]) - 1 for c in q])
            groups.append(g)
    return np.array(v), np.array(vt), faces, uvs, groups


def target(name, size):
    out = np.zeros((size, 3))
    for line in (REPO / "targets" / (name + ".target")).open():
        p = line.split()
        if len(p) == 4 and p[0] != "#":
            out[int(p[0])] = [float(c) for c in p[1:]]
    return out


def load_npz(path):
    z = np.load(path, allow_pickle=True)
    return z["coord"], z["texco"], z["fvert"].astype(int).tolist(), z["fuvs"].astype(int).tolist()


def read_fit(path):
    """A garment vertex hangs from three body vertices, with an offset that scales with the body."""
    refs, weights, offsets, scales, gone, mode = [], [], [], {}, [], ""
    for line in path.open():
        p = line.split()
        if not p or p[0].startswith("#"):
            continue
        if p[0] in ("x_scale", "y_scale", "z_scale"):
            scales["xyz".index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == "verts":
            mode = "verts"
        elif p[0] == "delete_verts":
            mode = "delete"
        elif mode == "verts" and p[0].lstrip("-").isdigit():
            if len(p) == 1:
                refs.append([int(p[0])] * 3); weights.append([1, 0, 0]); offsets.append([0, 0, 0])
            else:
                refs.append([int(c) for c in p[:3]])
                weights.append([float(c) for c in p[3:6]])
                offsets.append([float(c) for c in p[6:9]] if len(p) >= 9 else [0, 0, 0])
        elif mode == "delete" and (p[0].isdigit()):
            i = 0
            while i < len(p):
                if i + 2 < len(p) and p[i + 1] == "-":
                    gone += range(int(p[i]), int(p[i + 2]) + 1)
                    i += 3
                else:
                    gone.append(int(p[i]))
                    i += 1
        elif not p[0].lstrip("-").isdigit():
            mode = ""
    return np.array(refs), np.array(weights, float), np.array(offsets, float), scales, gone


def fit(f, body):
    refs, w, off, scales, _ = f
    s = np.ones(3)
    for k, (a, b, d) in scales.items():
        s[k] = abs(body[a, k] - body[b, k]) / d
    return (body[refs] * w[:, :, None]).sum(1) + off * s


base, base_uv, faces, face_uv, groups = read_obj(REPO / "3dobjs" / "base.obj")
N = len(base)
T = lambda n: target(n, N)
body = base.copy()
for age, wa in (("young", 1 - OLD), ("old", OLD)):
    body += wa * T(f"macrodetails/caucasian-male-{age}")
    for mus, wm in (("averagemuscle", 1 - MUSCLE), ("maxmuscle", MUSCLE)):
        for fat, wf in (("averageweight", 1 - HEAVY), ("maxweight", HEAVY)):
            body += wa * wm * wf * T(f"macrodetails/universal-male-{age}-{mus}-{fat}")
for name, w in SHAPE:
    body += w * T(name)
expression = {k: sum(w * T("expression/units/caucasian/" + n) for n, w in v) for k, v in FACE.items()}

rig = json.load(open(REPO / "rigs" / "default.mhskel"))
W = json.load(open(REPO / "rigs" / "default_weights.mhw"))["weights"]
joint = lambda n: body[rig["joints"][n]].mean(0)
head_of = lambda b: joint(rig["bones"][b]["head"])
parent = {b: d["parent"] for b, d in rig["bones"].items()}


def below(b, root):
    while b:
        if b == root:
            return True
        b = parent[b]
    return False


def depth(b):
    return 0 if parent[b] is None else 1 + depth(parent[b])


bones = sorted(rig["bones"], key=depth)
skin = np.zeros((N, len(bones)))
for i, b in enumerate(bones):
    for v, w in W.get(b, []):
        skin[v, i] = w
skin /= np.maximum(skin.sum(1, keepdims=True), 1e-9)


def rotate(axis, angle):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def posed(turns):
    """World matrix of each bone for turns given about world axes in the rest pose."""
    out = {}
    for b in bones:
        p = parent[b]
        M = out[p] if p else np.eye(4)
        if b in turns:
            c = head_of(b)
            L = np.eye(4)
            L[:3, :3] = turns[b]
            L[:3, 3] = c - turns[b] @ c
            M = M @ L
        out[b] = M
    return np.stack([out[b] for b in bones])


def deform(points, weights, M):
    q = np.einsum("vb,bij->vij", weights, M)
    return np.einsum("vij,vj->vi", q[:, :3, :3], points) + q[:, :3, 3]


# Rest pose fix-ups. The right arm hangs with a soft elbow. The left hand cups the paper boat.
turns = {}
down = (joint(rig["bones"]["lowerarm01.R"]["head"]) - head_of("upperarm01.R"))
swing = math.atan2(-down[0], -down[1]) - math.radians(9)
turns["upperarm01.R"] = rotate((1, 0, 0), math.radians(6)) @ rotate((0, 0, 1), swing)
turns["lowerarm01.R"] = rotate((0, 1, 0), math.radians(-38)) @ rotate((1, 0, 0), math.radians(34)) @ rotate((0, 0, 1), math.radians(4))
for f in range(1, 6):
    a, b = head_of(f"finger{f}-1.L"), joint(rig["bones"][f"finger{f}-3.L"]["tail"])
    for side in "LR":
        knuckle = head_of(f"finger2-1.{side}") - head_of(f"finger5-1.{side}")
        for j, deg in ((1, (12, 24)), (2, (16, 34)), (3, (10, 20))):
            if f == 1:
                continue
            grip = {"L": (12, 30, 30), "R": (20, 32, 18)}[side][j - 1] + (3 * (f - 2) if side == "R" else 0)
            turns[f"finger{f}-{j}.{side}"] = rotate(knuckle, math.radians(grip) * (-1 if side == "L" else 1))
M = posed(turns)


def dress(shape):
    """All parts, fitted to one body shape, before posing."""
    return [shape] + [fit(p["fit"], shape) for p in extras]


extras = []


def add(name, folder, mat):
    d = PACK / folder / name
    coord, uv, f, fu = load_npz(d / (name + ".npz"))
    extras.append(dict(fit=read_fit(next(d.glob(name + ".mhclo"))), uv=uv, faces=f, fuv=fu, mat=mat, name=name))


add(CLOTHES, "clothes", "suit")
add("shoes03", "clothes", "shoes")
add("teeth_shape01", "teeth", "teeth")
add("tongue01", "tongue", "tongue")
add("eyelashes02", "eyelashes", "lashes")
add("eyebrow007", "eyebrows", "brows")
eye = PACK / "eyes" / "high-poly"
coord, uv, f, fu = load_npz(eye / "high-poly.npz")
extras.append(dict(fit=read_fit(eye / "high-poly.mhclo"), uv=uv, faces=f, fuv=fu, mat="eyes", name="eyes"))

hidden = set(extras[0]["fit"][4]) | set(extras[1]["fit"][4])
MATS = ["skin", "suit", "shoes", "teeth", "tongue", "lashes", "brows", "eyes", "cornea"]

# Weights of worn parts follow the body vertices they hang from.
part_skin = [skin]
for p in extras:
    refs, w = p["fit"][0], np.clip(p["fit"][1], 0, 1)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    s = (skin[refs] * w[:, :, None]).sum(1)
    if p["mat"] in ("teeth", "tongue", "eyes", "lashes", "brows") and s.sum() < 0.5 * len(s):
        s[:] = 0
    part_skin.append(s)
hb = bones.index("head")
for s, p in zip(part_skin[1:], extras):
    lost = s.sum(1) < 0.5
    s[lost] = 0
    s[lost, hb] = 1
    s /= s.sum(1, keepdims=True)

place = lambda v: np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])
rest = [deform(v, s, M) for v, s in zip(dress(body), part_skin)]
moved = {k: [deform(v, s, M) for v, s in zip(dress(body + d), part_skin)] for k, d in expression.items()}
floor = rest[2][:, 1].min()
flesh = sorted({v for f, g in zip(faces, groups) if g == "body" for v in f})
stature = rest[0][flesh, 1].max() - floor
SCALE = 1.82 / stature
final = lambda v: place((v - [0, floor, 0]) * SCALE)
Mpoint = lambda b, p: final(((M[bones.index(b)] @ np.append(p, 1))[:3])[None])[0]

# Runtime controls: waist, neck and head, upper arm, forearm (with a twist), hand.
control = ["waist", "head", "upper", "fore", "twist", "hand", "eye left", "eye right"]


def reduce(s, xyz):
    out = np.zeros((len(s), len(control)))
    z = xyz[:, 2]
    r = np.clip((z - 0.86) / 0.34, 0, 1)
    rise = r * r * (3 - 2 * r)
    for i, b in enumerate(bones):
        w = s[:, i]
        if not w.any():
            continue
        if b.startswith(("upperleg", "lowerleg", "foot", "toe", "root", "pelvis")):
            out[:, 0] += w * rise
        elif below(b, "wrist.L"):
            out[:, 5] += w
        elif b == "lowerarm02.L":
            out[:, 4] += w
        elif b == "lowerarm01.L":
            out[:, 3] += w
        elif b.startswith("upperarm") and b.endswith("L"):
            out[:, 2] += w
        elif b == "neck01":
            out[:, 1] += 0.33 * w; out[:, 0] += 0.67 * w
        elif b == "neck02":
            out[:, 1] += 0.70 * w; out[:, 0] += 0.30 * w
        elif b == "neck03" or below(b, "head"):
            out[:, 1] += w
        else:
            out[:, 0] += w * rise
    return out


xyz, quads, uvs, mat, weights = [], [], [], [], []
shapes = {k: [] for k in moved}
start = 0
for k, v in enumerate(rest):
    if k == 0:
        keep = [i for i, (f, g) in enumerate(zip(faces, groups)) if g == "body" and not all(q in hidden for q in f)]
        F, U, table, m = [faces[i] for i in keep], [face_uv[i] for i in keep], base_uv, "skin"
    else:
        p = extras[k - 1]
        F, U, table, m = p["faces"], p["fuv"], p["uv"], p["mat"]
    used = sorted({q for f in F for q in f})
    look = {q: start + i for i, q in enumerate(used)}
    pos = final(v[used])
    xyz.append(pos)
    w = reduce(part_skin[k][used], pos)
    if m == "eyes":
        w[:] = 0
        w[pos[:, 0] > 0, 6] = 1
        w[pos[:, 0] <= 0, 7] = 1
    weights.append(w)
    for name in moved:
        shapes[name].append(final(moved[name][k][used]) - pos)
    for f, u in zip(F, U):
        ids = [look[q] for q in f]
        # Triangles repeat their first corner.
        ids, u = (ids + ids[:1])[:4], (u + u[:1])[:4]
        quads.append(ids)
        uvs.append([table[q] for q in u])
        # The clear front of the eye is mapped to a white disc in the corner of its texture.
        mat.append(MATS.index("cornea" if m == "eyes" and table[u[0]][0] > 0.87 and table[u[0]][1] < 0.13 else m))
    start += len(used)
    print(m, len(used), "vertices", pos.min(0).round(3), pos.max(0).round(3))

eyes = xyz[-1]
left = eyes[:, 0] > 0
joints = {
    "shoulder": Mpoint("upperarm01.L", head_of("upperarm01.L")),
    "elbow": Mpoint("lowerarm01.L", head_of("lowerarm01.L")),
    "wrist": Mpoint("wrist.L", head_of("wrist.L")),
    "knuckle2": Mpoint("finger2-1.L", head_of("finger2-1.L")),
    "knuckle3": Mpoint("finger3-1.L", head_of("finger3-1.L")),
    "knuckle5": Mpoint("finger5-1.L", head_of("finger5-1.L")),
    "tip3": Mpoint("finger3-3.L", joint(rig["bones"]["finger3-3.L"]["tail"])),
    "thumb": Mpoint("finger1-3.L", joint(rig["bones"]["finger1-3.L"]["tail"])),
    "neck": Mpoint("neck02", head_of("neck02")),
    "eye left": (eyes[left].min(0) + eyes[left].max(0)) / 2,
    "eye right": (eyes[~left].min(0) + eyes[~left].max(0)) / 2,
}
for k, v in joints.items():
    print(k, v.round(4))
xyz = np.concatenate(xyz)
W6 = np.concatenate(weights)
np.savez_compressed(
    OUT / "man.npz",
    xyz=xyz.astype(np.float32), quad=np.array(quads, np.uint16), uv=np.round(np.clip(np.array(uvs), 0, 1) * 65535).astype(np.uint16),
    mat=np.array(mat, np.uint8), weight=np.round(W6 * 255).astype(np.uint8),
    joint=np.array(list(joints.values()), np.float32), joint_names=np.array(list(joints)), mat_names=np.array(MATS),
    **{"face " + k: (np.concatenate(v) * 1e5).round().astype(np.int16) for k, v in shapes.items()},
)
print(len(xyz), "vertices", len(quads), "faces", (OUT / "man.npz").stat().st_size // 1024, "KB")


def picture(src, name, size=2048, mode="RGB", quality=88):
    Image.open(src).convert(mode).resize((size, size), Image.LANCZOS).save(OUT / name, quality=quality)


picture(PACK / "skins/textures/middleage_lightskinned_male_diffuse2.png", "man_skin.jpg")
picture(PACK / "clothes" / CLOTHES / (CLOTHES + "_normal.png"), "man_suit_normal.jpg", quality=90)
picture(PACK / "clothes/shoes03/shoes03_diffuse.png", "man_shoes.jpg", 1024)
picture(PACK / "eyes/materials/brown_eye.png", "man_eye.jpg", 1024, quality=92)
# The jeans keep their photographed denim. The striped shirt becomes plain cloth with its buttons.
im = Image.open(PACK / "clothes" / CLOTHES / (CLOTHES + "_diffuse.png")).convert("RGB")
px = np.asarray(im).astype(float)
# Buttons down the placket and at both cuffs, centred on the pale spots of the photograph.
button = np.zeros(px.shape[:2])
yy, xx = np.ogrid[: px.shape[0], : px.shape[1]]
for x, y in ((110, 690), (109, 718), (109, 745), (110, 774), (110, 802), (111, 832),
             (39, 678), (47, 746), (60, 745), (695, 790), (764, 800), (757, 815)):
    x, y = round(x * 2048 / 900), round(y * 2048 / 900)
    near = px[y - 14 : y + 15, x - 14 : x + 15].min(2)
    near = np.where(near > 0.75 * near.max(), near, 0)
    cy, cx = ndimage.center_of_mass(near)
    button[(yy - (y - 14 + cy)) ** 2 + (xx - (x - 14 + cx)) ** 2 < 6.0**2] = 1
button = np.asarray(Image.fromarray((button * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))) / 255.0
blue = (px[:, :, 2] > px[:, :, 0] * 1.10) & (px[:, :, 2] > 40)
islands, count = ndimage.label(ndimage.binary_closing(blue, iterations=4))
sizes = ndimage.sum_labels(np.ones_like(islands), islands, np.arange(count + 1))
denim = ndimage.binary_dilation(np.isin(islands, [k for k in range(1, count + 1) if sizes[k] > 60000]), iterations=10)
denim = ndimage.binary_fill_holes(denim)
print("buttons", int((ndimage.label(button > 0.5)[1])), "denim share", denim.mean().round(3))
solid = Image.fromarray((denim * 255).astype(np.uint8))
Image.merge("RGB", [solid, Image.fromarray((button * 255).astype(np.uint8)), Image.new("L", solid.size)]).save(OUT / "man_mask.png")
im.save(OUT / "man_suit.jpg", quality=88)
for n, src in (("man_lashes", PACK / "eyelashes/eyelashes02/eyelashes02.png"), ("man_brows", PACK / "eyebrows/eyebrow007/eyebrow007.png")):
    a = Image.open(src).convert("RGBA")
    a.getchannel("A").resize((512, 512), Image.LANCZOS).save(OUT / (n + ".jpg"), quality=90)
    print(n, a.size, a.getchannel("A").getextrema())
