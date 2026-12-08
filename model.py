"""Model domu: jedno źródło danych dla modelu 3D, rzutów i przekroju.

Układ współrzędnych (metry):
  x – w poprzek domu, 0 = wewnętrzne lico lewego muru (strona holu i schodów), w prawo rośnie
  y – w głąb działki, 0 = wewnętrzne lico ściany frontowej (ulica), w stronę ogródka rośnie
  z – w górę, 0 = podłoga parteru
Wymiary pomieszczeń: z planu aktualnego (mur surowy), wysokości: pomiary właściciela,
reszta to założenia oznaczone w ASSUMPTIONS.
"""
import json, math

# ---------- założenia i stałe ----------
T_SIDE = 0.16      # mury boczne (między domami) ❓  (1932: front 5,00 m, wnętrze 4,68)
T_FRONT = 0.28     # ściana frontowa ❓
T_REAR = 0.28      # ściana tylna domu głównego ❓
W_IN = 4.68        # szerokość wnętrza domu głównego (plan aktualny)
D_IN = 8.00        # głębokość wnętrza domu głównego (plan aktualny)
XL, XR = -T_SIDE, W_IN + T_SIDE
YF, YR = -T_FRONT, D_IN + T_REAR

F1 = 3.00          # poziom podłogi piętra 1 (1932: kondygnacje po 3,00)
F2 = 6.00          # poziom podłogi poddasza
H0 = 2.70          # parter: podłoga–sufit (pomiar)
H1 = 2.69          # piętro 1: podłoga–sufit (pomiar)
KNEE = 0.60        # ścianka kolankowa poddasza (1932: 0,60) ❓
PITCH = 51.0       # kąt dachu głównego, odczyt z elewacji 1932 ❓
TAN = math.tan(math.radians(PITCH))
EAVE = F2 + KNEE                    # 6.60 (1932: 6,70 do okapu)
RIDGE = EAVE + (XR - XL) / 2 * TAN  # ok. 9.69
ROOF_T = 0.25

# przybudówka
AX_IN = 2.53       # szerokość wnętrza (kuchnia 253)
AXR = AX_IN + 0.20 # prawa ściana z oknami ❓ 20 cm
AY0 = YR
AW = AXR - XL      # szerokość przybudówki z murami
A_EAVE = 2.70      # okap z prawej ❓
A_HIGH = 3.60      # najwyżej przy lewym murze ❓
T_A = 0.10         # ścianki działowe w przybudówce ❓
# odcinki wzdłuż (plan aktualny)
K0 = AY0; K1 = K0 + 5.82                 # kuchnia
Z0 = K1 + T_A; Z1 = Z0 + 4.34            # pas: spiżarnia/łazienka/pralnia + hol
O0 = Z1 + T_A; O1 = O0 + 2.95            # oranżeria
AY1 = O1 + 0.20                          # tylna ściana oranżerii ❓ 20 cm

# posadzka parteru (od góry): chape + PUR + chudziak
CHAPE = 0.07       # ❓ średnia grubość chape (różna per pomieszczenie)
PUR = 0.11         # pianka PUR natryskowa (właściciel)
CHUD = 0.11        # chudziak (właściciel, 07.12.2026)

E = []      # elementy
ROOMS = []  # pomieszczenia (etykiety)


def box(f, k, x0, y0, z0, x1, y1, z1):
    E.append({"t": "box", "f": f, "k": k, "b": [round(v, 3) for v in (min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1)]})


WINDOWS = []  # lista okien z oferty (do tabeli)


def W(poz, name, center, w_mm, h_mm, sill, color, out, transoms=(), mullions=(), panel=0, door_below=0.0, grid=None, lintel=False):
    """Okno z oferty Malec (gabaryt ramy w mm). Otwór w murze = rama + ok. 2 cm (po 1 cm z każdej strony).
    sill – spód otworu nad podłogą (m); door_below – drzwi pod oknem (np. nadświetle nad drzwiami)."""
    wo, ho = w_mm / 1000 + 0.02, h_mm / 1000 + 0.02
    o0, o1 = center - wo / 2, center + wo / 2
    spec = {"poz": poz, "name": name, "w": w_mm, "h": h_mm, "color": color, "out": out, "tr": list(transoms),
            "mu": list(mullions), "panel": panel, "grid": grid, "lintel": lintel, "z0": sill + (0.0 if sill + door_below < 0.005 else 0.01) + door_below}
    WINDOWS.append({"poz": poz, "name": name, "w": w_mm, "h": h_mm, "open": [round(wo * 1000), round(ho * 1000)]})
    return (round(o0, 3), round(o1, 3), round(sill, 3), round(sill + door_below + ho, 3), "win", spec)


def frame(f, axis, o0, o1, c0, c1, spec):
    """Rama okna + szprosy/ślemiona + szyba, osadzona ok. 5 cm od lica zewnętrznego."""
    w = spec["w"] / 1000; h = spec["h"] / 1000; z0 = spec["z0"]
    a0 = (o0 + o1) / 2 - w / 2; a1 = a0 + w
    dep = 0.068; t = 0.065
    if spec["out"] == "lo":
        d0 = c0 + 0.05; d1 = d0 + dep
    else:
        d1 = c1 - 0.05; d0 = d1 - dep
    k = "fr" + spec["color"]

    def b(s0, s1, zz0, zz1, kk=k, e0=d0, e1=d1):
        if axis == "x":
            box(f, kk, s0, e0, zz0, s1, e1, zz1)
        else:
            box(f, kk, e0, s0, zz0, e1, s1, zz1)
    b(a0, a0 + t, z0, z0 + h); b(a1 - t, a1, z0, z0 + h)
    b(a0, a1, z0, z0 + t); b(a0, a1, z0 + h - t, z0 + h)
    ztop = z0 + h
    for tr in spec["tr"]:
        zt = z0 + tr / 1000
        b(a0, a1, zt - t / 2, zt + t / 2)
        ztop = min(ztop, zt)
    for mu in spec["mu"]:
        am = a0 + mu / 1000
        b(am - t / 2, am + t / 2, z0, ztop)
    if spec["panel"]:
        b(a0, a1, z0, z0 + spec["panel"] / 1000, k, d0 + 0.015, d1 - 0.015)
    m = (d0 + d1) / 2
    b(a0 + t / 2, a1 - t / 2, z0 + t / 2, z0 + h - t / 2, "glass", m - 0.006, m + 0.006)
    # szprosy wiedeńskie (24 mm) w nadświetlu – podział wg elewacji z 1932 r.
    if spec.get("grid") and spec["tr"]:
        cols, rows = spec["grid"]
        zt = z0 + max(spec["tr"]) / 1000 + t / 2
        zb_ = z0 + h - t
        ga0, ga1 = a0 + t, a1 - t
        sb = 0.026
        for i in range(1, cols):
            ax = ga0 + (ga1 - ga0) * i / cols
            b(ax - sb / 2, ax + sb / 2, zt, zb_, k, m - 0.018, m + 0.018)
        for j in range(1, rows):
            zz = zt + (zb_ - zt) * j / rows
            b(ga0, ga1, zz - sb / 2, zz + sb / 2, k, m - 0.018, m + 0.018)
    # parapet zewnętrzny (kamień) i nadproże z cegły na rąb (elewacja frontowa)
    face = c0 if spec["out"] == "lo" else c1
    sgn = -1 if spec["out"] == "lo" else 1
    zop = spec["z0"] - 0.01
    if zop > 0.3:
        e0, e1 = sorted((face - sgn * 0.08, face + sgn * 0.06))
        b(o0 - 0.06, o1 + 0.06, zop - 0.06, zop, "sill", e0, e1)
    if spec.get("lintel"):
        e0, e1 = sorted((face - sgn * 0.02, face + sgn * 0.025))
        zh = z0 + h + 0.01
        b(o0 - 0.10, o1 + 0.10, zh, zh + 0.34, "lintel", e0, e1)
        e0, e1 = sorted((face - sgn * 0.02, face + sgn * 0.05))
        b(o0 - 0.14, o1 + 0.14, zh + 0.34, zh + 0.40, "sill", e0, e1)
    E.append({"t": "win", "f": f, "axis": axis, "a": [round(o0, 3), round(o1, 3)], "c": [c0, c1], "z": [round(z0, 3), round(z0 + h, 3)],
              "poz": spec["poz"], "frame": [spec["w"], spec["h"]], "door": z0 < 0.05 + (spec["z0"] - z0)})
    if z0 > spec.get("_floor", -1) and spec.get("door_leaf"):
        pass


def wall(f, k, axis, a0, a1, c0, c1, z0, z1, ops=()):
    """Ściana wzdłuż osi 'x' (stałe y w c0..c1) albo 'y' (stałe x). ops: (od, do, parapet, nadproże, rodzaj)."""
    def put(s0, s1, zz0, zz1, kk=k):
        if s1 - s0 < 1e-6 or zz1 - zz0 < 1e-6:
            return
        if axis == "x":
            box(f, kk, s0, c0, zz0, s1, c1, zz1)
        else:
            box(f, kk, c0, s0, zz0, c1, s1, zz1)
    cur = a0
    for op in sorted(ops, key=lambda o: o[0]):
        o0, o1, sill, head, kind = op[:5]
        put(cur, o0, z0, z1)
        put(o0, o1, z0, sill)
        put(o0, o1, min(head, z1), z1)
        if kind == "win":
            spec = op[5]
            frame(f, axis, o0, o1, c0, c1, spec)
            if spec["z0"] - sill > 0.3:  # drzwi pod nadświetlem
                dl = spec["z0"] - 0.02 - sill
                if axis == "x":
                    box(f, "door", o0 + 0.01, c0 + 0.06, sill, o1 - 0.01, c0 + 0.11, sill + dl)
                else:
                    box(f, "door", c1 - 0.11, o0 + 0.01, sill, c1 - 0.06, o1 - 0.01, sill + dl)
                E.append({"t": "door", "f": f, "axis": axis, "a": [o0, o1], "c": [c0, c1], "z": [sill, sill + dl]})
        elif kind == "door":
            E.append({"t": "door", "f": f, "axis": axis, "a": [o0, o1], "c": [c0, c1], "z": [sill, head],
                      "sw": op[5] if len(op) > 5 else "+"})
        # kind == "open": przejście bez drzwi
        cur = o1
    put(cur, a1, z0, z1)


def prism_x(f, k, x0, x1, pts):
    E.append({"t": "px", "f": f, "k": k, "x": [x0, x1], "p": [[round(a, 3), round(b, 3)] for a, b in pts]})


def prism_y(f, k, y0, y1, pts):
    E.append({"t": "py", "f": f, "k": k, "y": [y0, y1], "p": [[round(a, 3), round(b, 3)] for a, b in pts]})


def slab_poly(f, k, pts, th):
    E.append({"t": "slab", "f": f, "k": k, "th": th, "p": [[round(c, 3) for c in p] for p in pts]})


def room(f, name, x0, y0, x1, y1, dims, area, note="", lp=None):
    d = {"f": f, "name": name, "r": [x0, y0, x1, y1], "dims": dims, "area": area, "note": note}
    if lp:
        d["lp"] = lp
    ROOMS.append(d)


