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

E = []      # elementy
ROOMS = []  # pomieszczenia (etykiety)


def box(f, k, x0, y0, z0, x1, y1, z1):
    E.append({"t": "box", "f": f, "k": k, "b": [round(v, 3) for v in (min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1)]})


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
    for (o0, o1, sill, head, kind) in sorted(ops):
        put(cur, o0, z0, z1)
        put(o0, o1, z0, sill)
        put(o0, o1, min(head, z1), z1)
        if kind == "win":
            m = (c0 + c1) / 2
            if axis == "x":
                box(f, "glass", o0, m - 0.02, sill, o1, m + 0.02, head)
            else:
                box(f, "glass", m - 0.02, o0, sill, m + 0.02, o1, head)
        else:
            E.append({"t": "door", "f": f, "axis": axis, "a": [o0, o1], "c": [c0, c1], "z": [sill, head]})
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
    off = (ROOF_T / math.cos(math.radians(PITCH))) if inner else 0.0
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
    for (o0, o1, sill, head, kind) in sorted(ops):
        strip(cur, o0, zbot)
        if sill > zbot:
            box(f, "int" if inner else "ext", o0, y0, zbot, o1, y1, sill)
        strip(o0, o1, head)
        if kind == "win":
            m = (y0 + y1) / 2
            box(f, "glass", o0, m - 0.02, sill, o1, m + 0.02, head)
        else:
            E.append({"t": "door", "f": f, "axis": "x", "a": [o0, o1], "c": [y0, y1], "z": [sill, head]})
        cur = o1
    strip(cur, xb, zbot)


# ================= PARTER (f=0) =================
# posadzka
box(0, "floor", XL, YF, -0.15, XR, YR, 0)
box(0, "floor", XL, AY0, -0.15, AXR, AY1, 0)
# mury boczne domu głównego (lewy i prawy) – kondygnacja 0..F1
wall(0, "ext", "y", YF, YR, XL, 0, 0, F1)
wall(0, "ext", "y", YF, YR, W_IN, XR, 0, F1)
# front: drzwi wejściowe + okno salonu
wall(0, "ext", "x", 0, W_IN, YF, 0, 0, F1,
     [(0.29, 1.16, 0.0, 2.40, "door"), (2.12, 4.05, 0.70, 2.50, "win")])
# narożniki frontu
box(0, "ext", XL, YF, 0, 0, 0, F1); box(0, "ext", W_IN, YF, 0, XR, 0, F1)
# tył domu głównego: drzwi 77 do kuchni, okno 156 jadalni (na zewnątrz, na przejście)
wall(0, "ext", "x", 0, W_IN, D_IN, YR, 0, F1,
     [(1.74, 2.46, 0.0, 2.10, "door"), (3.04, 4.49, 0.90, 2.30, "win")])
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
wall(0, "ext", "y", AY0, AY1, AX_IN, AXR, 0, A_EAVE,
     [(9.10, 10.80, 0.90, 2.20, "win"), (12.10, 13.80, 0.90, 2.20, "win"), (O0 + 0.15, O1 - 0.15, 0.40, 2.30, "win")])
# tylna ściana oranżerii z oknem
wall(0, "ext", "x", 0, AX_IN, O1, AY1, 0, A_EAVE, [(0.53, 2.41, 0.80, 2.30, "win")])
box(0, "ext", XL, O1, 0, 0, AY1, A_EAVE)
# ścianka kuchnia | pas pomieszczeń: drzwi do spiżarni i przejście do holu
wall(0, "int", "x", 0, AX_IN, K1, Z0, 0, 2.50, [(0.80, 1.45, 0.0, 2.05, "door"), (1.68, 2.50, 0.0, 2.10, "door")])
# ścianka pas | oranżeria: przejście z holu
wall(0, "int", "x", 0, AX_IN, Z1, O0, 0, 2.50, [(1.68, 2.50, 0.0, 2.10, "door")])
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
wall(1, "ext", "x", 0, W_IN, YF, 0, F1, F2, [(0.63, 1.84, F1 + 0.80, F1 + 2.55, "win"), (2.75, 4.00, F1 + 0.80, F1 + 2.55, "win")])
box(1, "ext", XL, YF, F1, 0, 0, F2); box(1, "ext", W_IN, YF, F1, XR, 0, F2)
wall(1, "ext", "x", 0, W_IN, D_IN, YR, F1, F2, [(3.10, 4.39, F1 + 0.90, F1 + 2.40, "win")])
box(1, "ext", XL, D_IN, F1, 0, YR, F2); box(1, "ext", W_IN, D_IN, F1, XR, YR, F2)
# ściana sypialnia | tył (drzwi do sypialni)
wall(1, "int", "x", 0, W_IN, 3.99, 4.19, F1, F1 + H1, [(0.70, 1.41, F1, F1 + 2.10, "door")])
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
gable(2, YF, 0, F2, [(1.97, 2.94, F2 + 0.75, F2 + 2.05, "win")])
gable(2, D_IN, YR, F2, [(0.40, 1.33, F2 + 0.45, F2 + 1.20, "win"), (2.13, 3.07, F2 + 0.75, F2 + 2.05, "win")])
# ścianka biuro 2 | tył (drzwi) – po profilu dachu
gable(2, 3.94, 4.04, F2, [(0.88, 1.59, F2, F2 + 2.05, "door")], inner=True)
# ścianka klatka | biuro (drzwi)
wall(2, "int", "y", 4.04, D_IN, 1.78, 1.89, F2, F2 + 2.60, [(4.12, 4.82, F2, F2 + 2.05, "door")])
box(2, "rail", 0.0, 5.39, F2, 1.045, 5.44, F2 + 1.0)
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

LEVELS = [
    {"f": 0, "name": "Parter", "z": 0.0, "cut": 1.2, "ceil": H0},
    {"f": 1, "name": "Piętro 1", "z": F1, "cut": F1 + 1.2, "ceil": F1 + H1},
    {"f": 2, "name": "Poddasze", "z": F2, "cut": F2 + 0.35, "ceil": None},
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
]

MEAS = [
    ("Salon, jadalnia: podłoga–sufit", "ok. 270 cm"),
    ("Sypialnia, łazienka piętro 1: podłoga–sufit", "269 cm"),
    ("Salon", "316 × 395,5 cm"),
    ("Jadalnia", "281 × 395 cm"),
]

DATA = {
    "elements": E, "rooms": ROOMS, "levels": LEVELS,
    "bounds": {"x": [XL, XR], "y": [YF, AY1], "ridge": RIDGE},
    "info": {"eave": EAVE, "ridge": RIDGE, "pitch": PITCH, "len": AY1 - YF, "width": XR - XL,
             "annex": [AXR - XL, AY1 - AY0], "a_eave": A_EAVE, "a_high": A_HIGH},
    "assumptions": ASSUMPTIONS, "measured": MEAS,
}

if __name__ == "__main__":
    json.dump(DATA, open("model.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(len(E), "elementów;", "długość", round(AY1 - YF, 2), "m; kalenica", round(RIDGE, 2), "m")
