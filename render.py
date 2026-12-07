"""Fotorealistyczny render domu w Blenderze (Cycles) z model.json.

Użycie:  python3 render.py [widok] [szerokość] [próbki]
widoki:  ulica (domyślnie), ogrod, lotniczy
Wymaga:  pip install bpy   (Blender jako moduł Pythona)
"""
import json, math, sys
import bpy, bmesh
from mathutils import Vector, Matrix

VIEW = sys.argv[1] if len(sys.argv) > 1 else "ulica"
WIDTH = int(sys.argv[2]) if len(sys.argv) > 2 else 1600
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 96
D = json.load(open("model.json", encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------- materiały ----------------
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    return m, nt, bsdf


def simple(name, rgb, rough=0.6, metal=0.0, **kw):
    m, nt, b = node_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def hexrgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c)


def brick(name, base, mortar=(0.30, 0.28, 0.25), var=0.22):
    """Cegła: Brick Texture na (x,z) i (y,z), mieszane wg normalnej – działa na wszystkich ścianach."""
    m, nt, b = node_mat(name)
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    geo = N.new("ShaderNodeNewGeometry"); sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(sn.outputs["X"], ab.inputs[0])
    outs = []
    for (u, v) in (("X", "Z"), ("Y", "Z")):
        cv = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs[u], cv.inputs["X"]); L.new(sep.outputs[v], cv.inputs["Y"])
        bt = N.new("ShaderNodeTexBrick")
        bt.inputs["Scale"].default_value = 1.0
        bt.inputs["Brick Width"].default_value = 0.22
        bt.inputs["Row Height"].default_value = 0.065
        bt.inputs["Mortar Size"].default_value = 0.010
        bt.inputs["Mortar Smooth"].default_value = 0.2
        bt.inputs["Color1"].default_value = (*base, 1)
        bt.inputs["Color2"].default_value = (*(c * (1 - var) for c in base), 1)
        bt.inputs["Mortar"].default_value = (*mortar, 1)
        bt.offset = 0.5
        L.new(cv.outputs[0], bt.inputs["Vector"]); outs.append(bt)
    mixc = N.new("ShaderNodeMix"); mixc.data_type = "RGBA"
    L.new(ab.outputs[0], mixc.inputs["Factor"]); L.new(outs[0].outputs["Color"], mixc.inputs[6]); L.new(outs[1].outputs["Color"], mixc.inputs[7])
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 40
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 0.25
    L.new(mixc.outputs[2], mul.inputs[6]); L.new(noise.outputs["Color"], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs["Base Color"])
    mixf = N.new("ShaderNodeMix"); mixf.data_type = "FLOAT"
    L.new(ab.outputs[0], mixf.inputs["Factor"]); L.new(outs[0].outputs["Fac"], mixf.inputs[2]); L.new(outs[1].outputs["Fac"], mixf.inputs[3])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.004
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(mixf.outputs[0], inv.inputs[1]); L.new(inv.outputs[0], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def tiles(name, base):
    """Dachówka: pasy poziome (wzdłuż y) + szum."""
    m, nt, b = node_mat(name)
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    cv = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["Y"], cv.inputs["X"])
    zz = N.new("ShaderNodeMath"); zz.operation = "MULTIPLY"; zz.inputs[1].default_value = 1.28
    L.new(sep.outputs["Z"], zz.inputs[0]); L.new(zz.outputs[0], cv.inputs["Y"])
    bt = N.new("ShaderNodeTexBrick")
    bt.inputs["Brick Width"].default_value = 0.30; bt.inputs["Row Height"].default_value = 0.22
    bt.inputs["Mortar Size"].default_value = 0.012
    bt.inputs["Color1"].default_value = (*base, 1); bt.inputs["Color2"].default_value = (*(c * 0.8 for c in base), 1)
    bt.inputs["Mortar"].default_value = (*(c * 0.4 for c in base), 1)
    L.new(cv.outputs[0], bt.inputs["Vector"]); L.new(bt.outputs["Color"], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    L.new(bt.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.7
    return m


def foliage(name, rgb):
    m, nt, b = node_mat(name)
    N, L = nt.nodes, nt.links
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 18
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*(c * 0.45 for c in rgb), 1)
    ramp.color_ramp.elements[1].color = (*(min(1, c * 1.25) for c in rgb), 1)
    L.new(vor.outputs["Distance"], ramp.inputs[0]); L.new(ramp.outputs[0], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.9
    L.new(vor.outputs["Distance"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.8
    return m


MAT = {
    "ext": brick("cegla", hexrgb("#9b3f26")),
    "chim": brick("cegla_komin", hexrgb("#7f4230")),
    "lintel": brick("cegla_nadproze", hexrgb("#74392a"), var=0.1),
    "int": simple("tynk", (0.82, 0.80, 0.76), 0.9),
    "rail": simple("balustrada", (0.2, 0.2, 0.2), 0.5),
    "floor": simple("posadzka", (0.45, 0.38, 0.30), 0.6),
    "slab": simple("strop", (0.55, 0.47, 0.37), 0.6),
    "stair": simple("schody", (0.45, 0.32, 0.20), 0.5),
    "glass": simple("szklo", (0.9, 0.95, 0.95), 0.02, **{"Transmission Weight": 1.0, "IOR": 1.5}),
    "fr21": simple("rama_6021", hexrgb("#89ac76"), 0.35),
    "fr09": simple("rama_6009", hexrgb("#31372b"), 0.35),
    "door": simple("drzwi", hexrgb("#2c3327"), 0.4),
    "sill": simple("kamien", (0.62, 0.62, 0.60), 0.7),
    "roof": tiles("dachowka", hexrgb("#4a4c51")),
    "roof2": tiles("dach_przybudowki", hexrgb("#55585c")),
    "velux": simple("velux", (0.12, 0.13, 0.14), 0.4),
    "steel": simple("stal", (0.15, 0.16, 0.17), 0.35, 0.8),
    "pave": simple("hardsteen", (0.33, 0.35, 0.37), 0.75),
    "bed": simple("ziemia", (0.12, 0.09, 0.06), 0.95),
    "deck": simple("taras", hexrgb("#8a6440"), 0.65),
    "wood": simple("drewno", hexrgb("#7a5233"), 0.6),
    "fence": simple("parkan", hexrgb("#6b4f36"), 0.75),
    "alu": simple("aluminium", (0.6, 0.62, 0.64), 0.3, 0.9),
    "water": simple("woda", (0.05, 0.12, 0.15), 0.02, **{"Transmission Weight": 0.6}),
    "green": foliage("zielona_sciana", hexrgb("#4f7d3a")),
    "trunk": simple("pien", hexrgb("#5a4030"), 0.9),
}
LEAF = {}


def leaf_mat(hexc):
    if hexc not in LEAF:
        LEAF[hexc] = foliage("lisc_" + hexc, hexrgb(hexc))
    return LEAF[hexc]


# ---------------- geometria ----------------
BM = {}


def bm_for(key):
    if key not in BM:
        BM[key] = bmesh.new()
    return BM[key]


def add_poly(bm, verts, faces):
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass


def add_box(bm, b):
    x0, y0, z0, x1, y1, z1 = b
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    add_poly(bm, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def add_prism(bm, pts, mapf):
    n = len(pts)
    v = [mapf(u, w, 0) for u, w in pts] + [mapf(u, w, 1) for u, w in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    add_poly(bm, v, faces)


def add_slab(bm, pts, th):
    n = len(pts)
    v = [tuple(p) for p in pts] + [(p[0], p[1], p[2] - th) for p in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    add_poly(bm, v, faces)


BOXES = [e["b"] for e in D["elements"] if e["t"] == "box"]


def contained(b, k):
    """Pudełko w całości w innym pudełku tego samego rodzaju (np. narożnik w murze) – pomijamy, żeby nie dublować ścian."""
    for e in D["elements"]:
        if e["t"] == "box" and e["k"] == k and e["b"] is not b:
            o = e["b"]
            if all(o[i] <= b[i] + 1e-6 for i in range(3)) and all(o[i] >= b[i] - 1e-6 for i in range(3, 6)) and o != b:
                return True
    return False


for e in D["elements"]:
    t = e["t"]
    if e.get("f") == 5:  # warstwy i rury pod posadzką – niewidoczne w renderze
        continue
    if t == "box" and e["k"] in ("ext", "int") and contained(e["b"], e["k"]):
        continue
    if t == "box":
        add_box(bm_for(e["k"]), e["b"])
    elif t == "px":
        a, b = e["x"]; add_prism(bm_for(e["k"]), e["p"], lambda u, w, s: (b if s else a, u, w))
    elif t == "py":
        a, b = e["y"]; add_prism(bm_for(e["k"]), e["p"], lambda u, w, s: (u, b if s else a, w))
    elif t == "slab":
        add_slab(bm_for(e["k"]), e["p"], e["th"])
    elif t in ("tree", "shrub", "cyl"):
        key = "leaf:" + e["c"]
        bm = bm_for(key)
        if t == "tree":
            m = Matrix.Translation((e["x"], e["y"], e["h"] - e["ch"] / 2)) @ Matrix.Diagonal((e["r"], e["r"], e["ch"] / 2, 1))
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=m)
            tb = bm_for("trunk")
            bmesh.ops.create_cone(tb, cap_ends=True, segments=10, radius1=0.08, radius2=0.05, depth=e["tr"],
                                  matrix=Matrix.Translation((e["x"], e["y"], e["tr"] / 2)))
        elif t == "shrub":
            z = e.get("z", 0) + e["h"] / 2 - 0.07
            m = Matrix.Translation((e["x"], e["y"], z)) @ Matrix.Diagonal((e["r"], e["r"], e["h"] / 2, 1))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m)
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=e["r"], radius2=e["r"] * 0.75, depth=e["h"],
                                  matrix=Matrix.Translation((e["x"], e["y"], e["h"] / 2 - 0.07)))

for key, bm in BM.items():
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(key); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(key, me); scene.collection.objects.link(ob)
    if key.startswith("leaf:"):
        ob.data.materials.append(leaf_mat(key[5:]))
        for p in me.polygons:
            p.use_smooth = True
        disp = ob.modifiers.new("szum", "DISPLACE")
        tex = bpy.data.textures.new("szum_" + key, "CLOUDS"); tex.noise_scale = 0.25
        disp.texture = tex; disp.strength = 0.12
    else:
        ob.data.materials.append(MAT.get(key, MAT["int"]))

# ---------------- otoczenie: ulica, chodnik, sąsiednie domy ----------------
def solid(name, verts_faces, mat):
    bm = bmesh.new(); add_poly(bm, *verts_faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); ob.data.materials.append(mat)
    return ob


def boxob(name, b, mat):
    bm = bmesh.new(); add_box(bm, b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); ob.data.materials.append(mat)


XL, XR = D["bounds"]["x"]; YF = D["bounds"]["y"][0]
asphalt = simple("asfalt", (0.05, 0.05, 0.055), 0.85)
sidewalk = simple("chodnik", (0.30, 0.29, 0.27), 0.8)
grass = foliage("trawa", hexrgb("#4d6b34"))
boxob("chodnik", (-30, YF - 2.2, -0.16, 35, YF, -0.02), sidewalk)
boxob("ulica", (-30, YF - 9.0, -0.30, 35, YF - 2.2, -0.16), asphalt)
boxob("chodnik_naprzeciw", (-30, YF - 11.2, -0.16, 35, YF - 9.0, -0.02), sidewalk)
boxob("teren", (-30, YF, -0.40, 35, 40, -0.16), grass)

# sąsiedzi: proste szeregowce o podobnej skali (różne kolory cegły i wysokości)
neigh_cols = ["#93573d", "#7d4632", "#9a6a52", "#6f3f2e", "#8a5a44"]
T = math.tan(math.radians(D["info"]["pitch"]))
k = 0
SPANS = [(XL - 5.2, XL), (XL - 10.4, XL - 5.2), (XL - 15.6, XL - 10.4), (XR, XR + 5.4), (XR + 5.4, XR + 10.6), (XR + 10.6, XR + 15.8)]
for (x0, x1) in SPANS:
        eave = 6.2 + 0.5 * ((k * 7) % 3)
        mat = brick("cegla_sasiad_%d" % k, hexrgb(neigh_cols[k % len(neigh_cols)]))
        depth = 9.0
        boxob("sasiad_%d" % k, (x0, YF, 0, x1, YF + depth, eave), mat)
        half = (x1 - x0) / 2
        ridge = eave + half * T * (0.85 if k % 2 else 1.0)
        pts = [(x0, eave), (x1, eave), (x0 + half, ridge)]
        bm = bmesh.new()
        add_prism(bm, pts, lambda u, ww, s: (u, YF + (depth if s else 0), ww))
        me = bpy.data.meshes.new("szczyt_%d" % k); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("szczyt_%d" % k, me); scene.collection.objects.link(ob); ob.data.materials.append(mat)
        for sgn in (0, 1):
            xa, xb = (x0 - 0.2, x0 + half) if sgn == 0 else (x0 + half, x1 + 0.2)
            za, zb = (eave - 0.2 * T, ridge) if sgn == 0 else (ridge, eave - 0.2 * T)
            solid("dach_s_%d_%d" % (k, sgn), ([(xa, YF - 0.15, za), (xb, YF - 0.15, zb), (xb, YF + depth + 0.15, zb), (xa, YF + depth + 0.15, za)],
                                             [(0, 1, 2, 3)]), MAT["roof"])
        # okna sąsiadów: ciemne szyby z jasną ramą
        for (zo, hh) in ((0.9, 1.6), (3.6, 1.6)):
            for j in range(2):
                cx = x0 + (j + 0.5) * (x1 - x0) / 2
                boxob("ok_%d_%d_%s" % (k, j, zo), (cx - 0.55, YF - 0.02, zo, cx + 0.55, YF + 0.01, zo + hh), MAT["fr21"] if k % 2 else simple("rama_b_%d" % k, (0.85, 0.85, 0.82), 0.4))
                boxob("sz_%d_%d_%s" % (k, j, zo), (cx - 0.49, YF - 0.03, zo + 0.06, cx + 0.49, YF + 0.0, zo + hh - 0.06), simple("szyba_s_%d_%d_%s" % (k, j, zo), (0.02, 0.03, 0.035), 0.05))
        k += 1

# ---------------- światło i kamera ----------------
world = bpy.data.worlds.new("niebo"); scene.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn["Background"]
sky = wn.new("ShaderNodeTexSky")
try:
    sky.sky_type = "NISHITA"
except Exception:
    pass
sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(215)
world.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.22
sun = bpy.data.lights.new("slonce", "SUN"); sun.energy = 2.6; sun.angle = math.radians(1.5)
so = bpy.data.objects.new("slonce", sun); scene.collection.objects.link(so)
SUN_DIR = Vector((1.0, 0.55, -0.8)).normalized()  # kierunek padania: z lewej, od ulicy, z góry
so.rotation_euler = SUN_DIR.to_track_quat("-Z", "Y").to_euler()

cam = bpy.data.cameras.new("kamera"); co = bpy.data.objects.new("kamera", cam); scene.collection.objects.link(co)
scene.camera = co
VIEWS = {
    "ulica": dict(pos=(8.5, YF - 10.4, 1.65), look=(2.0, 0.0, 4.2), lens=24),
    "ogrod": dict(pos=(3.6, 33.0, 1.7), look=(1.6, 19.0, 2.2), lens=20),
    "lotniczy": dict(pos=(-14, -10, 22), look=(2.3, 12.0, 1.5), lens=28),
}
v = VIEWS[VIEW]
co.location = v["pos"]; cam.lens = v["lens"]; cam.sensor_width = 36
d = Vector(v["look"]) - Vector(v["pos"])
co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

# ---------------- render ----------------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.resolution_x = WIDTH; scene.render.resolution_y = int(WIDTH * 0.625)
scene.render.image_settings.file_format = "JPEG"; scene.render.image_settings.quality = 92
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -0.6
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
out = f"render_{VIEW}.jpg"
scene.render.filepath = "//" + out
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("ZAPISANO", out)