def roof_main_z(x):
    return EAVE + TAN * min(x - XL, XR - x)


def gable(f, y0, y1, zbot, ops=(), inner=False):
    """Szczyt domu głównego (albo ścianka działowa poddasza, inner=True) jako pionowe pasy z otworami."""
    off = (ROOF_T / math.cos(math.radians(PITCH))) if inner else 0.04
    xa, xb = (0.0, W_IN) if inner else (XL, XR)

    def prof(x):
        return roof_main_z(x) - off

    def strip(s0, s1, zlo):
        xs = [s0] + ([2.34] if s0 < 2.34 < s1 else []) + [s1]
        pts = [(s0, zlo)] + [(x, max(prof(x), zlo)) for x in xs] + [(s1, zlo)]
        # pts in (x,z) order: bottom-left, top..., bottom-right
        E.append({"t": "py", "f": f, "k": "int" if inner else "ext", "y": [y0, y1],
                  "p": [[round(a, 3), round(b, 3)] for a, b in pts]})
    cur = xa
    for op in sorted(ops, key=lambda o: o[0]):
        o0, o1, sill, head, kind = op[:5]
        strip(cur, o0, zbot)
        if sill > zbot:
            box(f, "int" if inner else "ext", o0, y0, zbot, o1, y1, sill)
        strip(o0, o1, head)
        if kind == "win":
            frame(f, "x", o0, o1, y0, y1, op[5])
        else:
            E.append({"t": "door", "f": f, "axis": "x", "a": [o0, o1], "c": [y0, y1], "z": [sill, head],
                      "sw": op[5] if len(op) > 5 else "+"})
        cur = o1
    strip(cur, xb, zbot)


# ================= PARTER (f=0) =================
# posadzka
box(0, "floor", XL, YF, -CHAPE, XR, YR, 0)
box(0, "floor", XL, AY0, -CHAPE, AXR, AY1, 0)
# mury boczne domu głównego (lewy i prawy) – kondygnacja 0..F1
wall(0, "ext", "y", YF, YR, XL, 0, 0, F1)
wall(0, "ext", "y", YF, YR, W_IN, XR, 0, F1)
# front: drzwi wejściowe + okno salonu
wall(0, "ext", "x", 0, W_IN, YF, 0, 0, F1,
     [W(4, "Okienko nad drzwiami wejściowymi (+ drzwi)", 0.62, 1015, 480, 0.0, "21", "lo", door_below=2.15, lintel=True),
      W(1, "Salon", 3.095, 2125, 1985, 0.55, "21", "lo", transoms=[1285], grid=(7, 2), lintel=True)])
# obramienie drzwi wejściowych: pilastry z cegły z kamiennymi głowicami (wg elewacji 1932)
for px_ in (0.10 - 0.20, 1.14):
    box(0, "lintel", px_, YF - 0.07, 0, px_ + 0.20, YF, 2.55)
    box(0, "sill", px_ - 0.02, YF - 0.09, 2.55, px_ + 0.22, YF, 2.62)
# narożniki frontu
box(0, "ext", XL, YF, 0, 0, 0, F1); box(0, "ext", W_IN, YF, 0, XR, 0, F1)
# tył domu głównego: drzwi 77 do kuchni, okno 156 jadalni (na zewnątrz, na przejście)
wall(0, "ext", "x", 0, W_IN, D_IN, YR, 0, F1,
     [(1.74, 2.46, 0.0, 2.10, "open"),  # jadalnia → kuchnia: przejście bez drzwi (26.11)
      W(10, "Jadalnia – drzwi balkonowe", 3.765, 1540, 2730, 0.0, "09", "hi", transoms=[2150], mullions=[770], panel=660)])
box(0, "ext", XL, D_IN, 0, 0, YR, F1); box(0, "ext", W_IN, D_IN, 0, XR, YR, F1)
# hol wejściowy: ściana do salonu i ściana z drzwiami na końcu holu
wall(0, "int", "y", 0, 3.49, 1.23, 1.37, 0, H0)
wall(0, "int", "x", 0, 1.23, 3.39, 3.49, 0, H0, [(0.20, 1.03, 0.0, 2.10, "door")])
# ściana salon | jadalnia: ok. 36–40 cm muru + przejście 280 z nadprożem poniżej sufitu ❓ wysokość
box(0, "int", 1.30, 3.95, 0, 1.70, 4.05, H0)
box(0, "int", 1.70, 3.95, 2.45, W_IN, 4.05, H0)
# pom. gospodarcze przy schodach
wall(0, "int", "y", 6.49, D_IN, 0.80, 0.86, 0, H0)
wall(0, "int", "x", 0.86, 1.74, 6.49, 6.55, 0, H0, [(0.95, 1.60, 0.0, 2.00, "door")])
wall(0, "int", "y", 6.55, D_IN, 1.68, 1.74, 0, H0)
# komin (nieczynny) przy prawym murze salonu
box(0, "chim", W_IN - 0.32, 1.55, 0, W_IN, 2.37, F1)
# schody parter → piętro 1 (schematycznie ❓) – wzdłuż lewego muru, w górę w stronę tyłu
n = 16
for i in range(n):
    y0 = 4.90 + i * (3.05 / n)
    box(0, "stair", 0.02, y0, i * F1 / n, 0.78, y0 + 3.05 / n, (i + 1) * F1 / n)

# --- przybudówka ---
# lewy mur: jedna prosta linia z domem głównym; góra idzie po dachu (najwyżej w środku, nisko przy końcach – koperta)
prism_x(0, "ext", XL, 0, [(AY0, 0), (AY1, 0), (AY1, A_EAVE), (AY1 - AW, A_HIGH), (AY0 + AW, A_HIGH), (AY0, A_EAVE)])
# prawa ściana z oknami (kuchnia ×2, oranżeria – przeszklenie)
POST = 0.10  # stalowy słup nośny w narożniku oranżerii ❓ 10 × 10 cm
wall(0, "ext", "y", AY0, AY1 - POST, AX_IN, AXR, 0, A_EAVE,
     [W(12, "Kuchnia (bliżej domu) ❓", 9.95, 1660, 1735, 0.70, "09", "hi", mullions=[400, 1260]),
      W(11, "Kuchnia (dalej) ❓", 12.95, 1570, 1495, 0.93, "09", "hi", mullions=[400, 1170]),
      W(9, "Korytarz do oranżerii", 16.45, 475, 590, 1.40, "09", "hi"),
      W(13, "Oranżeria – bok (drzwi 2-skrz. + fix przy słupie)", AY1 - POST - 1.06, 2100, 2300, 0.0, "09", "hi", mullions=[850, 1700])])
# tylna ściana oranżerii z oknem
wall(0, "ext", "x", 0, AXR - POST, O1, AY1, 0, A_EAVE,
     [W(14, "Oranżeria – tył (drzwi 2-skrz. + fix przy słupie)", AXR - POST - 1.06, 2100, 2300, 0.0, "09", "hi", mullions=[850, 1700])])
# narożnik oranżerii: okna stykają się tylko na stalowym słupie
box(0, "steel", AXR - POST, AY1 - POST, 0, AXR, AY1, A_EAVE)
box(0, "ext", XL, O1, 0, 0, AY1, A_EAVE)
# ścianka kuchnia | pas pomieszczeń: drzwi do spiżarni i przejście do holu
wall(0, "int", "x", 0, AX_IN, K1, Z0, 0, 2.50, [(0.80, 1.45, 0.0, 2.05, "door"), (1.68, 2.50, 0.0, 2.10, "open")])
# ścianka pas | oranżeria: przejście z holu
wall(0, "int", "x", 0, AX_IN, Z1, O0, 0, 2.50, [(1.68, 2.50, 0.0, 2.10, "open")])
# ścianka wzdłuż holu (spiżarnia/łazienka/pralnia po lewej, hol po prawej)
SP1 = Z0 + 1.07; LZ0 = SP1 + T_A; LZ1 = LZ0 + 1.69; PR0 = LZ1 + T_A
wall(0, "int", "y", Z0, Z1, 1.55, 1.65, 0, 2.50, [(LZ0 + 0.55, LZ0 + 1.25, 0.0, 2.05, "door"), (PR0 + 0.40, PR0 + 1.10, 0.0, 2.05, "door")])
wall(0, "int", "x", 0, 1.55, SP1, LZ0, 0, 2.50)
wall(0, "int", "x", 0, 1.55, LZ1, PR0, 0, 2.50)

room(0, "Hol", 0, 0, 1.23, 3.39, "123 × 339", "4,27 m²")
room(0, "Salon", 1.37, 0, W_IN, 3.95, "316 × 395,5*", "ok. 12,2 m²", "* pomiar właściciela, w świetle")
room(0, "Jadalnia", 1.74, 4.05, W_IN, D_IN, "281 × 395*", "ok. 11,1 m²", "* pomiar właściciela, w świetle")
room(0, "Schody / piwnica", 0, 4.9, 0.8, 6.4, "szer. 75", "2,33 m²")
room(0, "Pom. gosp.", 0.86, 6.55, 1.68, D_IN, "", "1,13 m²")
room(0, "Kuchnia", 0, K0, AX_IN, K1, "253 × 582", "14,87 m²")
room(0, "Spiżarnia", 0, Z0, 1.55, SP1, "155 × 107", "1,67 m²")
room(0, "Łazienka", 0, LZ0, 1.55, LZ1, "155 × 169", "2,65 m²")
room(0, "Pralnia", 0, PR0, 1.55, Z1, "155 × 129", "2,02 m²")
room(0, "Hol", 1.65, Z0, AX_IN, Z1, "89 × 434", "3,86 m²")
room(0, "Oranżeria", 0, O0, AX_IN, O1, "254 × 295", "7,61 m²")

# ================= PIĘTRO 1 (f=1) =================
# strop nad parterem (podłoga piętra) z otworem na schody x 0..0.87, y 4.9..8
def slab_with_hole(f, z0, z1, hole):
    hx0, hy0, hx1, hy1 = hole
    box(f, "slab", 0, 0, z0, W_IN, hy0, z1)
    box(f, "slab", hx1, hy0, z0, W_IN, D_IN, z1)
    box(f, "slab", 0, hy1, z0, hx1, D_IN, z1) if hy1 < D_IN else None

slab_with_hole(1, H0, F1, (0, 4.90, 0.87, D_IN))
wall(1, "ext", "y", YF, YR, XL, 0, F1, F2)
wall(1, "ext", "y", YF, YR, W_IN, XR, F1, F2)
wall(1, "ext", "x", 0, W_IN, YF, 0, F1, F2,
     [W(5, "Sypialnia – okno lewe", 1.235, 1320, 1915, F1 + 0.55, "21", "lo", transoms=[1185], mullions=[660], grid=(4, 2), lintel=True),
      W(5, "Sypialnia – okno prawe", 3.375, 1320, 1915, F1 + 0.55, "21", "lo", transoms=[1185], mullions=[660], grid=(4, 2), lintel=True)])
box(1, "ext", XL, YF, F1, 0, 0, F2); box(1, "ext", W_IN, YF, F1, XR, 0, F2)
wall(1, "ext", "x", 0, W_IN, D_IN, YR, F1, F2,
     [W(7, "Półpiętro 1 (klatka) ❓ wysokość", 0.85, 970, 1230, F1 + 1.25, "09", "hi"),
      W(6, "Łazienka piętro 1", 3.745, 1360, 1830, F1 + 0.75, "09", "hi", transoms=[1130], mullions=[680])])
box(1, "ext", XL, D_IN, F1, 0, YR, F2); box(1, "ext", W_IN, D_IN, F1, XR, YR, F2)
# ściana sypialnia | tył (drzwi do sypialni)
wall(1, "int", "x", 0, W_IN, 3.99, 4.19, F1, F1 + H1, [(0.70, 1.41, F1, F1 + 2.10, "door", "-")])  # do sypialni (otwierane do wewnątrz)
# ściana korytarz | łazienka (drzwi do łazienki)
wall(1, "int", "y", 4.19, D_IN, 1.69, 1.88, F1, F1 + H1, [(4.47, 4.94, F1, F1 + 2.05, "door")])
# balustrada przy otworze schodowym ❓
box(1, "rail", 0.82, 4.90, F1, 0.87, 6.80, F1 + 1.0)
# komin przez piętro
box(1, "chim", W_IN - 0.32, 1.55, F1, W_IN, 2.37, F2)
# schody piętro 1 → poddasze (schematycznie ❓)
for i in range(n):
    y1 = 7.95 - i * (2.45 / n)
    box(1, "stair", 0.90, y1 - 2.45 / n, F1 + i * (F2 - F1) / n, 1.66, y1, F1 + (i + 1) * (F2 - F1) / n)

room(1, "Sypialnia", 0, 0, W_IN, 3.99, "463 × 399", "17,26 m²")
room(1, "Łazienka", 1.88, 4.19, W_IN, D_IN, "272 × 377", "10,37 m²")
room(1, "Klatka / korytarz", 0, 4.19, 1.69, D_IN, "169 × 375", "6,27 m²", lp=[1.25, 5.2])

# ================= PODDASZE (f=2) =================
slab_with_hole(2, F1 + H1, F2, (0, 5.44, 1.70, 7.95))
# ścianki kolankowe (mury boczne do okapu)
box(2, "ext", XL, YF, F2, 0, YR, EAVE)
box(2, "ext", W_IN, YF, F2, XR, YR, EAVE)
# szczyt frontowy z oknem biura 2, szczyt tylny z oknami klatki i biura
gable(2, YF, 0, F2, [W(2, "Biuro Marceliny (biuro 2, od ulicy)", 2.455, 1015, 1535, F2 + 0.75, "21", "lo", transoms=[885], grid=(3, 2), lintel=True)])
gable(2, D_IN, YR, F2, [W(8, "Półpiętro 2 (klatka poddasza) ❓ wysokość", 1.15, 960, 935, F2 + 0.30, "09", "hi"),
                        W(3, "Biuro Michała (od tyłu)", 2.60, 865, 1260, F2 + 0.75, "09", "hi", transoms=[780], grid=(3, 1))])
# ścianka biuro 2 | tył (drzwi) – po profilu dachu
gable(2, 3.94, 4.04, F2, [(0.88, 1.59, F2, F2 + 2.05, "door", "-")], inner=True)
# ścianka klatka | biuro (drzwi)
wall(2, "int", "y", 4.04, D_IN, 1.78, 1.89, F2, F2 + 2.60, [(4.12, 4.82, F2, F2 + 2.05, "door")])
box(2, "rail", 0.45, 5.39, F2, 1.045, 5.44, F2 + 1.0)
# komin przez poddasze i ponad dach
box(2, "chim", W_IN - 0.32, 1.55, F2, XR, 2.37, RIDGE + 0.35)

room(2, "Klatka schodowa", 0, 4.04, 1.78, D_IN, "178 × 394", "7,02 m²", lp=[0.89, 6.9])
room(2, "Biuro", 1.89, 4.04, W_IN, D_IN, "278 × 394", "10,95 m²")
room(2, "Biuro 2", 0, 0, W_IN, 3.94, "468 × 394", "18,44 m²")

# ================= DACHY (f=3) =================
OV, OVG = 0.30, 0.15  # okap boczny, okap na szczycie
xa, xb = XL - OV, XR + OV
za = EAVE - OV * TAN
slab_poly(3, "roof", [(xa, YF - OVG, za), (xa, YR + OVG, za), (2.34, YR + OVG, RIDGE), (2.34, YF - OVG, RIDGE)], ROOF_T)
slab_poly(3, "roof", [(2.34, YF - OVG, RIDGE), (2.34, YR + OVG, RIDGE), (xb, YR + OVG, za), (xb, YF - OVG, za)], ROOF_T)
# przybudówka: jednospadowy, najwyżej przy lewym murze, oba końce ścięte (koperta)
slab_poly(3, "roof2", [(XL, AY0 + AW, A_HIGH), (XL, AY1 - AW, A_HIGH), (AXR, AY1, A_EAVE), (AXR, AY0, A_EAVE)], 0.18)
slab_poly(3, "roof2", [(XL, AY0, A_EAVE), (XL, AY0 + AW, A_HIGH), (AXR, AY0, A_EAVE)], 0.18)
slab_poly(3, "roof2", [(XL, AY1 - AW, A_HIGH), (XL, AY1, A_EAVE), (AXR, AY1, A_EAVE)], 0.18)


# ================= OGRÓD (f=4) =================
# Projekt ogrodu (luty 2025), rzut 1:50; przeliczenie z rysunku: ok. 66 px/m wzdłuż, 65 px/m w poprzek ❓.
# Rysunek: góra = parkan po stronie przejścia (u nas x = XR), dół = granica przy lewym murze (x = XL),
# prawy brzeg = dom. Kolumna px 900 = tylna ściana oranżerii.
GPX_Y, GPX_X = 66.0, 65.0
GY1 = AY1 + (900 - 115) / GPX_Y          # koniec ogrodu (tylny parkan)
FENCE_H = 1.80                            # ❓ wysokość parkanów
PLANTS = []                               # (nazwa, x, y) do opisów na rzucie


def G(px, py):
    """Punkt z rysunku ogrodu (px, py w pikselach podglądu 2000 px) -> (x, y) w metrach."""
    return XR - (py - 140) / GPX_X, AY1 + (900 - px) / GPX_Y


def grect(f, k, px0, py0, px1, py1, z0, z1):
    xa, ya = G(px0, py0); xb, yb = G(px1, py1)
    box(f, k, max(min(xa, xb), XL), min(ya, yb), z0, min(max(xa, xb), XR), max(ya, yb), z1)


def tree(name, px, py, h, cr, ch, color, trunk=None):
    x, y = G(px, py)
    E.append({"t": "tree", "f": 4, "x": round(x, 2), "y": round(y, 2), "h": h, "r": cr, "ch": ch, "c": color, "tr": trunk or h - ch})
    PLANTS.append((name, round(x, 2), round(y, 2), cr))


def shrub(name, px, py, r, h, color, label=True):
    x, y = G(px, py)
    E.append({"t": "shrub", "f": 4, "x": round(x, 2), "y": round(y, 2), "r": r, "h": h, "c": color})
    if label:
        PLANTS.append((name, round(x, 2), round(y, 2), r))


def cyl(name, px, py, r, h, color):
    x, y = G(px, py)
    E.append({"t": "cyl", "f": 4, "x": round(x, 2), "y": round(y, 2), "r": r, "h": h, "c": color})
    PLANTS.append((name, round(x, 2), round(y, 2), r))


# posadzka z belgijskiego niebieskiego kamienia (ogród) i w przejściu przy domu
box(4, "pave", XL, AY1, -0.15, XR, G(480, 0)[1], -0.11)
box(4, "pave", AXR, AY0, -0.15, XR - 0.92, AY1, -0.11)
# rabaty (lekko wyniesione)
grect(4, "bed", 115, 140, 245, 465, -0.15, -0.07)        # pod wiśniami
grect(4, "bed", 255, 410, 480, 465, -0.15, -0.07)        # pod pergolą (pnącza)
grect(4, "bed", 480, 330, 770, 465, -0.15, -0.07)        # rabata dolna
grect(4, "bed", 480, 140, 560, 230, -0.15, -0.07)        # przy magnolii
box(4, "bed", XR - 0.92, AY0, -0.15, XR, AY1, -0.07)      # rabata w przejściu przy parkanie
grect(4, "bed", 900, 140, 1040, 200, -0.15, -0.07)        # przy kranie / zielonej ścianie
# parkany drewniane ❓ 1,80 m
box(4, "fence", XR, AY0, -0.15, XR + 0.03, GY1, FENCE_H)
box(4, "fence", XL - 0.03, AY1, -0.15, XL, GY1, FENCE_H)
box(4, "fence", XL - 0.03, GY1, -0.15, XR + 0.03, GY1 + 0.03, FENCE_H)
# taras drewniany pod pergolą + pergola (słupy, belki, rygle) – wys. 2,40 ❓
grect(4, "deck", 255, 145, 480, 410, -0.15, -0.05)
px0, py0 = G(255, 145); px1, py1 = G(480, 410)
xa, xb = min(px0, px1), max(px0, px1); ya, yb = min(py0, py1), max(py0, py1)
for (xx, yy) in [(xa, ya), (xa, yb), (xb, ya), (xb, yb), (xa, (ya + yb) / 2), (xb, (ya + yb) / 2)]:
    box(4, "wood", xx - 0.06, yy - 0.06, 0, xx + 0.06, yy + 0.06, 2.40)
box(4, "wood", xa - 0.06, ya - 0.1, 2.25, xa + 0.06, yb + 0.1, 2.40)
box(4, "wood", xb - 0.06, ya - 0.1, 2.25, xb + 0.06, yb + 0.1, 2.40)
yy = ya + 0.1
while yy < yb:
    box(4, "wood", xa - 0.15, yy, 2.40, xb + 0.15, yy + 0.05, 2.52)
    yy += 0.30
# regał drewniany przy górnym parkanie (w pergoli)
box(4, "wood", xb - 0.40, ya + 0.3, 0, xb - 0.05, yb - 0.3, 2.0)
# pnącza na pergoli (winorośle 'Iza Zaliwska', 'Arkadia')
for py_ in (330, 410):
    E.append({"t": "shrub", "f": 4, "x": round(xa + 0.2, 2), "y": round(G(py_, 0)[1], 2), "r": 0.55, "h": 0.6, "c": "#5f8f3a", "z": 2.3})
PLANTS.append(("winorośle (pergola)", round(xa + 0.2, 2), round(G(370, 0)[1], 2), 0.5))
# zbiornik z wodotryskiem (aluminium, 20 cm)
grect(4, "alu", 490, 268, 615, 325, -0.11, 0.20)
grect(4, "water", 497, 274, 608, 319, 0.20, 0.205)
# leżak drewniany ze skrzynią-schowkiem
grect(4, "wood", 570, 145, 695, 200, -0.11, 0.42)
# donica L na zioła i warzywa (aluminium, 50 cm)
grect(4, "alu", 700, 145, 895, 180, -0.11, 0.50)
grect(4, "alu", 700, 180, 765, 265, -0.11, 0.50)
grect(4, "bed", 705, 149, 890, 176, 0.50, 0.53)
grect(4, "bed", 704, 176, 761, 261, 0.50, 0.53)
# ogród wertykalny 250 × 220 przy narożniku przybudówki, na parkanie przejścia
box(4, "green", XR - 0.12, AY1 - 1.25, 0.05, XR - 0.01, AY1 + 1.25, 2.25)
# dwa kwadratowe elementy na końcu przejścia (bez opisu w projekcie) ❓
grect(4, "alu", 1755, 190, 1780, 215, -0.11, 0.45)
grect(4, "alu", 1785, 200, 1810, 225, -0.11, 0.45)

# drzewa
for py_ in (210, 300, 390):
    tree("wiśnia 'Amanogawa'", 170, py_, 4.5, 0.55, 3.4, "#7fa35a")
tree("magnolia 'Burgundy Star'", 540, 182, 4.0, 0.5, 2.8, "#6f9b4f")
tree("ambrowiec 'Gumball'", 1080, 168, 3.0, 0.75, 1.5, "#5c8a3c", trunk=1.6)
# rabata dolna
for px_ in (550, 628, 707):
    tree("dereń kousa 'Flower Tower'", px_, 405, 2.6, 0.55, 1.9, "#86ad5e", trunk=0.7)
shrub("cis 'Farmen' (kula)", 585, 360, 0.42, 0.85, "#2f5a33")
shrub("cis 'Farmen' (kula)", 752, 365, 0.42, 0.85, "#2f5a33")
shrub("hortensja dębolistna 'Snowflake'", 500, 410, 0.5, 1.1, "#9ab96e")
shrub("hortensja 'Kurenai'", 662, 348, 0.45, 0.9, "#b6869a")
shrub("skimia 'Rubella'", 762, 418, 0.35, 0.6, "#6d7f4a")
# przejście przy domu
for px_ in (1165, 1225, 1290):
    cyl("cis kolumnowy 'Fastigiata Robusta'", px_, 170, 0.28, 2.2, "#24472a")
for px_ in (1420, 1485, 1550):
    shrub("hortensja 'Preziosa'", px_, 175, 0.42, 1.0, "#c28aa6")
shrub("różanecznik 'Blutopia'", 1625, 178, 0.5, 1.1, "#8b6fa8")
for px_ in (1360, 1690):
    cyl("bambus fargesia 'Black Cherry'", px_, 172, 0.32, 2.4, "#88b35a")
# byliny (kępy) – symbolicznie
for (px_, py_) in [(130, 250), (220, 250), (130, 345), (225, 345), (480, 365), (700, 445), (300, 440), (430, 440),
                   (950, 170), (1130, 175), (1330, 175), (1590, 178), (1720, 176), (1760, 240)]:
    shrub("", px_, py_, 0.22, 0.35, "#6e9a48", label=False)

# oświetlenie (propozycja projektanta)
LIGHTS = []
for px_ in (1095, 1225, 1365, 1500, 1635, 1765):
    x, y = G(px_, 140); LIGHTS.append(("kinkiet", XR - 0.04, y, 1.55))
for py_ in (210, 300, 390):
    x, y = G(190, py_); LIGHTS.append(("reflektor", x, y, 0.05))
for (px_, py_) in [(535, 192), (683, 340)]:
    x, y = G(px_, py_); LIGHTS.append(("lampa", x, y, 0.6))
x, y = G(565, 298); LIGHTS.append(("wodotrysk", x, y, 0.21))
for (n_, x, y, z) in LIGHTS:
    E.append({"t": "light", "f": 4, "kind": n_, "x": round(x, 2), "y": round(y, 2), "z": z})
x, y = G(900, 140); E.append({"t": "light", "f": 4, "kind": "kran", "x": round(XR - 0.05, 2), "y": round(y, 2), "z": 0.6})

GLABELS = []
for (n_, px_, py_, z_) in [("Pergola z regałem", 370, 280, 2.9), ("Zbiornik z wodotryskiem", 552, 296, 0.8), ("Leżak ze skrzynią", 632, 172, 1.0),
                         ("Donica na zioła", 735, 222, 1.1), ("Wiśnie 'Amanogawa'", 170, 300, 5.0), ("Rabata dolna", 625, 400, 2.9),
                         ("Ogród wertykalny", 900, 150, 2.7), ("Przejście przy domu", 1350, 230, 2.6)]:
    x_, y_ = G(px_, py_); GLABELS.append({"name": n_, "x": round(x_, 2), "y": round(y_, 2), "z": z_})

GARDEN_ITEMS = [
    ("Wiśnie 'Amanogawa'", "3 szt., koniec ogrodu, pod nimi rabata i reflektory"),
    ("Pergola z regałem", "drewniana, ok. %.1f × %.1f m, wys. 2,40 m (zał.)" % (xb - xa, yb - ya)),
    ("Zbiornik z wodotryskiem", "aluminium, wys. 20 cm"),
    ("Leżak ze skrzynią", "drewniany, przy magnolii"),
    ("Donica L na zioła", "aluminium, wys. 50 cm, obok kran"),
    ("Posadzka", "Belgische blauwe hardsteen, szara"),
    ("Ogród wertykalny", "250 × 220 cm na parkanie przy narożniku przybudówki"),
    ("Przejście przy domu", "ambrowiec, 3 cisy kolumnowe, 3 hortensje, różanecznik, 2 bambusy; 6 kinkietów"),
]

# okno dachowe (Velux) w biurze 2 – w osi pokoju ❓ połać lewa (prawą zajmuje komin), rozmiar 78 × 118 (MK06), wysokość na połaci
VX_W, VX_L = 0.78, 1.18
VY_C = 3.94 / 2
_dx = VX_L * math.cos(math.radians(PITCH))
VX0, VX1 = 1.06 - _dx / 2, 1.06 + _dx / 2  # lewa połać (po prawej jest komin) ❓


def _rz(x, off):
    return roof_main_z(x) + off
slab_poly(3, "velux", [(VX0, VY_C - VX_W / 2, _rz(VX0, 0.07)), (VX0, VY_C + VX_W / 2, _rz(VX0, 0.07)),
                       (VX1, VY_C + VX_W / 2, _rz(VX1, 0.07)), (VX1, VY_C - VX_W / 2, _rz(VX1, 0.07))], 0.08)
g = 0.07
slab_poly(3, "glass", [(VX0 + g, VY_C - VX_W / 2 + g, _rz(VX0 + g, 0.085)), (VX0 + g, VY_C + VX_W / 2 - g, _rz(VX0 + g, 0.085)),
                       (VX1 - g, VY_C + VX_W / 2 - g, _rz(VX1 - g, 0.085)), (VX1 - g, VY_C - VX_W / 2 + g, _rz(VX1 - g, 0.085))], 0.01)
E.append({"t": "skylight", "f": 2, "r": [round(VX0, 3), round(VY_C - VX_W / 2, 3), round(VX1, 3), round(VY_C + VX_W / 2, 3)]})
WINDOWS.append({"poz": "–", "name": "Biuro 2 – okno dachowe (Velux) w osi pokoju ❓ połać i rozmiar", "w": 780, "h": 1180, "open": [780, 1180]})

# ================= POD POSADZKĄ (f=5): warstwy i kanalizacja =================
# Warstwy posadzki parteru od góry: chape (różna) + PUR 11 cm + chudziak 11 cm.
CH_TOP = -(CHAPE + PUR)       # wierzch chudziaka
CH_BOT = CH_TOP - CHUD        # spód chudziaka
PR = 0.055                    # promień rury Ø 110

for (x0, y0, x1, y1) in [(0, 0, W_IN, D_IN), (0, AY0, AX_IN, O1)]:
    box(5, "chud", x0, y0, CH_BOT, x1, y1, CH_TOP)
    box(5, "pur", x0, y0, CH_TOP, x1, y1, CH_TOP + PUR)

# głębokości osi rur (od spodu chudziaka w dół; odczyt właściciela)
Z_DEEP = CH_BOT - 0.40 - PR   # dom główny, dolna warstwa: szara do ulicy + deszczówka (ok. 40 cm pod chudziakiem)
Z_UP = CH_BOT - 0.03 - PR     # dom główny, górna warstwa: piony z piętra (kilka cm pod chudziakiem)
Z_ANX = CH_BOT - 0.125 - PR   # przybudówka: szara (10–15 cm pod chudziakiem)
Z_WC = Z_ANX - 2 * PR - 0.01  # przybudówka: WC do szamba, 1 cm pod szarą
OUT = 0.30                    # rury wyprowadzone 30 cm za lico muru (dalej – następny etap)
XW = W_IN + 0.08              # oś pionów w prawym murze (strona kominka)
A_OUT = AXR + OUT             # za prawą ścianą przybudówki
R_OUT = YR + OUT              # za tylną ścianą domu głównego
PIPES = []                    # (kod, opis, układ) do tabeli


def pipe(k, code, desc, pts, sysname):
    E.append({"t": "pipe", "f": 5, "k": k, "r": PR, "code": code, "p": [[round(v, 3) for v in q] for q in pts]})
    PIPES.append((code, desc, sysname))


def ay(d):
    """y w przybudówce: d = odległość od tylnej ściany domu głównego (odczyt z planu z opisami)"""
    return YR - 0.09 + d

# --- na zewnątrz (v7): przejście przy przybudówce, wg szkicu v6 zatwierdzonego przez właściciela 07.12.2026
ZG = -0.10                    # teren w przejściu ❓ (10 cm poniżej podłogi)
PW = 1.96                     # szerokość przejścia (projekt ogrodu 1:50)
XF = AXR + PW                 # lico muru sąsiada
TD = PW - 0.15                # zbiorniki: Ø zewn. (szambo 15 cm od muru sąsiada)
TR = TD / 2
T_TOP = CH_BOT - 0.03         # strop kręgów – pod chudziakiem (deszczówka wchodzi ¼ pod przybudówkę)
T_BOT = ZG - 2.10             # dno: wlot ok. 0,6 m pod terenem + 1,5 m wody ❓
TX, TY = AXR + 0.40 * TR, YR + 4.85   # deszczówka: 4,85 m od tylnej ściany domu głównego
SX_, SY = AXR + TR, YR + 8.60         # szambo: 8,6 m, styka się z murem przybudówki
RP = 0.1575                   # studzienki PE Ø 315
R1, R2, R3 = (3.38, 9.55), (3.46, 10.94), (3.90, 11.59)
YJ = (3.45, 8.75)             # trójnik Y: szara + odpływ szamba razem w S1
TANKS = []


def well(k, name, x, y, r, z0, z1, code=None):
    E.append({"t": "well", "f": 5, "k": k, "x": round(x, 3), "y": round(y, 3), "r": round(r, 3), "z": [round(z0, 3), round(z1, 3)], "code": code or ""})
    TANKS.append((code or "", name))


box(5, "grunt", AXR, YR, ZG - 0.01, XF, AY1, ZG)
well("tank_d", "Zbiornik deszczówki – kręgi betonowe Ø ≈ 1,81 m, ok. 3 m³, ¼ pod przybudówką", TX, TY, TR, T_BOT, T_TOP, "ZD")
well("tank_s", "Szambo – kręgi betonowe Ø ≈ 1,81 m, ok. 3 m³, w osi przejścia, przy murze przybudówki", SX_, SY, TR, T_BOT, T_TOP, "ZS")
for (cx, cy) in [(TX + 0.35, TY), (SX_, SY)]:  # włazy
    well("lid", "", cx, cy, 0.30, T_TOP, ZG + 0.02)
TANKS.pop(); TANKS.pop()
well("p_grey", "R1 – sifonput PE Ø 315, 1 × 110 + syfon 110 (szara woda)", *R1, RP, ZG - 0.95, ZG, "R1")
well("p_rain", "R2 – toezichtput PE Ø 315, 2 × 110 (górny przelew deszczówki → D1)", *R2, RP, ZG - 0.85, ZG, "R2")
well("p_out", "R3 – toezichtput PE Ø 315, 3 × 110 (rewizja szamba + dolny przelew deszczówki)", *R3, RP, ZG - 0.95, ZG, "R3")

# --- dom główny, dolna warstwa
pipe("p_grey", "S1", "Szara woda + odpływ szamba do ulicy – od trójnika Y w przejściu, ukośnie pod jadalnią i salonem (ok. 40 cm pod chudziakiem)",
     [(*YJ, Z_DEEP), (3.45, D_IN, Z_DEEP), (3.10, 0, Z_DEEP), (3.10, YF - OUT, Z_DEEP)], "szary → ulica")
pipe("p_rain", "D1", "Deszczówka do ulicy – od studzienki R2, równolegle do S1 (po stronie ulicy jeszcze niepodpięta)",
     [(3.60, 10.83, -0.55), (3.95, 10.30, -0.60), (3.95, 9.20, -0.66), (3.70, 8.60, -0.72), (3.70, D_IN, Z_DEEP), (3.35, 0, Z_DEEP), (3.35, YF - OUT, Z_DEEP)], "przelew górny → ulica")
# --- dom główny, górna warstwa: piony z łazienki na piętrze 1 w prawym murze
pipe("p_wc", "K4", "WC z piętra 1 – pion w prawym murze, pod jadalnią, w przejściu ukośnie do muru sąsiada i wzdłuż niego do szamba",
     [(XW, 5.80, F1), (XW, 5.80, Z_UP), (3.40, 6.50, Z_UP), (3.40, 8.60, -0.42), (4.40, 10.60, -0.48), (4.40, SY - 0.10, -0.58), (4.30, SY + 0.25, -0.60)], "sanitarny → szambo")
pipe("p_grey", "K5", "Prysznic, umywalki, wanna z piętra 1 – pion w prawym murze, w przejściu do węzła z S2 przed R1",
     [(XW, 6.90, F1), (XW, 6.90, Z_UP), (3.80, 6.90, Z_UP), (3.80, 8.55, -0.40), (3.05, 8.95, -0.44), (3.05, 9.95, -0.48), (3.22, 10.05, -0.50)], "szary → R1")
# --- przybudówka
XC = 2.07                     # rura zbiorcza wzdłuż prawej ściany
Y_K1, Y_LZ, Y_WC, Y_PR, Y_K6 = ay(1.86), LZ0 + 0.60, ay(8.52), PR0 + 0.60, ay(10.25)   # v8: Ł1 i K3 wg zdjęć 05.07.2025
Z_OUT = CH_TOP + 0.06         # v8: wyjścia Ø 110 kończą się tuż nad chudziakiem, dalej czarne Ø 50/75 w warstwie PUR
pipe("p_grey", "S2", "Szara rura zbiorcza przybudówki – wzdłuż ściany z oknami, przez prawą ścianę przy kuchni do R1",
     [(XC, Y_PR, Z_ANX), (XC, Y_K1, Z_ANX), (3.22, Y_K1, -0.50), (R1[0], R1[1] + RP, -0.52)], "szary → R1")
pipe("p_grey", "K1", "Kuchnia – zlew przy murze sąsiada (wyjście Ø 110 ok. 0,8 m od muru; v8)", [(0.85, Y_K1, Z_OUT), (0.85, Y_K1, Z_ANX), (XC, Y_K1, Z_ANX)], "szary")
pipe("p_grey", "K3", "Pralnia – odpływ (pralka, kotłownia)", [(0.90, Y_PR, Z_OUT), (0.90, Y_PR, Z_ANX), (XC, Y_PR, Z_ANX)], "szary")
pipe("p_grey", "Ł1", "Łazienka na dole – umywalka / prysznic", [(0.75, Y_LZ, Z_OUT), (0.75, Y_LZ, Z_ANX), (XC, Y_LZ, Z_ANX)], "szary")
pipe("p_wc", "K2", "WC na dole – osobno, 1 cm pod szarą, przez prawą ścianę prosto do szamba",
     [(1.17, Y_WC, 0), (1.17, Y_WC, Z_WC), (AXR + 0.35, Y_WC, Z_WC)], "sanitarny → szambo")
pipe("p_pass", "K6", "Przepust z pralni na ogródek (pusta rura, rezerwa) – wzdłuż przejścia do końca przybudówki",
     [(1.39, Y_K6, 0), (1.39, Y_K6, Z_ANX), (4.05, Y_K6, Z_ANX), (4.20, Y_K6 + 0.31, Z_ANX), (4.20, AY1, Z_ANX)], "przepust")
# --- przejście: studzienki, zbiorniki, rynny
pipe("p_grey", "Z1", "Z R1 (sifonput) do trójnika Y na S1", [(R1[0], R1[1] - RP, -0.62), (*YJ, Z_DEEP)], "szary → S1")
pipe("p_out", "Z2", "Odpływ z szamba – wzdłuż muru sąsiada do R3, dalej do trójnika Y na S1",
     [(4.05, SY - 0.80, -0.66), (4.20, SY - 1.70, -0.67), (4.20, 12.30, -0.69), (3.98, 11.72, -0.70), (3.88, 11.42, -0.71), (3.70, 9.20, -0.73), (*YJ, Z_DEEP)], "szambo → R3 → S1")
pipe("p_out", "Z3", "Dolny przelew zbiornika deszczówki (obecny) do R3", [(3.40, TY - 0.85, -0.60), (3.40, 11.85, -0.64), (3.50, 11.68, -0.66), (3.75, 11.62, -0.68)], "przelew dolny → R3")
pipe("p_rain", "Z4", "Górny przelew zbiornika (+10–15 cm) do R2", [(3.18, TY - 0.88, -0.48), (3.18, 11.20, -0.50), (3.33, 11.06, -0.52)], "przelew górny → R2")
pipe("p_rain", "RY1", "Rynna 1 – narożnik przy drzwiach z jadalni, wzdłuż muru sąsiada do zbiornika z boku",
     [(XF - 0.10, YR + 0.02, 0.60), (XF - 0.10, YR + 0.02, -0.40), (XF - 0.10, TY + 0.15, -0.44), (3.95, TY + 0.15, -0.45)], "deszczówka → zbiornik")
pipe("p_rain", "RY2", "Rynna 2 – z niskiego dachu przybudówki, z góry do zbiornika", [(2.98, YR + 4.07, A_EAVE), (2.98, YR + 4.07, T_TOP - 0.10)], "deszczówka → zbiornik")

# ================= INSTALACJE NA CHUDZIAKU I W ŚCIANACH (f=6, v8) =================
# Wg szkicu v3 uzgodnionego z właścicielem 08.12.2026 (Plan_domu/06_Instalacje_na_chudziaku), ±20–30 cm.
# Wszystko leży na chudziaku (w warstwie PUR 11 cm); w ścianach – w bruzdach, zatynkowane (widać w trybie przezroczystym).
INST = []                     # (system, kod, opis) do tabeli
ZC = CH_TOP                   # wierzch chudziaka
R16, R25, R32 = 0.013, 0.017, 0.021   # alupex 16 w peszlu, 25 mm (prysznice, pot filler), woda główna
RG, RE, REB = 0.014, 0.010, 0.020     # gaz stal DN 20, peszel elektryczny, peszel kabla 5×16
RD50, RD75 = 0.025, 0.0375            # czarne odpływy nad chudziakiem
SYS = {"gaz": "Gaz", "woda": "Woda c/n", "el": "Elektryka", "odp": "Odpływy nad chudziakiem"}


def inst(s, k, code, desc, pts, r, z=None, table=True):
    """Rura/peszel: pts = [(x, y) albo (x, y, z)]; bez z – leży na chudziaku (oś = wierzch chudziaka + r)."""
    zz = ZC + r if z is None else z
    P_ = [(p[0], p[1], p[2] if len(p) > 2 else zz) for p in pts]
    E.append({"t": "inst", "f": 6, "s": s, "k": k, "r": r, "code": code, "p": [[round(v, 3) for v in q] for q in P_]})
    if table and code:
        INST.append((SYS[s], code, desc))


def offset(pts, d):
    """Linia równoległa do łamanej (x, y) w odległości d (w lewo od kierunku)."""
    out = []
    n = len(pts)
    for i in range(n):
        nx = ny = 0.0
        for j in (i - 1, i):
            if 0 <= j < n - 1:
                (x0, y0), (x1, y1) = pts[j][:2], pts[j + 1][:2]
                L = math.hypot(x1 - x0, y1 - y0) or 1
                nx += -(y1 - y0) / L; ny += (x1 - x0) / L
        L = math.hypot(nx, ny) or 1
        nx, ny = nx / L, ny / L
        # korekta narożnika (miter)
        if 0 < i < n - 1:
            (x0, y0), (x1, y1) = pts[i - 1][:2], pts[i][:2]
            L1 = math.hypot(x1 - x0, y1 - y0) or 1
            cosa = (-(y1 - y0) / L1) * nx + ((x1 - x0) / L1) * ny
            f = 1 / max(cosa, 0.5)
        else:
            f = 1
        out.append((pts[i][0] + nx * d * f, pts[i][1] + ny * d * f))
    return out


def bundle(s, spec, path, code, desc, gap=0.006):
    """Wiązka rur obok siebie wzdłuż łamanej; spec = [(k, r), ...] od lewej do prawej."""
    W_ = sum(2 * r for _, r in spec) + gap * (len(spec) - 1)
    pos = -W_ / 2
    lines = []
    for i, (k, r) in enumerate(spec):
        c = pos + r
        pos += 2 * r + gap
        line = offset(path, -c)
        inst(s, k, code if i == 0 else "", desc, line, r, table=(i == 0))
        lines.append(line)
    return lines


def up(s, k, x, y, z1, r, z0=None, code="", desc=""):
    """Pion (w ścianie / do odbiornika) od chudziaka do z1."""
    inst(s, k, code, desc, [(x, y, (ZC + r) if z0 is None else z0), (x, y, z1)], r, table=bool(code))


# --- GAZ: gazomierz we wnęce przy drzwiach → hol → salon → klatka → przejście → kuchnia → mur sąsiada → kocioł
GAS = [(0.12, 0.35), (0.12, 1.25), (1.30, 1.80), (1.47, 1.85), (1.47, 3.45), (1.80, 3.65), (1.80, 7.95), (1.80, 8.40),
       (1.80, 12.60), (0.36, 12.60), (0.36, PR0 + 0.20), (0.75, PR0 + 0.20)]
inst("gaz", "i_gas", "G", "Gaz – stal żółta DN 20 ❓: z gazomierza we wnęce przy drzwiach, przez hol, wzdłuż ściany holu i klatki, prosto przez kuchnię, kolano 1,5 m przed spiżarnią, wzdłuż muru sąsiada do kotła", GAS, RG)
up("gaz", "i_gas", 0.12, 0.35, 1.05, RG)                      # z gazomierza w dół
up("gaz", "i_gas", 0.75, PR0 + 0.20, 1.20, RG)                # do kotła

# --- WODA GŁÓWNA (≥ 32 mm): wodomierz we wnęce → hol ukośnie → salon (1,5 m od frontu) → z wiązką B → kotłownia R1
WM = [(0.10, 0.50), (1.30, 1.45), (1.62, 1.50), (1.62, 3.50), (1.95, 3.62), (1.95, 7.90), (1.98, 8.40), (1.98, 12.40),
      (1.98, 14.30), (1.85, Z0 + 0.6), (1.85, PR0 + 0.85), (1.30, PR0 + 0.85), (0.20, PR0 + 0.85)]
inst("woda", "i_main", "W", "Woda główna (gruba niebieska, ≥ 32 mm): z wodomierza we wnęce licznikowej do rozdzielacza R1 w kotłowni", WM, R32)
up("woda", "i_main", 0.10, 0.50, 0.75, R32)
up("woda", "i_main", 0.20, PR0 + 0.85, 0.30, R32)

# --- WIĄZKA GŁÓWNA z kotłowni do jadalni (pod ścianą z oknami przybudówki)
# skład (od strony okien): R2 grzejniki 4 pary, R1 łazienka 1 p. (umywalki 2 × c/z, prysznic c/z 25 mm), R4 WC 1 p.
MAIN = [("i_hw", R16), ("i_cw", R16)] * 4 + [("i_hw", R16), ("i_cw", R16), ("i_hw", R16), ("i_cw", R16), ("i_hw", R25), ("i_cw", R25), ("i_rainw", R16)]
MPATH = [(0.75, PR0 + 0.35), (1.25, PR0 + 0.70), (1.70, PR0 + 0.72), (2.24, PR0 + 0.45), (2.24, 12.40), (2.24, 8.55), (2.20, 8.05)]
bundle("woda", MAIN, MPATH, "C1", "Wiązka główna c/n: z rozdzielaczy R2 (grzejniki, 4 pary), R1 (łazienka 1 p.) i R4 (WC 1 p.) przez drzwi pralni, wzdłuż ściany z oknami przybudówki do jadalni (15 rur)")
# wiązka A: łukiem do ściany komina; piony w bruzdach (do łazienki 1 p. i grzejników – przypisanie ❓ na później)
A_SPEC = MAIN[4:]          # 2 pary grzejników + łazienka 1 p. (6) + WC 1 p. (1)
APATH = [(2.20, 8.05), (2.55, 7.60), (3.50, 7.30), (4.30, 7.30)]
la = bundle("woda", A_SPEC, APATH, "C2", "Wiązka A: łukiem przez jadalnię do ściany komina, piony w bruzdach do łazienki 1 p. (umywalki, prysznic, WC) i grzejników ❓")
for i, ln in enumerate(la):
    x, y = ln[-1]
    yy = (7.12 + i * 0.035) if i < 4 else (7.88 - (i - 4) * 0.035)   # 2 pary w bruździe ok. 1 m od tylnej ściany, reszta przy narożniku ❓
    k_, r_ = A_SPEC[i]
    inst("woda", k_, "", "", [(x, y), (4.58, yy), (W_IN + 0.06, yy)], r_, table=False)
    up("woda", k_, W_IN + 0.06, yy, F1 - 0.15, r_)
# wiązka B: 2 pary grzejników (sypialnia, 2 piętro) wzdłuż ściany klatki i holu do narożnika front | hol, tam w górę
B_SPEC = MAIN[:4]
BPATH = [(2.10, 8.05), (2.10, 7.70), (2.13, 3.75), (1.78, 3.55), (1.78, 0.30)]
lb = bundle("woda", B_SPEC, BPATH, "C3", "Wiązka B: 2 pary grzejników (sypialnia 1 p., 2 piętro) wzdłuż ściany klatki i holu do narożnika front | hol, pion w górę")
for i, ln in enumerate(lb):
    x, y = ln[-1]
    xx = 1.47 + i * 0.035
    k_, r_ = B_SPEC[i]
    inst("woda", k_, "", "", [(x, y), (xx, 0.12), (xx, -0.06)], r_, table=False)
    up("woda", k_, xx, -0.06, F1 - 0.15, r_)
# linia wzdłuż muru sąsiada (przybudówka): R1 → łazienka parter (umywalka, prysznic) → kuchnia (zlew, zmywarka, pot filler)
SIDE = [("i_hw", R16), ("i_cw", R16), ("i_hw", R25), ("i_cw", R25), ("i_hw", R16), ("i_cw", R16), ("i_cw", R16), ("i_cw", R25)]
SPATH = [(0.30, PR0 + 0.45), (0.17, PR0 + 0.30), (0.17, LZ0 + 0.20), (0.17, 10.10)]
ls = bundle("woda", SIDE, SPATH, "C4", "Linia wzdłuż muru sąsiada: z R1 przez łazienkę i spiżarnię do kuchni – łazienka parter (umywalka, prysznic 25 mm), kuchnia (zlew c/z, zmywarka, pot filler 25 mm)")
taps = [(0, LZ0 + 0.45, 1.00), (1, LZ0 + 0.45, 1.00), (2, LZ0 + 1.15, 1.10), (3, LZ0 + 1.15, 1.10),
        (4, 10.00, 0.50), (5, 10.06, 0.50), (6, 10.60, 0.40), (7, 13.60, 1.45)]
for i, yy, zt in taps:
    k_, r_ = SIDE[i]
    line = ls[i]
    x0 = line[2][0]
    if yy < line[-1][1] - 0.01:     # kuchnia: przedłużenie wzdłuż muru
        inst("woda", k_, "", "", [(x0, line[-1][1]), (x0, yy)], r_, table=False)
    inst("woda", k_, "", "", [(x0, yy), (-0.05, yy)], r_, table=False)
    up("woda", k_, -0.05, yy, zt, r_)
# deszczówka: pobór ze zbiornika do pompy (biała) + dopełnianie zbiornika z sieci (niebieska, R1 zimna wyj. 6)
RAIN = [(2.52, 12.78), (1.78, 12.78), (1.78, LZ0 + 0.90), (1.30, LZ0 + 0.90), (1.30, PR0 + 0.15)]
inst("woda", "i_rainw", "D", "Pobór deszczówki (biała): ze zbiornika przez ścianę z oknami na końcu kuchni, przez hol i łazienkę, przez ścianę do pompy Kärcher w pralni", RAIN, R16)
inst("woda", "i_rainw", "", "", [(2.52, 12.78, ZC + R16), (2.56, 12.86, T_TOP - 0.15)], R16, table=False)
up("woda", "i_rainw", 1.30, PR0 + 0.15, 0.35, R16)
inst("woda", "i_cw", "DZ", "Dopełnianie zbiornika z sieci (R1 zimna, wyjście 6) – odejście od wiązki głównej przy zbiorniku", [(2.40, 13.00), (2.60, 13.00)], R16)
inst("woda", "i_cw", "", "", [(2.60, 13.00, ZC + R16), (2.64, 13.06, T_TOP - 0.15)], R16, table=False)
# WC parter: deszczówka z R4 (biała w niebieskiej otulinie) przez hol i drzwi łazienki do stelaża
inst("woda", "i_rainw", "D5", "WC parter – deszczówka z R4 (wyjście 5): z pralni przez hol i drzwi łazienki do stelaża", [(1.40, PR0 + 0.30), (1.72, PR0 + 0.55), (1.72, LZ0 + 1.00), (1.20, LZ0 + 1.05), (0.80, LZ1 - 0.10)], R16)
up("woda", "i_rainw", 0.80, LZ1 - 0.10, 0.80, R16)
# K6 – woda do ogrodu (czerwona, R4 wyj. 2) do rury osłonowej w narożniku przy drzwiach
inst("woda", "i_hw", "D2", "Ogród – deszczówka z R4 (wyjście 2), czerwona rura do osłony Ø 110 w narożniku przy drzwiach (K6)", [(1.20, PR0 + 0.25), (1.39, Y_K6)], R16)

# --- ODPŁYWY nad chudziakiem: czarne Ø 50/75 od wyjść Ø 110 do odbiorników
inst("odp", "i_drain", "K1a", "Kuchnia – zlew: czarna Ø 50/75 od K1 do muru sąsiada, w górę do syfonu", [(0.85, Y_K1), (0.05, Y_K1 + 0.08)], RD50)
up("odp", "i_drain", -0.04, Y_K1 + 0.08, 0.50, RD50)
inst("odp", "i_drain", "Ł1a", "Łazienka parter – umywalka: czarna od Ł1 do muru sąsiada, w bruździe do ok. 0,55 m", [(0.75, Y_LZ), (0.05, LZ0 + 0.50)], RD50)
up("odp", "i_drain", -0.04, LZ0 + 0.50, 0.55, RD50)
inst("odp", "i_drain", "Ł1b", "Łazienka parter – prysznic: czarna od Ł1 ukośnie do muru sąsiada (bliżej pralni), kolano w górę", [(0.75, Y_LZ), (0.30, LZ0 + 1.05), (0.10, LZ0 + 1.12)], RD50)
up("odp", "i_drain", 0.10, LZ0 + 1.12, ZC + 0.16, RD50)
inst("odp", "i_drain", "K3a", "Pralnia – odpływ pralki / kotłowni: czarna od K3 ukośnie do muru sąsiada", [(0.90, Y_PR), (0.05, PR0 + 0.90)], RD50)
up("odp", "i_drain", -0.04, PR0 + 0.90, 0.40, RD50)

# --- ELEKTRYKA (reprezentatywnie: peszle po 1 na kilka przewodów)
BRN = [(0.06, 0.45), (0.06, 7.72)]
inst("el", "i_br", "E1", "Zasilanie: kabel 5 × 16 mm² w brązowym peszlu – z licznika wzdłuż muru hol / schody do przejścia do piwnicy (rozdzielnica w piwnicy)", BRN, REB)
inst("el", "i_el", "", "", [(0.11, 0.45), (0.11, 7.72)], RE, table=False)   # biały: uziemienie + rezerwa
up("el", "i_br", 0.06, 0.45, 1.6, REB); up("el", "i_br", 0.06, 7.72, ZC - 0.6, REB, z0=ZC + REB)
inst("el", "i_el", "E2", "Ok. 6 peszli z salonu w narożnik hol | schody i przez strop piwnicy do rozdzielnicy", [(1.55, 0.30), (1.55, 3.50), (1.00, 4.72)], RE)
for i in range(6):
    up("el", "i_el", 0.90 + i * 0.025, 4.76, ZC - 0.5, RE, z0=ZC + RE)
duct = [(1.95, 4.90), (4.58, 2.95)]
inst("el", "i_duct", "E3", "Kanał kablowy (biała listwa) w poprzek salonu / jadalni – dużo przewodów; od narożnika schodów do ściany komina za kominkiem", duct, 0.025)
up("el", "i_duct", W_IN + 0.04, 2.95, 0.30, 0.02, z0=ZC + 0.025)
inst("el", "i_el", "E4", "Gniazdka po obu stronach kominka – peszel okrąża kominek", [(4.58, 2.95), (4.58, 2.45), (4.28, 2.42), (4.28, 1.48), (4.58, 1.45)], RE)
up("el", "i_el", W_IN + 0.04, 2.45, 0.30, RE); up("el", "i_el", W_IN + 0.04, 1.45, 0.30, RE)
FIB = [(4.60, 0.06), (1.62, 0.06), (1.58, 0.30), (1.58, 3.50), (1.05, 4.72)]
inst("el", "i_fib", "E5", "Światłowód w peszlu: wchodzi piętro wyżej przez ścianę zewnętrzną, schodzi w narożniku front | komin, pod oknem i wzdłuż holu do piwnicy", FIB, RE)
up("el", "i_fib", 4.60, 0.06, F1 - 0.15, RE); up("el", "i_fib", 1.05, 4.72, ZC - 0.5, RE, z0=ZC + RE)
inst("el", "i_el", "E6", "Ok. 15 peszli przez tylną ścianę domu do kuchni, wzdłuż muru sąsiada (gniazda kuchni); część ukośnie do zlewu", [(1.20, 7.90), (0.50, 8.45), (0.50, 13.90)], RE)
inst("el", "i_el", "", "", [(1.40, 8.40), (0.55, 9.95)], RE, table=False)
inst("el", "i_el", "E7", "Ok. 8 peszli wzdłuż wiązki głównej do holu przybudówki i oranżerii (wzdłuż muru sąsiada, puszki ok. 0,3 m)", [(1.90, 8.10), (1.90, 12.50), (1.90, 14.30), (1.92, Z1 - 0.10), (1.60, O0 + 0.30), (0.15, O0 + 0.60), (0.15, O1 - 0.30)], RE)
inst("el", "i_steel", "E8", "Peszel (srebrny) do gniazda na ścianie między oknami kuchni – szafka kawowa (czajnik, ekspres)", [(1.92, 12.55), (2.48, 12.55), (2.48, 11.50)], RE)
up("el", "i_steel", AX_IN + 0.04, 11.50, 1.10, RE)

# ---- dopływ powietrza do kominka (v9) – rura Ø 110 na chudziaku, w warstwie PUR ----
SYS["pow"] = "Powietrze do kominka"
inst("pow", "i_air", "P1", "Dopływ powietrza do kominka – rura Ø 110 (szara) od dołu kominka do kratki na fasadzie frontowej przy ścianie komina; zaplombowana (zdjęcia podłogówki 1296, 1297)",
     [(4.40, 1.62), (4.58, 0.85), (4.58, YF - 0.02)], 0.055)

# ================= PODŁOGÓWKA (f=7, v9) =================
# Wg szkicu v2.1 (08.12.2026) i zdjęć 13.07.2025 (IMG_1289–1323). Folia Comap Rasterfolie (siatka 10 cm) na PUR,
# rura Comap 16 × 2,0 (pomarańczowa) na klipsach, rozstaw 10 cm, spirale przeciwbieżne. Kształty uproszczone ❓.
Z_FOIL = CH_TOP + PUR            # wierzch PUR = folia
RUF = 0.008                       # rura 16 mm
Z_UF = Z_FOIL + RUF
Z_R3 = 0.55                       # wysokość wyjść R3 (zał.)
UFP = 0.10                        # rozstaw
UF_TAB = []


def _fillet(pts, r=0.045, n=4):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        ax, ay = p0[0] - p1[0], p0[1] - p1[1]; bx, by = p2[0] - p1[0], p2[1] - p1[1]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        if la < 1e-6 or lb < 1e-6:
            continue
        ax, ay, bx, by = ax / la, ay / la, bx / lb, by / lb
        c = ax * bx + ay * by
        if c < -0.999:
            out.append(p1); continue
        ang = math.acos(max(-1, min(1, c)))
        tt = min(r / math.tan(ang / 2), la / 2, lb / 2)
        A = (p1[0] + ax * tt, p1[1] + ay * tt); B = (p1[0] + bx * tt, p1[1] + by * tt)
        for k in range(n + 1):
            s = k / n
            out.append(((1 - s) ** 2 * A[0] + 2 * (1 - s) * s * p1[0] + s * s * B[0], (1 - s) ** 2 * A[1] + 2 * (1 - s) * s * p1[1] + s * s * B[1]))
    out.append(pts[-1])
    return out


def spiral(x0, y0, x1, y1, corner="LL", p=UFP):
    """Spirala przeciwbieżna (rura tam i z powrotem co p). Zwraca (wejście, wyjście, łamana od wejścia do wyjścia)."""
    W, H = x1 - x0, y1 - y0
    m = min(W, H)
    n = max(1, int((m - 0.10 - 2 * p - 0.10) / (4 * p)) + 1)
    while n > 1 and m - 0.10 - 2 * p - 4 * p * (n - 1) < 0.10:
        n -= 1
    left = m - 0.10 - 2 * p - 4 * p * (n - 1)
    a0 = 0.05 + max(0.0, min(0.10, (left - 0.10) / 2))

    def ring(a_start):
        pts = [(a_start, a_start)]
        for k in range(n):
            a = a_start + 2 * p * k
            last = k == n - 1
            pts += [(W - a, a), (W - a, H - a), (a, H - a), (a, a + 2 * p if not last else a + p + 0.001)]
        return pts
    inw = ring(a0)
    outw = ring(a0 + p)
    inw[-1] = (inw[-1][0], a0 + 2 * p * (n - 1) + 2 * p)
    outw[-1] = (outw[-1][0], a0 + p + 2 * p * (n - 1) + 2 * p)
    path = inw + outw[::-1]
    fx = (lambda u: x1 - u) if corner in ("LR", "UR") else (lambda u: x0 + u)
    fy = (lambda v: y1 - v) if corner in ("UL", "UR") else (lambda v: y0 + v)
    P_ = [(fx(u), fy(v)) for u, v in path]
    return P_[0], P_[-1], P_


def uf_loop(n, where, parts, foot):
    """parts: lista łamanych 2D (trasy i spirale po kolei); foot: (x_zasilanie, x_powrót) wyjść R3."""
    pts = []
    for part in parts:
        for q in part:
            if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-4:
                pts.append(q)
    pts = _fillet(pts)
    L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    P3 = [(pts[0][0], pts[0][1], Z_R3)] + [(x, y, Z_UF) for x, y in pts] + [(pts[-1][0], pts[-1][1], Z_R3)]
    E.append({"t": "uf", "f": 7, "k": "i_uf", "r": RUF, "loop": n, "p": [[round(v, 3) for v in q] for q in P3]})
    UF_TAB.append((n, where, round(L + 2 * (Z_R3 - Z_UF))))


def foil(x0, y0, x1, y1):
    E.append({"t": "foil", "f": 7, "r": [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)], "z": round(Z_FOIL + 0.001, 3)})


for r_ in [(0, 0, 1.23, 3.39), (1.37, 0, W_IN, 3.95), (1.70, 3.95, W_IN, 4.05), (1.74, 4.05, W_IN, D_IN), (1.74, D_IN, 2.46, YR),
           (0, K0, AX_IN, K1), (0.80, K1, 1.45, Z0), (1.68, K1, 2.50, Z0), (0, Z0, 1.55, SP1), (0, LZ0, 1.55, LZ1), (0, PR0, 1.55, Z1),
           (1.65, Z0, AX_IN, Z1), (1.68, Z1, 2.50, O0), (0, O0, AX_IN, O1), (1.55, LZ0 + 0.55, 1.65, LZ0 + 1.25), (1.55, PR0 + 0.40, 1.65, PR0 + 1.10)]:
    foil(*r_)

# wyjścia R3 (ściana pralnia | łazienka, przy drzwiach): pętla n – zasilanie xs, powrót xs − 0,03; 1 przy drzwiach
RX = {n: (1.45 - 0.07 * (n - 1), 1.42 - 0.07 * (n - 1)) for n in range(1, 8)}
Y3 = PR0 + 0.06
# pętle 1–6: 12 rur przez drzwi pralni, potem pasy w korytarzu (x rośnie od ścianki łazienki)
ORDER = []                        # (pętla, 's'/'r') posortowane wg x wyjścia rosnąco
for n in range(6, 0, -1):
    ORDER += [(n, "r"), (n, "s")]
YD = {key: PR0 + 0.44 + 0.045 * (11 - i) for i, key in enumerate(ORDER)}
XC = {key: 1.72 + 0.06 * (11 - i) for i, key in enumerate(ORDER)}


def out_of_R3(n, w):
    x = RX[n][0] if w == "s" else RX[n][1]
    return [(x, Y3), (x, YD[(n, w)]), (XC[(n, w)], YD[(n, w)])]


# strefy
HOL = (0.05, 0.05, 1.18, 3.34)
S3 = (1.62, 0.05, 2.95, 3.78); S4 = (2.95, 0.05, 4.31, 3.78)
J6 = (2.45, 4.10, 3.49, 7.80); J5 = (3.49, 4.10, 4.63, 7.80)
K5 = (0.05, 8.35, 1.72, 11.20); K6 = (0.05, 11.25, 1.72, K1 - 0.12)
LAZ = (0.05, LZ0 + 0.05, 1.50, LZ1 - 0.05); SPI = (0.05, Z0 + 0.05, 1.50, SP1 - 0.05)
PRA = (0.05, PR0 + 0.25, 0.85, Z1 - 0.05); ORA = (0.05, O0 + 0.05, AX_IN - 0.05, O1 - 0.05)

# --- pętla 1: łazienka → spiżarnia → powrót
a_in, a_out, a_p = spiral(*LAZ, corner="LR")
b_in, b_out, b_p = spiral(*SPI, corner="LR")
xs1, xr1 = XC[(1, "s")], XC[(1, "r")]
uf_loop(1, "łazienka → spiżarnia (szeregowo)", [
    out_of_R3(1, "s"), [(xs1, LZ0 + 0.85), (1.30, LZ0 + 0.85), a_in], a_p,
    [(1.35, LZ0 + 0.95), (xs1, LZ0 + 0.95), (xs1, K1 - 0.15), (1.25, K1 - 0.15), b_in], b_p,
    [(1.35, K1 - 0.09), (xr1, K1 - 0.09), (xr1, YD[(1, "r")]), (RX[1][1], YD[(1, "r")]), (RX[1][1], Y3)]], RX[1])

# --- pętle 2–4 (dom główny) i 5–6 (kuchnia + jadalnia): pasy w kuchni i jadalni
YK = K1 - 0.30                    # tu pasy z korytarza wchodzą do kuchni


def back(n, pts):
    return pts + [(XC[(n, "r")], YD[(n, "r")]), (RX[n][1], YD[(n, "r")]), (RX[n][1], Y3)]


# pętla 2 – hol
h_in, h_out, h_p = spiral(*HOL, corner="UR")
s2, r2 = XC[(2, "s")], XC[(2, "r")]
uf_loop(2, "hol wejściowy (przepust w ścianie hol | salon)", [
    out_of_R3(2, "s"), [(s2, 4.00), (1.45, 3.97), (1.45, 2.92), (1.10, 2.92), h_in], h_p,
    back(2, [(1.10, 3.00), (1.51, 3.00), (1.51, 3.91), (r2, 4.02)])], RX[2])
# pętla 3 – salon przy ścianie z holem
c_in, c_out, c_p = spiral(*S3, corner="UL")
s3, r3 = XC[(3, "s")], XC[(3, "r")]
uf_loop(3, "salon – pas przy ścianie z holem", [
    out_of_R3(3, "s"), [(s3, 4.02), c_in], c_p, back(3, [(r3, 4.06)])], RX[3])
# pętla 4 – salon przy ścianie z kominkiem
d_in, d_out, d_p = spiral(*S4, corner="UL")
s4, r4 = XC[(4, "s")], XC[(4, "r")]
uf_loop(4, "salon – pas przy ścianie z kominkiem", [
    out_of_R3(4, "s"), [(s4, 3.86), d_in], d_p, back(4, [(d_out[0], 3.92), (r4, 3.92)])], RX[4])
# pętla 5 – kuchnia (połowa od jadalni ❓) → jadalnia przy ścianie komina
k_in, k_out, k_p = spiral(*K5, corner="UR")
j_in, j_out, j_p = spiral(*J5, corner="UL")
s5, r5 = XC[(5, "s")], XC[(5, "r")]
uf_loop(5, "kuchnia – połowa od jadalni ❓ → jadalnia, pas przy ścianie komina", [
    out_of_R3(5, "s"), [(s5, 11.28), k_in], k_p, [(s5, 11.10), (s5, 7.90), j_in], j_p,
    back(5, [(j_out[0], 7.95), (r5, 7.95)])], RX[5])
# pętla 6 – kuchnia (połowa od spiżarni ❓) → jadalnia od strony schodów
k2_in, k2_out, k2_p = spiral(*K6, corner="UR")
j2_in, j2_out, j2_p = spiral(*J6, corner="UL")
s6, r6 = XC[(6, "s")], XC[(6, "r")]
uf_loop(6, "kuchnia – połowa od spiżarni ❓ → jadalnia, pas od strony schodów", [
    out_of_R3(6, "s"), [(s6, K1 - 0.06), k2_in], k2_p, [(s6, K1 - 0.30), (s6, 7.86), j2_in], j2_p,
    back(6, [(j2_out[0], 7.86), (r6, 7.86)])], RX[6])
# pętla 7 – pralnia → oranżeria
p_in, p_out, p_p = spiral(*PRA, corner="LR")
o_in, o_out, o_p = spiral(*ORA, corner="LR")
uf_loop(7, "pralnia (kotłownia) → oranżeria", [
    [(RX[7][0], Y3), (0.92, PR0 + 0.20), p_in], p_p,
    [(0.90, PR0 + 1.06), (2.20, PR0 + 1.06), (2.20, O0 - 0.05), o_in], o_p,
    [(2.30, O0 - 0.02), (2.30, PR0 + 1.00), (RX[7][1], PR0 + 1.00), (RX[7][1], Y3)]], RX[7])

UF_DESIGN = {1: 44, 2: 77, 3: 96, 4: 97, 5: 87, 6: 78, 7: 74}
UF_ROWS = [(n, w, L, UF_DESIGN[n]) for n, w, L in sorted(UF_TAB)]
# rozdzielacz R3 (schematycznie)
box(7, "i_steel", 0.95, PR0 + 0.01, 0.45, 1.50, PR0 + 0.09, 0.70)

INST_LEG = [("i_gas", "gaz (stal żółta)"), ("i_main", "woda główna ≥ 32 mm"), ("i_hw", "ciepła / zasilanie c.o."), ("i_cw", "zimna / powrót c.o."),
            ("i_rainw", "deszczówka (biała)"), ("i_drain", "odpływy czarne Ø 50/75"), ("i_el", "peszle elektryczne"), ("i_br", "kabel 5 × 16 mm²"),
            ("i_fib", "światłowód"), ("i_duct", "kanał kablowy"), ("i_steel", "peszel do gniazda (srebrny)"), ("i_air", "powietrze do kominka Ø 110")]

LEVELS = [
    {"f": 0, "name": "Parter", "z": 0.0, "cut": 1.2, "ceil": H0},
    {"f": 1, "name": "Piętro 1", "z": F1, "cut": F1 + 1.2, "ceil": F1 + H1},
    {"f": 2, "name": "Poddasze", "z": F2, "cut": F2 + 0.35, "ceil": None},
    {"f": 3, "name": "Dach", "z": 0, "cut": 0, "ceil": None},
    {"f": 4, "name": "Ogród", "z": 0, "cut": 1.0, "ceil": None},
    {"f": 5, "name": "Pod posadzką", "z": CH_BOT, "cut": 0, "ceil": None},
    {"f": 6, "name": "Instalacje", "z": CH_TOP, "cut": 0, "ceil": None},
    {"f": 7, "name": "Podłogówka", "z": CH_TOP + PUR, "cut": 0, "ceil": None},
]

ASSUMPTIONS = [
    ("Mury boczne (między domami)", "16 cm", "1932: front 5,00 m, wnętrze 4,68 m"),
    ("Ściana frontowa i tylna", "28 cm", "typowy mur z cegły z lat 30."),
    ("Ścianki działowe", "10–20 cm", "z rysunku planu aktualnego"),
    ("Poziomy podłóg", "0 / 3,00 / 6,00 m", "plan 1932: kondygnacje po 3,00 m"),
    ("Ścianka kolankowa poddasza", "60 cm", "plan 1932"),
    ("Kąt dachu głównego", "51°", "odczyt z elewacji 1932; kalenica ok. 9,7 m"),
    ("Dach przybudówki", "okap 2,70 m, najwyżej 3,60 m", "do zmierzenia"),
    ("Okna i drzwi", "położenie z rzutów, wysokości typowe", "do zmierzenia"),
    ("Schody", "schematycznie", "prawdziwy układ do sprawdzenia"),
    ("Przybudówka – wnętrze", "ścianki 2,50 m", "wysokości nie mierzone"),
    ("Okna", "wymiary z oferty Malec O24/00997-2, otwór = rama + 2 cm", "wysokość parapetów i okna na półpiętrach (zał.)"),
    ("Ogród – skala", "przeliczone z rzutu 1:50 (ok. ±20 cm)", "projekt ogrodu, luty 2025"),
    ("Parkany", "1,80 m", "do zmierzenia"),
    ("Drzewa i krzewy", "wysokości po kilku latach (zał.)", "typowe dla odmian"),
    ("Velux w biurze 2", "lewa połać, 78 × 118 cm (MK06)", "do potwierdzenia: połać i rozmiar"),
    ("Słup w narożniku oranżerii", "stal 10 × 10 cm", "do zmierzenia"),
    ("Wylewka (chape) na parterze", "7 cm", "w rzeczywistości różna per pomieszczenie"),
    ("Kanalizacja – trasy", "z planu z opisami właściciela, ±15 cm", "plan + zdjęcia z budowy 2024/25"),
    ("Kanalizacja – spadki", "pominięte (rury poziomo)", "głębokości: 40 / kilka / 10–15 cm pod chudziakiem"),
    ("Kanalizacja na zewnątrz", "wg szkicu v6 (07.12.2026), ±20 cm", "zdjęcia 2025 + poprawki właściciela"),
    ("Teren w przejściu", "−10 cm od podłogi", "do zmierzenia"),
    ("Zbiorniki – głębokość", "dno ok. 2,1 m pod terenem, strop pod chudziakiem", "Ø wewn. 1,6 × 1,5 m wody ≈ 3 m³"),
    ("Spadki na zewnątrz", "orientacyjne, 0,4 → 0,75 m pod podłogą", "do zmierzenia"),
    ("Instalacje na chudziaku (v8)", "wg szkicu v3 z 08.12.2026, ±20–30 cm", "zdjęcia 05.07.2025 + dokumentacja kotłowni + odpowiedzi właściciela"),
    ("Wiązki c/n – liczba i kolejność rur", "z opisów rozdzielaczy R1, R2, R4", "piony w ścianie komina: przypisanie do łazienki / grzejników ❓"),
    ("Elektryka", "reprezentatywnie – 1 peszel na grupę przewodów", "trasy główne ze zdjęć"),
    ("Średnice", "alupex 16, prysznice / pot filler 25, woda główna 32, gaz DN 20 ❓", "właściciel 08.12.2026"),
    ("Podłogówka (v9)", "wg szkicu v2.1 z 08.12.2026; spirale przeciwbieżne co 10 cm, kształty uproszczone", "zdjęcia 13.07.2025 + odpowiedzi właściciela"),
    ("Podłogówka – kuchnia", "pętle 5 i 6: każda pół kuchni + pas jadalni (wg karteczki) ❓", "do sprawdzenia metodą jednej pętli"),
    ("Rozdzielacz R3", "wyjścia na wys. ok. 55 cm (zał.)", "ściana pralnia | łazienka, przy drzwiach"),
    ("Powietrze do kominka", "rura Ø 110 z kominka do kratki na froncie, trasa ±20 cm", "zdjęcia 1296, 1297 + właściciel"),
]

MEAS = [
    ("Chudziak / pianka PUR pod posadzką parteru", "11 cm / 11 cm"),
    ("Salon, jadalnia: podłoga–sufit", "ok. 270 cm"),
    ("Sypialnia, łazienka piętro 1: podłoga–sufit", "269 cm"),
    ("Salon", "316 × 395,5 cm"),
    ("Jadalnia", "281 × 395 cm"),
]

DATA = {
    "elements": E, "rooms": ROOMS, "levels": LEVELS,
    "bounds": {"x": [XL, XR], "y": [YF, AY1], "ridge": RIDGE, "plot": [YF, GY1]},
    "info": {"eave": EAVE, "ridge": RIDGE, "pitch": PITCH, "len": AY1 - YF, "width": XR - XL,
             "annex": [AXR - XL, AY1 - AY0], "a_eave": A_EAVE, "a_high": A_HIGH},
    "assumptions": ASSUMPTIONS, "pipes": PIPES, "inst": INST, "inst_leg": INST_LEG, "uf": UF_ROWS, "tanks": TANKS, "under": {"zg": ZG, "t_top": T_TOP, "t_bot": T_BOT, "ch_top": CH_TOP, "ch_bot": CH_BOT, "deep": Z_DEEP, "up": Z_UP, "anx": Z_ANX, "wc": Z_WC}, "measured": MEAS, "windows": WINDOWS,
    "garden": {"items": GARDEN_ITEMS, "labels": GLABELS, "plants": PLANTS, "end": GY1, "len": GY1 - AY1},
}

if __name__ == "__main__":
    json.dump(DATA, open("model.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(len(E), "elementów;", "długość", round(AY1 - YF, 2), "m; kalenica", round(RIDGE, 2), "m")
