"""Rzuty kondygnacji i przekrój podłużny z model.json (SVG w skali 1:100 na A4)."""
import json, math, subprocess, sys
from html import escape

D = json.load(open("model.json", encoding="utf-8"))
E, ROOMS, LEVELS, INFO = D["elements"], D["rooms"], D["levels"], D["info"]
S = 10.0  # mm na metr (1:100)
FONT = "DejaVu Sans, Arial, sans-serif"
INK, INT, BRICK = "#1d1d1b", "#55524c", "#9c4a32"


def t(x, y, s, size=2.6, weight="normal", anchor="middle", fill=INK, rot=None):
    tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot is not None else ""
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{fill}"{tr}>{escape(s)}</text>')


def dim_h(x0, x1, y, label, off=0):
    return (f'<g stroke="{INK}" stroke-width="0.15"><line x1="{x0:.2f}" y1="{y:.2f}" x2="{x1:.2f}" y2="{y:.2f}"/>'
            f'<line x1="{x0:.2f}" y1="{y-1.5:.2f}" x2="{x0:.2f}" y2="{y+1.5:.2f}"/><line x1="{x1:.2f}" y1="{y-1.5:.2f}" x2="{x1:.2f}" y2="{y+1.5:.2f}"/>'
            f'<line x1="{x0-0.8:.2f}" y1="{y+0.8:.2f}" x2="{x0+0.8:.2f}" y2="{y-0.8:.2f}"/><line x1="{x1-0.8:.2f}" y1="{y+0.8:.2f}" x2="{x1+0.8:.2f}" y2="{y-0.8:.2f}"/></g>'
            + t((x0 + x1) / 2, y - 1.0 + off, label, 2.3))


def dim_v(x, y0, y1, label):
    yt, yb = min(y0, y1), max(y0, y1)
    return (f'<g stroke="{INK}" stroke-width="0.15"><line x1="{x:.2f}" y1="{yt:.2f}" x2="{x:.2f}" y2="{yb:.2f}"/>'
            f'<line x1="{x-1.5:.2f}" y1="{yt:.2f}" x2="{x+1.5:.2f}" y2="{yt:.2f}"/><line x1="{x-1.5:.2f}" y1="{yb:.2f}" x2="{x+1.5:.2f}" y2="{yb:.2f}"/>'
            f'<line x1="{x-0.8:.2f}" y1="{yt+0.8:.2f}" x2="{x+0.8:.2f}" y2="{yt-0.8:.2f}"/><line x1="{x-0.8:.2f}" y1="{yb+0.8:.2f}" x2="{x+0.8:.2f}" y2="{yb-0.8:.2f}"/></g>'
            + t(x - 1.2, (yt + yb) / 2, label, 2.3, rot=-90))


def svg_page(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>')


def title_block(w, h, title, sub, mm_per_m=10, label="skala 1:100 (A4)"):
    return (f'<g><line x1="12" y1="{h-22}" x2="{w-12}" y2="{h-22}" stroke="{INK}" stroke-width="0.3"/>'
            + t(12, h - 14, title, 5.0, "bold", "start")
            + t(12, h - 8, sub, 2.4, anchor="start", fill=INT)
            + scale_bar(w - 62, h - 29, mm_per_m, label) + "</g>")


def scale_bar(x, y, mm=10, label="skala 1:100 (A4)"):
    out = []
    n = int(50 // mm)
    for i in range(n):
        out.append(f'<rect x="{x+i*mm:.1f}" y="{y}" width="{mm}" height="1.6" fill="{INK if i%2==0 else "#fff"}" stroke="{INK}" stroke-width="0.2"/>')
    for i in range(0, n + 1):
        out.append(t(x + i * mm, y + 5, f"{i} m", 2.2))
    out.append(t(x + n * mm / 2, y - 1.8, label, 2.2))
    return "".join(out)


PIPE_COL = {"p_grey": "#e07a2e", "p_wc": "#b2402a", "p_rain": "#3d86c6", "p_pass": "#4f9a3a", "p_out": "#8b5a2b",
            "tank_d": "#3d86c6", "tank_s": "#b2402a", "lid": "#55585c"}
OUTDOOR = {"Z1", "Z2", "Z3", "Z4", "RY1", "RY2"}


def pipe_cut(axis, at, proj):
    """Rury w przekroju: odcinek przecinający płaszczyznę -> kółko, odcinek wzdłuż płaszczyzny (±0,3 m) -> pas.
    axis 0: płaszczyzna x = at (współrzędne w przekroju: y, z); axis 1: płaszczyzna y = at (x, z)."""
    out = []
    o = 1 - axis
    for e in E:
        if e["t"] != "pipe":
            continue
        col, r = PIPE_COL[e["k"]], e["r"]
        for a, b in zip(e["p"], e["p"][1:]):
            if abs(a[axis] - b[axis]) < 1e-6:
                if abs(a[axis] - at) < 0.3:
                    (u0, z0), (u1, z1) = proj(a[o], a[2]), proj(b[o], b[2])
                    w = (proj(0, 0)[1] - proj(0, r)[1]) * 2
                    out.append(f'<line x1="{u0:.2f}" y1="{z0:.2f}" x2="{u1:.2f}" y2="{z1:.2f}" stroke="{col}" stroke-width="{w:.2f}" stroke-linecap="butt" opacity="0.9"/>')
            elif (a[axis] - at) * (b[axis] - at) < 0:
                s_ = (at - a[axis]) / (b[axis] - a[axis])
                u, z = proj(a[o] + s_ * (b[o] - a[o]), a[2] + s_ * (b[2] - a[2]))
                rr = proj(0, 0)[1] - proj(0, r)[1]
                out.append(f'<circle cx="{u:.2f}" cy="{z:.2f}" r="{rr:.2f}" fill="{col}" stroke="{INK}" stroke-width="0.1"/>')
    return out


# ---------------- rzut ----------------
OX, OY = 82.0, 240.0  # punkt (x=0, y=0) na kartce


def P(x, y):
    return OX + x * S, OY - y * S


def set_origin(f):
    global OY
    OY = 240.0 if f == 0 else 180.0


def plan(level, kan=False, inst=False, uf=False):
    f, cut = level["f"], level["cut"]
    set_origin(f)
    walls, glass, stairs, doors = [], [], [], []
    for e in E:
        if e["f"] != f:
            continue
        if e["t"] == "box":
            x0, y0, z0, x1, y1, z1 = e["b"]
            k = e["k"]
            if k == "glass":
                glass.append(e["b"])
            elif k == "stair":
                stairs.append(e["b"])
            elif k in ("ext", "int", "chim", "rail") and z0 <= cut < z1:
                walls.append((k, x0, y0, x1, y1))
        elif e["t"] == "px":
            p = e["p"]
            if min(z for _, z in p) <= cut:
                ys = [y for y, _ in p]
                walls.append((e["k"], e["x"][0], min(ys), e["x"][1], max(ys)))
        elif e["t"] == "py":
            p = e["p"]
            zb = min(z for _, z in p)
            if zb <= cut and max(z for _, z in p) > cut:
                xs = [x for x, _ in p]
                walls.append((e["k"], min(xs), e["y"][0], max(xs), e["y"][1]))
        elif e["t"] == "door" and e["z"][0] <= cut:
            doors.append(e)
    body = []
    # pomieszczenia – jasne tło
    for r in ROOMS:
        if r["f"] != f:
            continue
        x0, y0, x1, y1 = r["r"]
        a, b = P(x0, y1); c, d = P(x1, y0)
        body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#f6f2ea"/>')
    # schody
    for (x0, y0, z0, x1, y1, z1) in stairs:
        a, b = P(x0, y1); c, d = P(x1, y0)
        body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#fff" stroke="{INT}" stroke-width="0.18"/>')
    if stairs:
        ys = sorted(stairs, key=lambda s: s[2])
        (sx0, sy0, _, sx1, sy1, _), last = ys[0], ys[-1]
        xm = (sx0 + sx1) / 2
        a, b = P(xm, (sy0 + sy1) / 2); c, d = P(xm, (last[1] + last[4]) / 2)
        body.append(f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{d:.2f}" stroke="{INK}" stroke-width="0.25" marker-end="url(#arr)"/>')
    # ściany
    for (k, x0, y0, x1, y1) in walls:
        a, b = P(x0, y1); c, d = P(x1, y0)
        fill = {"ext": INK, "int": INT, "chim": BRICK, "rail": "#8a857c"}[k]
        body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{fill}"/>')
    # okna (wg oferty: numer pozycji i szerokość otworu)
    for e in E:
        if e["t"] != "win" or e["f"] != f or e["poz"] == 4:
            continue
        o0, o1 = e["a"]; c0, c1 = e["c"]
        if e["axis"] == "x":
            a, b = P(o0, c1); c, d = P(o1, c0)
        else:
            a, b = P(c0, o1); c, d = P(c1, o0)
        body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#fff" stroke="{INK}" stroke-width="0.2"/>')
        if e["axis"] == "x":
            ym = (b + d) / 2
            body.append(f'<line x1="{a:.2f}" y1="{ym:.2f}" x2="{c:.2f}" y2="{ym:.2f}" stroke="#3b7da0" stroke-width="0.35"/>')
            outside = d + 3.2 if c0 < 0 or (f == 0 and c0 < 1) else b - 1.4
            body.append(t((a + c) / 2, outside, f"poz. {e['poz']} · {round((o1-o0)*100)}", 1.7, fill="#3b7da0"))
        else:
            xm = (a + c) / 2
            body.append(f'<line x1="{xm:.2f}" y1="{b:.2f}" x2="{xm:.2f}" y2="{d:.2f}" stroke="#3b7da0" stroke-width="0.35"/>')
            body.append(t(c + 1.2, (b + d) / 2 + 0.6, f"poz. {e['poz']} · {round((o1-o0)*100)}", 1.7, anchor="start", fill="#3b7da0"))
    # okno dachowe (rzut, linia przerywana)
    for e in E:
        if e["t"] == "skylight" and e["f"] == f:
            x0, y0, x1, y1 = e["r"]
            a, b = P(x0, y1); c, d = P(x1, y0)
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="none" stroke="#3b7da0" stroke-width="0.3" stroke-dasharray="1.2 0.8"/>')
            body.append(f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{d:.2f}" stroke="#3b7da0" stroke-width="0.15" stroke-dasharray="1.2 0.8"/>')
            body.append(t((a + c) / 2, d + 2.4, "okno dachowe (Velux)", 1.8, fill="#3b7da0"))
    # stalowy słup
    for e in E:
        if e["t"] == "box" and e["f"] == f and e["k"] == "steel":
            x0, y0, z0, x1, y1, z1 = e["b"]
            a, b = P(x0, y1); c, d = P(x1, y0)
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#3a3d40"/>')
            body.append(t(c + 1.0, b - 0.6, "słup stalowy", 1.7, anchor="start", fill=INT))
    # drzwi: łuk otwierania
    for e in doors:
        o0, o1 = e["a"]; c0, c1 = e["c"]; w = (o1 - o0) * S
        if e["axis"] == "x" and e.get("sw") == "-":
            hx, hy = P(o0, c0)
            body.append(f'<path d="M{hx:.2f},{hy:.2f} l0,{w:.2f} M{hx+w:.2f},{hy:.2f} A{w:.2f},{w:.2f} 0 0 1 {hx:.2f},{hy+w:.2f}" '
                        f'fill="none" stroke="{INT}" stroke-width="0.18"/>')
        elif e["axis"] == "x":
            hx, hy = P(o0, c1)
            body.append(f'<path d="M{hx:.2f},{hy:.2f} l0,{-w:.2f} M{hx+w:.2f},{hy:.2f} A{w:.2f},{w:.2f} 0 0 0 {hx:.2f},{hy-w:.2f}" '
                        f'fill="none" stroke="{INT}" stroke-width="0.18"/>')
        else:
            hx, hy = P(c1, o0)
            body.append(f'<path d="M{hx:.2f},{hy:.2f} l{w:.2f},0 M{hx:.2f},{hy-w:.2f} A{w:.2f},{w:.2f} 0 0 1 {hx+w:.2f},{hy:.2f}" '
                        f'fill="none" stroke="{INT}" stroke-width="0.18"/>')
    # opisy pomieszczeń
    for r in ROOMS:
        if r["f"] != f:
            continue
        x0, y0, x1, y1 = r["r"]
        cx, cy = P(*(r.get("lp") or ((x0 + x1) / 2, (y0 + y1) / 2)))
        small = (x1 - x0) < 1.3
        if kan:
            cx, cy = P(x0 + 0.12, y1 - 0.25)
            body.append(t(cx, cy + 1.0, r["name"], 2.0, "bold", "start", fill=INT,
                          rot=-90 if (y1 - y0) > 1.2 and (x1 - x0) < 1.0 else None))
            continue
        if small:
            body.append(t(cx, cy - 0.6, r["name"], 1.9, "bold", rot=-90 if (y1 - y0) > 1.2 and (x1 - x0) < 1.0 else None))
            if r["area"] and not ((y1 - y0) > 1.2 and (x1 - x0) < 1.0):
                body.append(t(cx, cy + 2.0, r["area"], 1.8, fill=INT))
        else:
            body.append(t(cx, cy - 1.6, r["name"], 3.0 if (x1 - x0) > 2.0 else 2.4, "bold"))
            if r["dims"]:
                body.append(t(cx, cy + 1.8, r["dims"], 2.3, fill=INT))
            body.append(t(cx, cy + 4.6, r["area"], 2.3, fill=INT))
    # wymiary zewnętrzne
    XL, XR = D["bounds"]["x"]; YF = D["bounds"]["y"][0]
    a, _ = P(XL, 0); c, _ = P(XR, 0); _, yb = P(0, YF)
    body.append(dim_h(a, c, yb + 10, f"{(XR-XL)*100:.0f} (zał.)"))
    a, _ = P(0, 0); c, _ = P(4.68, 0)
    body.append(dim_h(a, c, yb + 16, "468 wnętrze"))
    YR = 8.28
    top = D["bounds"]["y"][1] if f == 0 else YR
    xr, _ = P(XR, 0)
    _, y0p = P(0, YF); _, y1p = P(0, YR)
    body.append(dim_v(xr + 9, y0p, y1p, f"{(YR-YF)*100:.0f} dom główny (zał.)"))
    if f == 0:
        _, y2p = P(0, top)
        xa, _ = P(2.73, 0)
        body.append(dim_v(xa + 22, y1p, y2p, f"{(top-YR)*100:.0f} przybudówka (zał.)"))
        # strzałka ulica
        _, ys = P(0, YF)
        body.append(t(OX + 2.34 * S, ys + 23, "ULICA", 2.6, "bold", fill=INT))
        _, yo = P(0, top)
        body.append(t(OX + 1.3 * S, yo - 4, "ogródek", 2.4, fill=INT))
    else:
        _, ys = P(0, YF)
        body.append(t(OX + 2.34 * S, ys + 23, "ULICA", 2.6, "bold", fill=INT))
    sub = {0: "Wymiary pomieszczeń w cm z planu aktualnego (mur surowy); * pomiar w świetle. Grubości murów i okna orientacyjnie (zał.).",
           1: "Wymiary w cm z planu aktualnego (mur surowy). Wysokość podłoga–sufit 269 cm. Schody schematycznie.",
           2: "Wymiary w cm z planu aktualnego (mur surowy), w poziomie podłogi; skosy od ścianki kolankowej 60 cm (zał.)."}[f]
    head = {0: "Parter – rzut", 1: "Piętro 1 – rzut", 2: "Poddasze – rzut"}[f]
    if inst:
        body += inst_overlay()
        head = "Parter – instalacje na chudziaku i w ścianach"
        sub = "Wg szkicu v3 uzgodnionego 08.12.2026 (±20–30 cm). Wiązki c/n rura po rurze wg opisów rozdzielaczy R1, R2, R4; elektryka reprezentatywnie."
    if uf:
        body += uf_overlay()
        head = "Parter – podłogówka (pętle z R3)"
        sub = "Wg szkicu v2.1 z 08.12.2026 i zdjęć 13.07.2025. Rura Comap 16 × 2,0 na folii Comap z siatką 10 cm, spirale przeciwbieżne co 10 cm (uproszczone). Podział kuchni do sprawdzenia (?)."
    if kan:
        body += kan_overlay()
        head = "Parter – kanalizacja pod posadzką i w przejściu"
        sub = "W domu: plan z opisami i zdjęcia z budowy (±15 cm). W przejściu: szkic v6 z poprawkami właściciela (±20 cm), szczegóły na arkuszu przejścia 1:50."
    defs = ('<defs><marker id="arr" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto">'
            f'<path d="M0,0 L6,3 L0,6 z" fill="{INK}"/></marker></defs>')
    return svg_page(210, 297, defs + "".join(body) + title_block(210, 297, head, sub))


def kan_overlay():
    U = D["under"]
    out = []
    lab = {"K4": (0.25, -0.35), "K5": (0.25, 0.45), "S1": (0.25, 0), "D1": (0.25, 0), "S2": (0.2, -0.45)}
    for e in E:
        if e["t"] == "well" and e["k"] != "lid":
            cx, cy = P(e["x"], e["y"])
            col = PIPE_COL[e["k"]]
            big = e["r"] > 0.5
            out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{e["r"]*S:.2f}" fill="{col}" fill-opacity="{0.13 if big else 1}" stroke="{col if big else INK}" stroke-width="{0.35 if big else 0.25}"' + (' stroke-dasharray="1.2 0.8"' if big else '') + '/>')
            if big:
                out.append(t(cx + 1.2, cy + 0.8, {"ZD": "deszczówka", "ZS": "szambo"}[e["code"]], 2.0, "bold", fill=col))
            else:
                out.append(t(cx - 2.0, cy + 0.7, e["code"], 1.8, "bold", "end", fill=col))
    for e in E:
        if e["t"] != "pipe":
            continue
        col = PIPE_COL[e["k"]]
        pts = [q for i, q in enumerate(e["p"]) if i == 0 or (abs(q[0] - e["p"][i - 1][0]) > 1e-6 or abs(q[1] - e["p"][i - 1][1]) > 1e-6)]
        d = " ".join("%.2f,%.2f" % P(q[0], q[1]) for q in pts)
        out.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="1.1" stroke-linejoin="round" opacity="0.92"/>')
        a, b = e["p"][0], e["p"][1]
        if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:  # pion / wyjście w górę
            cx, cy = P(a[0], a[1])
            out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="1.0" fill="#fff" stroke="{col}" stroke-width="0.5"/>')
        if e["code"] in OUTDOOR:
            continue
        dx, dy = lab.get(e["code"], (0.2, -0.3))
        cx, cy = P(e["p"][0][0] + dx, e["p"][0][1] + dy)
        if e["code"] in ("S1", "D1"):
            cx, cy = P(e["p"][-2][0], e["p"][-2][1] + 0.6)
            cx += 1.6 if e["code"] == "D1" else -1.6
        out.append(t(cx, cy + 0.7, e["code"], 2.0, "bold", "start" if e["code"] not in ("S1",) else "end", fill=col))
    # legenda i tabela (lewa kolumna)
    x0, y0 = 10, 26
    out.append(t(x0, y0, "Kanalizacja (wszystkie rury Ø 110)", 3.0, "bold", "start"))
    items = [("p_grey", "szara woda → R1 → ulica"), ("p_wc", "WC → szambo (osobno)"), ("p_rain", "deszczówka, przelew górny → D1"), ("p_out", "odpływ szamba, przelew dolny → R3"), ("p_pass", "przepust na ogródek (pusty)")]
    for i, (k, s_) in enumerate(items):
        y = y0 + 6 + i * 4.6
        out.append(f'<line x1="{x0}" y1="{y-0.8}" x2="{x0+6}" y2="{y-0.8}" stroke="{PIPE_COL[k]}" stroke-width="1.1"/>')
        out.append(t(x0 + 8, y, s_, 2.1, anchor="start"))
    y = y0 + 6 + 5 * 4.6 + 2
    out.append(f'<circle cx="{x0+3}" cy="{y-0.8}" r="1.0" fill="#fff" stroke="{INK}" stroke-width="0.5"/>')
    out.append(t(x0 + 8, y, "wyjście w górę / pion", 2.1, anchor="start"))
    y += 8
    out.append(t(x0, y, "Głębokość osi rur (±0,00 = gotowa podłoga)", 2.3, "bold", "start"))
    rows = [("dom główny, dolna warstwa", "S1, D1", U["deep"]), ("dom główny, górna warstwa", "K4, K5", U["up"]),
            ("przybudówka, szara", "S2, K1, K3, Ł1, K6", U["anx"]), ("przybudówka, WC", "K2", U["wc"])]
    for i, (a_, b_, z) in enumerate(rows):
        yy = y + 5 + i * 7.2
        out.append(t(x0, yy, a_, 2.0, anchor="start"))
        out.append(t(x0, yy + 3.0, f"{b_}: {z:+.2f} m".replace(".", ",").replace("-", "−"), 2.0, anchor="start", fill=INT))
    yy = y + 5 + 4 * 7.2 + 1
    for line in ["Warstwy: chape 7 (zał.) + PUR 11", f"+ chudziak 11 cm; spód chudziaka {U['ch_bot']:.2f} m".replace(".", ",").replace("-", "−"),
                 "W domu spadki pominięte (poziomo).", "Wszystkie rury w rzeczywistości", "pomarańczowe – kolory tylko", "dla czytelności."]:
        out.append(t(x0, yy, line, 1.9, anchor="start", fill=INT)); yy += 3.3
    return out


INST_COL = {"i_gas": "#e6b800", "i_main": "#0b2f8a", "i_hw": "#d62020", "i_cw": "#1e5bd8", "i_rainw": "#9fb7c8", "i_drain": "#1f1f1f",
            "i_el": "#8a8a8a", "i_br": "#7a3b16", "i_fib": "#18a058", "i_duct": "#c9c9c9", "i_steel": "#a8b0b8", "i_air": "#9a9a9a"}


def inst_overlay():
    out = []
    # wyjścia Ø 110 (kanalizacja) jako punkty odniesienia
    for e in E:
        if e["t"] == "pipe" and e["code"] in ("K1", "K3", "Ł1", "K2", "K4", "K5"):
            a = e["p"][0]
            cx, cy = P(a[0], a[1])
            out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="1.1" fill="#e07a2e" stroke="{INK}" stroke-width="0.2"/>')
            out.append(t(cx + 1.6, cy - 1.0, e["code"], 1.8, "bold", "start", fill="#a04000"))
    for e in E:
        if e["t"] != "inst":
            continue
        col = INST_COL[e["k"]]
        pts = [q for i, q in enumerate(e["p"]) if i == 0 or (abs(q[0] - e["p"][i - 1][0]) > 1e-6 or abs(q[1] - e["p"][i - 1][1]) > 1e-6)]
        w = max(0.25, e["r"] * 2 * S)
        if len(pts) > 1:
            d = " ".join("%.2f,%.2f" % P(q[0], q[1]) for q in pts)
            out.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="{w:.2f}" stroke-linejoin="round" opacity="0.95"/>')
        a, b = e["p"][0], e["p"][-1]
        if len(e["p"]) == 2 and abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6 and b[2] > a[2] + 0.3:
            cx, cy = P(a[0], a[1])
            out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{max(0.5, e["r"] * S):.2f}" fill="#fff" stroke="{col}" stroke-width="0.3"/>')
    x0, y0 = 10, 26
    out.append(t(x0, y0, "Instalacje na chudziaku", 3.0, "bold", "start"))
    for i, (k, s_) in enumerate(D["inst_leg"]):
        y = y0 + 6 + i * 4.4
        out.append(f'<line x1="{x0}" y1="{y-0.8}" x2="{x0+6}" y2="{y-0.8}" stroke="{INST_COL[k]}" stroke-width="1.1"/>')
        out.append(t(x0 + 8, y, s_, 2.0, anchor="start"))
    y = y0 + 6 + len(D["inst_leg"]) * 4.4 + 1
    out.append(f'<circle cx="{x0+3}" cy="{y-0.8}" r="0.9" fill="#fff" stroke="{INK}" stroke-width="0.4"/>')
    out.append(t(x0 + 8, y, "pion w ścianie / do odbiornika", 2.0, anchor="start"))
    y += 4.4
    out.append(f'<circle cx="{x0+3}" cy="{y-0.8}" r="1.1" fill="#e07a2e" stroke="{INK}" stroke-width="0.2"/>')
    out.append(t(x0 + 8, y, "wyjście Ø 110 (kanalizacja)", 2.0, anchor="start"))
    y += 7
    for line in ["Wszystko leży na chudziaku,", "w warstwie PUR 11 cm.", "W przybudówce brak pionów", "w górę (poza odbiornikami).",
                 "Rozdzielnica prądu w piwnicy.", "Gaz bez odgałęzień – do kotła."]:
        out.append(t(x0, y, line, 1.9, anchor="start", fill=INT)); y += 3.3
    return out


UF_COL = {1: "#8e44ad", 2: "#1f6fd1", 3: "#e67e22", 4: "#c0392b", 5: "#119a7f", 6: "#5aa02c", 7: "#8b5a2b"}


def uf_overlay():
    out = []
    for e in E:
        if e["t"] == "foil":
            x0, y0, x1, y1 = e["r"]
            a, b = P(x0, y0), P(x1, y1)
            out.append(f'<rect x="{min(a[0], b[0]):.2f}" y="{min(a[1], b[1]):.2f}" width="{abs(b[0] - a[0]):.2f}" height="{abs(b[1] - a[1]):.2f}" fill="#f3efe2" opacity="0.7"/>')
    for e in E:
        if e["t"] == "inst" and e["k"] == "i_air":
            d = " ".join("%.2f,%.2f" % P(q[0], q[1]) for q in e["p"])
            out.append(f'<polyline points="{d}" fill="none" stroke="#9a9a9a" stroke-width="{0.11 * S:.2f}" opacity="0.8"/>')
        if e["t"] != "uf":
            continue
        d = " ".join("%.2f,%.2f" % P(q[0], q[1]) for q in e["p"])
        out.append(f'<polyline points="{d}" fill="none" stroke="{UF_COL[e["loop"]]}" stroke-width="0.32" stroke-linejoin="round"/>')
    for n, (x, y) in {1: (0.75, 16.15), 2: (0.62, 1.7), 3: (2.28, 1.9), 4: (3.63, 1.9), 5: (4.06, 5.9), 6: (2.97, 5.9), 7: (1.27, 20.1)}.items():
        cx, cy = P(x, y)
        out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="2.2" fill="#fff" stroke="{UF_COL[n]}" stroke-width="0.5"/>')
        out.append(t(cx, cy + 1.0, str(n), 2.8, "bold", fill=UF_COL[n]))
    for n, (x, y) in {5: (0.88, 9.8), 6: (0.88, 12.6), 1: (0.75, 14.75), 7: (0.45, 17.9)}.items():
        cx, cy = P(x, y)
        out.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="1.8" fill="#fff" stroke="{UF_COL[n]}" stroke-width="0.4"/>')
        out.append(t(cx, cy + 0.8, str(n), 2.2, "bold", fill=UF_COL[n]))
    x0, y0 = 10, 26
    out.append(t(x0, y0, "Podłogówka – wyjścia R3", 3.0, "bold", "start"))
    for i, (n, w, L, Lp) in enumerate(D["uf"]):
        y = y0 + 6 + i * 4.4
        out.append(f'<line x1="{x0}" y1="{y-0.8}" x2="{x0+5}" y2="{y-0.8}" stroke="{UF_COL[n]}" stroke-width="1.1"/>')
        w_ = w.replace(" ❓", " (?)").replace("połowa", "pół").replace(" (przepust w ścianie hol | salon)", "").replace("jadalnia, pas", "jadalnia")
        out.append(t(x0 + 7, y, f"{n}: {w_}", 1.8, anchor="start"))
        out.append(t(x0 + 7, y + 2.0, f"model ok. {L} m · projekt {Lp} m", 1.5, anchor="start", fill=INT))
    y = y0 + 6 + len(D["uf"]) * 4.4 + 2
    for line in ["Rura Comap 16 × 2,0 (5 warstw, EVOH),", "na folii Comap Rasterfolie (siatka 10 cm)", "na PUR 11 cm; wylewka 7 cm (zał.).",
                 "R3 w pralni, przy drzwiach.", "Szara gruba: Ø 110 powietrze do kominka", "(w PUR, zaplombowana)."]:
        out.append(t(x0, y, line, 1.8, anchor="start", fill=INT)); y += 3.2
    return out


# ---------------- przekrój ----------------
SX = 2.10  # płaszczyzna przekroju (x)
SOX, SOZ = 42.0, 160.0


def Q(y, z):
    return SOX + (y - D["bounds"]["y"][0]) * S, SOZ - z * S


def section():
    body = []
    cutb = []
    for e in E:
        if e["t"] == "box":
            x0, y0, z0, x1, y1, z1 = e["b"]
            if x0 <= SX <= x1 and e["k"] != "floor" or (e["k"] == "floor" and x0 <= SX <= x1):
                cutb.append((e["k"], y0, z0, y1, z1))
        elif e["t"] == "py":
            p = e["p"]
            xs = [x for x, _ in p]
            if min(xs) <= SX <= max(xs):
                # profil górny w SX
                top = None
                pts = p[1:-1]
                for (xa, za), (xb, zb) in zip(pts, pts[1:]):
                    if xa <= SX <= xb:
                        top = za + (zb - za) * (SX - xa) / (xb - xa)
                zb_ = min(z for _, z in p)
                if top and top > zb_:
                    cutb.append((e["k"], e["y"][0], zb_, e["y"][1], top))
        elif e["t"] == "slab":
            p = e["p"]; th = e["th"]
            seg = []
            n = len(p)
            for i in range(n):
                a, b = p[i], p[(i + 1) % n]
                if (a[0] - SX) * (b[0] - SX) <= 0 and a[0] != b[0]:
                    s = (SX - a[0]) / (b[0] - a[0])
                    seg.append((a[1] + s * (b[1] - a[1]), a[2] + s * (b[2] - a[2])))
                elif a[0] == SX:
                    seg.append((a[1], a[2]))
            if len(seg) >= 2:
                seg = sorted(set((round(y, 3), round(z, 3)) for y, z in seg))
                (ya, za), (yb, zb) = seg[0], seg[-1]
                pa, pb = Q(ya, za), Q(yb, zb)
                pc, pd = Q(yb, zb - th), Q(ya, za - th)
                col = "#3e434b" if e["k"] == "roof" else "#6b6f75"
                body.append(f'<polygon points="{pa[0]:.2f},{pa[1]:.2f} {pb[0]:.2f},{pb[1]:.2f} {pc[0]:.2f},{pc[1]:.2f} {pd[0]:.2f},{pd[1]:.2f}" fill="{col}"/>')
    # tło: zarys szczytu domu i przybudówki (widok)
    YF, YR = D["bounds"]["y"][0], 8.28
    a, b = Q(YF, INFO["eave"]); c, d = Q(YR, INFO["eave"])
    body.insert(0, f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{d:.2f}" stroke="#bdb6aa" stroke-width="0.2" stroke-dasharray="1 1"/>')
    for (k, y0, z0, y1, z1) in cutb:
        a, b = Q(y0, z1); c, d = Q(y1, z0)
        fill = {"ext": INK, "int": INT, "chim": BRICK, "rail": "#8a857c", "slab": "#a8957a", "floor": "#a8957a", "chud": "#9a9a94", "pur": "#e3cf7a",
                "glass": "#bfe0ee", "stair": "#d9c3a3", "lintel": BRICK, "sill": "#bdb6a6", "fr21": "#89ac76", "fr09": "#31372b", "door": "#31372b"}.get(k, INT)
        body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{fill}"'
                    + (f' stroke="{INT}" stroke-width="0.1"' if k == "stair" else "") + "/>")
    # teren
    a, b = Q(D["bounds"]["y"][0] - 1.5, -0.15); c, _ = Q(D["bounds"]["y"][1] + 1.5, 0)
    body.append(f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{b:.2f}" stroke="{INK}" stroke-width="0.5"/>')
    body += pipe_cut(0, SX, Q)
    # rzędne
    marks = [(0, "±0,00 podłoga parteru"), (2.70, "+2,70 sufit parteru"), (3.00, "+3,00 podłoga piętra (zał.)"),
             (5.69, "+5,69 sufit piętra"), (6.00, "+6,00 podłoga poddasza (zał.)"),
             (INFO["eave"], f"+{INFO['eave']:.2f} okap (zał.)".replace(".", ",")),
             (INFO["ridge"], f"+{INFO['ridge']:.2f} kalenica (zał.)".replace(".", ","))]
    xm = SOX - 4
    for z, s in marks:
        _, zz = Q(0, z)
        body.append(f'<line x1="{xm-2:.2f}" y1="{zz:.2f}" x2="{xm+2:.2f}" y2="{zz:.2f}" stroke="{INK}" stroke-width="0.2"/>')
        body.append(t(xm - 3, zz + 0.8, s, 2.0, anchor="end"))
    xa_, za_ = Q(15.0, INFO["a_high"] + 0.9)
    body.append(t(xa_, za_, "dach przybudówki: okap +2,70, przy lewym murze +3,60 (zał.); w przekroju (x = 210) ok. +2,90", 2.0, fill=INT))
    # nazwy pomieszczeń przecinanych
    for r in ROOMS:
        x0, y0, x1, y1 = r["r"]
        if x0 <= SX <= x1:
            zf = [0.0, 3.0, 6.0][r["f"]]
            cx, cz = Q((y0 + y1) / 2, zf + 1.3)
            body.append(t(cx, cz, r["name"], 2.4, "bold"))
    # wysokości pomieszczeń
    for (y, z0, z1, s) in [(0.7, 0, 2.70, "270"), (7.2, 0, 2.70, "270"), (0.7, 3.0, 5.69, "269"), (7.2, 3.0, 5.69, "269")]:
        a, b = Q(y, z0); _, d = Q(y, z1)
        body.append(dim_v(a, b, d, s))
    a, _ = Q(D["bounds"]["y"][0], 0); c, _ = Q(D["bounds"]["y"][1], 0)
    body.append(dim_h(a, c, SOZ + 12, f"ok. {INFO['len']*100:.0f} cm długości budynku (zał.)"))
    xk, _ = Q(13.0, 0)
    body.append(t(xk, SOZ + 17, "pod posadzką: chape 7 (zał.) · PUR 11 · chudziak 11; rura zbiorcza S2 i podejście kuchni K1 (−0,47), WC K2 (−0,59), przepust K6", 1.9, fill=INT))
    sub = f"Przekrój podłużny przez dom i przybudówkę (x = {SX*100:.0f} cm od lewego muru). Wysokości 270 i 269 – pomiar; reszta: założenia (zał.)."
    return svg_page(297, 210, "".join(body) + title_block(297, 210, "Przekrój podłużny A–A", sub))


def cross(Y=2.0):
    """Przekrój poprzeczny B–B przez dom główny (1:50)."""
    SC = 20.0
    ox, oz = 105.0 - 2.34 * SC, 236.0

    def R(x, z):
        return ox + x * SC, oz - z * SC
    body = []
    for e in E:
        if e["t"] == "box":
            x0, y0, z0, x1, y1, z1 = e["b"]
            if y0 <= Y <= y1 and x1 < 4.9 and x0 > -0.2:
                fill = {"ext": INK, "int": INT, "chim": BRICK, "rail": "#8a857c", "slab": "#a8957a", "floor": "#a8957a", "chud": "#9a9a94", "pur": "#e3cf7a",
                        "glass": "#bfe0ee", "stair": "#d9c3a3", "lintel": BRICK, "sill": "#bdb6a6", "fr21": "#89ac76", "fr09": "#31372b", "door": "#31372b"}.get(e["k"], INT)
                a, b = R(x0, z1); c, d = R(x1, z0)
                body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{fill}"/>')
        elif e["t"] == "py" and e["y"][0] <= Y <= e["y"][1]:
            pts = " ".join("%.2f,%.2f" % R(x, z) for x, z in e["p"])
            body.append(f'<polygon points="{pts}" fill="{INT if e["k"]=="int" else INK}"/>')
        elif e["t"] == "slab" and e["k"] == "roof":
            p, th = e["p"], e["th"]
            seg = []
            for i in range(len(p)):
                a, b = p[i], p[(i + 1) % len(p)]
                if (a[1] - Y) * (b[1] - Y) < 0:
                    s = (Y - a[1]) / (b[1] - a[1])
                    seg.append((a[0] + s * (b[0] - a[0]), a[2] + s * (b[2] - a[2])))
            if len(seg) == 2:
                (xa, za), (xb, zb) = seg
                pts = [R(xa, za), R(xb, zb), R(xb, zb - th), R(xa, za - th)]
                body.append('<polygon points="' + " ".join("%.2f,%.2f" % q for q in pts) + '" fill="#3e434b"/>')
    a, b = R(-1.0, -0.15); c, _ = R(5.7, 0)
    body.append(f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{b:.2f}" stroke="{INK}" stroke-width="0.5"/>')
    body += pipe_cut(1, Y, R)
    for r in ROOMS:
        x0, y0, x1, y1 = r["r"]
        if y0 <= Y <= y1:
            zf = [0.0, 3.0, 6.0][r["f"]]
            cx, cz = R((x0 + x1) / 2, zf + 1.4)
            body.append(t(cx, cz, r["name"], 3.0, "bold"))
    for z, s in [(0, "±0,00"), (2.70, "+2,70 sufit"), (3.00, "+3,00 (zał.)"), (5.69, "+5,69 sufit"), (6.00, "+6,00 (zał.)"),
                 (INFO["eave"], "+6,60 okap (zał.)"), (INFO["ridge"], "+9,69 kalenica (zał.)")]:
        _, zz = R(0, z)
        xm, _ = R(-0.55, 0)
        body.append(f'<line x1="{xm-2:.2f}" y1="{zz:.2f}" x2="{xm+2:.2f}" y2="{zz:.2f}" stroke="{INK}" stroke-width="0.2"/>')
        body.append(t(xm - 3, zz + 0.8, s, 2.2, anchor="end"))
    a, b = R(3.7, 0); _, d = R(0, 2.70); body.append(dim_v(a, b, d, "270"))
    a, b = R(3.7, 3.0); _, d = R(0, 5.69); body.append(dim_v(a, b, d, "269"))
    a, b = R(0.4, 6.0); _, d = R(0, 6.6); body.append(dim_v(a, b, d, "60"))
    a, _ = R(-0.16, 0); c, _ = R(4.84, 0); _, y = R(0, -0.15)
    body.append(dim_h(a, c, y + 16, "500 (zał.)"))
    body.append(dim_h(R(0, 0)[0], R(4.68, 0)[0], y + 22, "468"))
    lx, lz = R(4.0, -0.74)
    body.append(t(lx, lz + 0.8, "S1 szara · D1 deszczówka → ulica (oś −0,74)", 2.0, anchor="start", fill=INT))
    lx, lz = R(-0.6, -0.45)
    body.append(t(lx, lz, "chape 7 (zał.) · PUR 11 · chudziak 11", 2.0, anchor="start", fill=INT))
    kx, kz = R(0.2, 8.3)
    body.append(t(kx, kz, "dach ok. 51° (zał.)", 2.4, anchor="end", fill=INT))
    sub = f"Przekrój poprzeczny przez salon, sypialnię i biuro 2 (y = {Y*100:.0f} cm od ściany frontowej). Wysokości 270 i 269 – pomiar."
    return svg_page(210, 297, "".join(body) + title_block(210, 297, "Przekrój poprzeczny B–B", sub, 20, "skala 1:50 (A4)"))


def garden_sheet():
    """Działka z ogrodem – rzut 1:100 na A3 poziomo; ulica po prawej, przejście u góry (jak w projekcie ogrodu)."""
    Wp, Hp = 420, 297
    GY1 = D["garden"]["end"]
    gx0, gy0 = 30.0, 60.0
    XR_ = D["bounds"]["x"][1]

    def R(x, y):
        return gx0 + (GY1 - y) * S, gy0 + (XR_ - x) * S
    body = []
    col = {"pave": "#d9dcde", "bed": "#c9dcb3", "deck": "#d8b98f", "wood": "#9a6b45", "fence": "#8b6a4a", "alu": "#aeb4b9",
           "water": "#8cc6e6", "green": "#5f8f3a", "floor": "#efe9dd"}
    order = ["floor", "pave", "bed", "deck", "water", "alu", "wood", "green", "fence"]
    boxes = [e for e in E if e["t"] == "box" and (e["f"] == 4 or (e["f"] == 0 and e["k"] == "floor"))]
    for k in order:
        for e in boxes:
            if e["k"] != k:
                continue
            x0, y0, z0, x1, y1, z1 = e["b"]
            if k == "wood" and z1 > 2.3 and z0 > 2.2:  # rygle pergoli – cienkie linie
                a, b = R(x1, y1); c, d = R(x0, y0)
                body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="none" stroke="#7a5233" stroke-width="0.25"/>')
                continue
            a, b = R(x1, y1); c, d = R(x0, y0)
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{col[k]}"'
                        + (' stroke="#555" stroke-width="0.15"' if k in ("alu", "wood") else "") + "/>")
    # dom: mury parteru
    for e in E:
        if e["f"] == 0 and e["t"] == "box" and e["k"] in ("ext", "int", "chim") and e["b"][2] <= 1.2 < e["b"][5]:
            x0, y0, z0, x1, y1, z1 = e["b"]
            a, b = R(x1, y1); c, d = R(x0, y0)
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{INK if e["k"]=="ext" else INT}"/>')
        elif e["f"] == 0 and e["t"] == "px":
            ys = [y for y, _ in e["p"]]
            a, b = R(e["x"][1], max(ys)); c, d = R(e["x"][0], min(ys))
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{INK}"/>')
        elif e["f"] == 0 and e["t"] == "win":
            o0, o1 = e["a"]; c0, c1 = e["c"]
            if e["axis"] == "x":
                a, b = R(o1, c1); c, d = R(o0, c0)
                a, b, c, d = min(a, c), min(b, d), max(a, c), max(b, d)
            else:
                a, b = R(c1, o1); c, d = R(c0, o0)
                a, b, c, d = min(a, c), min(b, d), max(a, c), max(b, d)
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#fff" stroke="{INK}" stroke-width="0.15"/>')
    for r in ROOMS:
        if r["f"] == 0:
            x0, y0, x1, y1 = r["r"]
            cx, cy = R((x0 + x1) / 2, (y0 + y1) / 2)
            if (x1 - x0) > 1.0 and r["name"] != "Hol":
                body.append(t(cx, cy + 0.8, r["name"], 2.0, fill=INT))
    # rośliny (numerowane)
    names = []
    for e in E:
        if e["f"] != 4 or e["t"] not in ("tree", "shrub", "cyl"):
            continue
        cx, cy = R(e["x"], e["y"])
        rr = e["r"] * S
        fill = e["c"]
        op = "0.55" if e["t"] == "tree" else "0.8"
        body.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{rr:.2f}" fill="{fill}" fill-opacity="{op}" stroke="#2f4a22" stroke-width="0.2"/>')
    for (n_, x, y, r_) in D["garden"]["plants"]:
        if n_ not in names:
            names.append(n_)
        i = names.index(n_) + 1
        cx, cy = R(x, y)
        body.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="1.5" fill="#fff" stroke="#2f4a22" stroke-width="0.2"/>' + t(cx, cy + 0.7, str(i), 1.8, "bold"))
    # oświetlenie
    for e in E:
        if e["t"] == "light":
            cx, cy = R(e["x"], e["y"])
            colr = "#1f6fb2" if e["kind"] == "kran" else "#d0312d"
            body.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="0.8" fill="{colr}"/>')
    # opisy elementów
    for gl in D["garden"]["labels"]:
        cx, cy = R(gl["x"], gl["y"])
        if gl["name"] in ("Wiśnie 'Amanogawa'", "Rabata dolna"):
            continue
        body.append(t(cx, cy + 0.8, gl["name"], 2.0, "bold"))
    a, _ = R(0, GY1); c, _ = R(0, D["bounds"]["y"][0])
    _, yb = R(D["bounds"]["x"][0], 0)
    body.append(dim_h(a, c, yb + 8, f"ok. {(GY1 - D['bounds']['y'][0])*100:.0f} cm – działka od ulicy do końca ogrodu (zał.)"))
    a2, _ = R(0, GY1); c2, _ = R(0, D["bounds"]["y"][1])
    body.append(dim_h(a2, c2, yb + 15, f"ok. {D['garden']['len']*100:.0f} cm ogród za oranżerią"))
    xs, _ = R(0, D["bounds"]["y"][0]); _, yt = R(XR_, 0)
    body.append(t(xs + 6, (yt + yb) / 2, "ULICA", 2.8, "bold", fill=INT, rot=-90))
    body.append(t(gx0 + 20, gy0 - 4, "parkan drewniany (strona przejścia)", 2.2, fill=INT))
    # legenda roślin
    lx, ly = 30, 150
    body.append(t(lx, ly, "Rośliny (numery na rzucie)", 3.2, "bold", "start"))
    for i, n_ in enumerate(names):
        col_ = i // 9; row = i % 9
        body.append(t(lx + col_ * 95, ly + 7 + row * 5.2, f"{i+1}. {n_}", 2.5, anchor="start"))
    body.append(t(lx, ly + 62, "Czerwone kropki: oświetlenie (kinkiety na parkanie, reflektory pod wiśniami, lampy niskie, wodotrysk); niebieska: kran.", 2.3, anchor="start", fill=INT))
    body.append(t(lx, ly + 67, "Byliny i okrywowe są w rabatach (zielone pola), pełna lista w notatce Ogród/01_Wykaz_roślin.", 2.3, anchor="start", fill=INT))
    sub = "Projekt ogrodu (luty 2025) przeniesiony z rzutu 1:50 na plan domu. Położenie elementów ±20 cm; parkany 1,80 m (zał.)."
    return svg_page(Wp, Hp, "".join(body) + title_block(Wp, Hp, "Działka i ogród – rzut 1:100 (A3)", sub, 10, "skala 1:100 (A3)"))


# ---------------- przejście: rzut + profil 1:50 (A3) ----------------
def clip_seg(a, b, lims):
    """Przytnij odcinek 3D do półprzestrzeni p[axis] >= v."""
    t0, t1 = 0.0, 1.0
    for ax, v in lims:
        da, db = a[ax] - v, b[ax] - v
        if da < 0 and db < 0:
            return None
        if da < 0 or db < 0:
            tc = da / (da - db)
            if da < 0:
                t0 = max(t0, tc)
            else:
                t1 = min(t1, tc)
    if t1 - t0 < 1e-6:
        return None
    L = lambda u: [a[i] + u * (b[i] - a[i]) for i in range(3)]
    return L(t0), L(t1)


def passage_sheet():
    U = D["under"]
    W_, H_ = 420, 297
    SC = 20.0
    Y0, X_TOP = 7.55, 4.95
    ZT = 0.9

    def PX(y):
        return 22 + (y - Y0) * SC

    def PY(x):
        return 38 + (X_TOP - x) * SC

    def PZ(z):
        return 128 + (ZT - z) * SC
    AY1 = D["bounds"]["y"][1]
    XF = 2.73 + 1.96
    body = []
    body.append(t(22, 30, "Rzut przejścia (z góry)", 3.2, "bold", "start"))
    body.append(t(22, 120, "Profil – widok od muru sąsiada (rury i zbiorniki rzutowane na jedną płaszczyznę)", 3.2, "bold", "start"))
    # --- rzut: teren, mury
    a, b = PX(8.28), PY(XF); c, d = PX(AY1), PY(2.73)
    body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#efe9dc"/>')
    body.append(f'<line x1="{a:.2f}" y1="{b-0.6:.2f}" x2="{c:.2f}" y2="{b-0.6:.2f}" stroke="#8a7f6e" stroke-width="1.2"/>')
    body.append(t(c - 2, b - 2.4, "mur sąsiada", 2.3, anchor="end", fill="#8a7f6e"))
    for e in E:
        if e["t"] == "box" and e["f"] == 0 and e["k"] in ("ext", "chim"):
            x0, y0, z0, x1, y1, z1 = e["b"]
            if x1 < 2.0 or y1 < Y0 or z0 > 1.0:
                continue
            x0, y0 = max(x0, 2.0), max(y0, Y0)
            a, b = PX(y0), PY(min(x1, X_TOP)); c, d = PX(y1), PY(x0)
            body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="#4a4a4a"/>')
    body.append(t(PX(12.0), PY(2.25), "przybudówka (kuchnia, łazienka, pralnia, oranżeria)", 2.4, fill=INT))
    body.append(t(PX(7.75), PY(3.2), "dom główny", 2.4, fill=INT, rot=-90))
    # --- profil: teren, podłoga, mur tylny domu
    zg, tt, tb = U["zg"], U["t_top"], U["t_bot"]
    a = PX(Y0); c = PX(AY1 + 0.3)
    body.append(f'<rect x="{PX(8.28):.2f}" y="{PZ(zg):.2f}" width="{c-PX(8.28):.2f}" height="{PZ(-2.55)-PZ(zg):.2f}" fill="#f3eee4"/>')
    body.append(f'<line x1="{PX(8.28):.2f}" y1="{PZ(zg):.2f}" x2="{c:.2f}" y2="{PZ(zg):.2f}" stroke="#8a7f6e" stroke-width="0.5"/>')
    body.append(f'<line x1="{a:.2f}" y1="{PZ(0):.2f}" x2="{c:.2f}" y2="{PZ(0):.2f}" stroke="{INT}" stroke-width="0.2" stroke-dasharray="1.5 1"/>')
    body.append(t(c, PZ(0) - 1.0, "±0,00 podłoga (przybudówka za przejściem)", 2.1, anchor="end", fill=INT))
    body.append(t(c, PZ(zg) + 3.0, f"teren {zg:+.2f} (zał.)".replace(".", ",").replace("-", "−"), 2.1, anchor="end", fill="#8a7f6e"))
    body.append(f'<rect x="{PX(8.0):.2f}" y="{PZ(ZT-0.1):.2f}" width="{PX(8.28)-PX(8.0):.2f}" height="{PZ(-1.0)-PZ(ZT-0.1):.2f}" fill="#4a4a4a"/>')
    body.append(t(PX(7.75), PZ(0.2), "tylna ściana domu", 2.2, fill=INT, rot=-90))
    # --- zbiorniki i studzienki
    for e in E:
        if e["t"] != "well":
            continue
        col = PIPE_COL[e["k"]]
        big = e["r"] > 0.5
        lid = e["k"] == "lid"
        cx, cy = PX(e["y"]), PY(e["x"])
        if not lid:
            body.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{e["r"]*SC:.2f}" fill="{col}" fill-opacity="{0.12 if big else 0.85}" stroke="{col if big else INK}" stroke-width="{0.4 if big else 0.25}"' + (' stroke-dasharray="2 1"' if big else '') + '/>')
        else:
            body.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{e["r"]*SC:.2f}" fill="none" stroke="{col}" stroke-width="0.3"/>')
        a, b = PX(e["y"] - e["r"]), PZ(e["z"][1]); c, d = PX(e["y"] + e["r"]), PZ(e["z"][0])
        body.append(f'<rect x="{a:.2f}" y="{b:.2f}" width="{c-a:.2f}" height="{d-b:.2f}" fill="{col}" fill-opacity="{0.10 if big else (0.25 if lid else 0.8)}" stroke="{col}" stroke-width="{0.4 if big else 0.25}"/>')
        if big:
            nm = {"ZD": "Zbiornik deszczówki", "ZS": "Szambo"}[e["code"]]
            body.append(t(cx, cy - 3.0, nm, 2.6, "bold", fill=col))
            body.append(t(cx, cy + 0.2, "Ø ≈ 1,81 · ok. 3 m³", 2.1, fill=col))
            body.append(t(cx, PZ(-1.55), nm, 2.6, "bold", fill=col))
            body.append(t(cx, PZ(-1.55) + 3.4, "kręgi Ø ≈ 1,81 m", 2.1, fill=col))
            wl = tb + 0.10 + 1.50
            body.append(f'<line x1="{a+0.8:.2f}" y1="{PZ(wl):.2f}" x2="{c-0.8:.2f}" y2="{PZ(wl):.2f}" stroke="{col}" stroke-width="0.3" stroke-dasharray="2 1"/>')
            body.append(t(c - 1.2, PZ(wl) + 2.6, "max. woda ≈ 1,5 m", 1.8, anchor="end", fill=col))
        elif not lid:
            body.append(t(cx, cy - e["r"] * SC - 1.2, e["code"], 2.3, "bold", fill=col))
            body.append(t((a + c) / 2, d + 3.0, e["code"], 2.3, "bold", fill=col))
    # --- rury
    pipes = []
    for e in E:
        if e["t"] != "pipe":
            continue
        segs = []
        for a, b in zip(e["p"], e["p"][1:]):
            c = clip_seg(a, b, [(0, 2.53), (1, Y0)])
            if c:
                segs.append(c)
        if not segs:
            continue
        pipes.append((e, segs))
    for e, segs in pipes:
        col = PIPE_COL[e["k"]]
        w = 2 * e["r"] * SC
        for a, b in segs:
            ya, yb = a[1], b[1]
            body.append(f'<line x1="{PX(ya):.2f}" y1="{PY(a[0]):.2f}" x2="{PX(yb):.2f}" y2="{PY(b[0]):.2f}" stroke="{col}" stroke-width="{w:.2f}" stroke-linecap="round" opacity="0.85"/>')
            za, zb = min(a[2], ZT - 0.05), min(b[2], ZT - 0.05)
            body.append(f'<line x1="{PX(ya):.2f}" y1="{PZ(za):.2f}" x2="{PX(yb):.2f}" y2="{PZ(zb):.2f}" stroke="{col}" stroke-width="{w:.2f}" stroke-linecap="round" opacity="0.85"/>')
    # etykiety rur (rzut) – ręcznie dobrane miejsca
    LAB = {"S1": (8.55, 3.45, -1), "D1": (9.7, 3.95, 1), "K4": (9.8, 4.0, 1), "K5": (8.75, 3.62, 1), "S2": (10.3, 2.95, 1),
           "Z1": (9.05, 3.42, -1), "Z2": (14.5, 4.2, 1), "Z3": (12.0, 3.40, -1), "Z4": (11.55, 3.18, -1), "RY1": (10.6, 4.59, -1),
           "RY2": (12.35, 2.98, -1), "K2": (16.71, 2.95, -1), "K6": (20.4, 4.2, 1)}
    for e, segs in pipes:
        if e["code"] not in LAB:
            continue
        y, x, side = LAB[e["code"]]
        body.append(t(PX(y), PY(x) - 2.0 * side + (0.8 if side < 0 else 0), e["code"], 2.1, "bold", fill=PIPE_COL[e["k"]]))
    # Y
    body.append(f'<circle cx="{PX(8.75):.2f}" cy="{PY(3.45):.2f}" r="1.0" fill="#fff" stroke="{INK}" stroke-width="0.3"/>')
    body.append(t(PX(8.75) + 1.6, PY(3.45) + 3.6, "Y", 2.2, "bold", "start"))
    # wymiary
    yb = PY(XF) - 6
    for d_, lab in [(4.85, "4,85 – oś zbiornika deszczówki"), (8.60, "8,60 – oś szamba")]:
        body.append(dim_h(PX(8.28), PX(8.28 + d_), yb - (0 if d_ < 5 else 5.5), lab))
    zd = PX(AY1) + 6
    body.append(dim_v(zd, PZ(zg), PZ(tb), f"{(zg - tb):.2f} m".replace(".", ",")))
    body.append(t(zd + 2, PZ(tt) + 0.8, f"strop {tt:+.2f}".replace(".", ",").replace("-", "−"), 2.0, anchor="start", fill=INT))
    body.append(t(zd + 2, PZ(tb) + 0.8, f"dno {tb:+.2f}".replace(".", ",").replace("-", "−"), 2.0, anchor="start", fill=INT))
    # --- legenda i tabela głębokości (prawa kolumna)
    lx, ly = 336, 38
    body.append(t(lx, ly, "Kanalizacja w przejściu", 3.2, "bold", "start"))
    items = [("p_grey", "szara: K5 + S2 → R1 → Z1 → Y → S1"), ("p_out", "szambo → Z2 → R3 → Y → S1"), ("p_out", "przelew dolny Z3 → R3"),
             ("p_wc", "WC: K4 (piętro), K2 (dół) → szambo"), ("p_rain", "rynny RY1, RY2 → zbiornik"), ("p_rain", "przelew górny Z4 → R2 → D1"),
             ("p_pass", "K6 – przepust (pusty) do ogrodu")]
    for i, (k, s_) in enumerate(items):
        y = ly + 7 + i * 4.8
        body.append(f'<line x1="{lx}" y1="{y-0.8}" x2="{lx+6}" y2="{y-0.8}" stroke="{PIPE_COL[k]}" stroke-width="1.6"/>')
        body.append(t(lx + 8, y, s_, 2.1, anchor="start"))
    y = ly + 7 + len(items) * 4.8 + 4
    body.append(t(lx, y, "Studzienki PE Ø 315", 2.5, "bold", "start"))
    for i, s_ in enumerate(["R1 sifonput 1×110 + syfon – szara", "R2 toezichtput 2×110 – przelew górny", "R3 toezichtput 3×110 – rewizja szamba"]):
        body.append(t(lx, y + 4.5 + i * 4.0, s_, 2.1, anchor="start"))
    y += 4.5 + 3 * 4.0 + 5
    body.append(t(lx, y, "Głębokości osi (±0,00 = podłoga)", 2.5, "bold", "start"))
    rows = [("wyjście K4, K5 z domu", U["up"]), ("wyjście S2, K6 z przybudówki", U["anx"]), ("wlot do szamba (K4, K2)", -0.60),
            ("R1 wlot / wylot", -0.52), ("odpływ szamba → R3", -0.66), ("Y na S1 (dolna warstwa)", U["deep"]), ("przelew dolny / górny", -0.60)]
    for i, (a_, z) in enumerate(rows):
        yy = y + 4.5 + i * 4.0
        body.append(t(lx, yy, a_, 2.1, anchor="start"))
        body.append(t(lx + 70, yy, f"{z:+.2f}".replace(".", ",").replace("-", "−"), 2.1, anchor="end", fill=INT))
    yy = y + 4.5 + len(rows) * 4.0 + 4
    for line in ["Spadki na zewnątrz orientacyjne – rury", "opadają od domu do Y (−0,75).", "Zbiorniki: Ø wewn. ≈ 1,6 m; 1,5 m wody",
                 "≈ 3,0 m³; strop pod chudziakiem, dno", "ok. 2,1 m pod terenem (zał.).", "Deszczówka ok. ¼ pod przybudówką.",
                 "RY2 schodzi z okapu niskiego dachu", "(+2,70), na profilu ucięta."]:
        body.append(t(lx, yy, line, 2.0, anchor="start", fill=INT)); yy += 3.4
    sub = "Wg szkicu v6 z poprawkami właściciela (07.12.2026), ±20 cm. Przejście 1,96 m (projekt ogrodu 1:50). Rury Ø 110, w rzeczywistości pomarańczowe."
    return svg_page(W_, H_, "".join(body) + title_block(W_, H_, "Przejście przy przybudówce – kanalizacja, szambo, deszczówka", sub, 20, "skala 1:50 (A3)"))


if __name__ == "__main__":
    files = []
    for lv in [l for l in LEVELS if l["f"] <= 2]:
        fn = f"plan_{lv['f']}.svg"
        open(fn, "w", encoding="utf-8").write(plan(lv)); files.append(fn)
    open("plan_0_kanalizacja.svg", "w", encoding="utf-8").write(plan(LEVELS[0], kan=True)); files.append("plan_0_kanalizacja.svg")
    open("plan_0_instalacje.svg", "w", encoding="utf-8").write(plan(LEVELS[0], inst=True)); files.append("plan_0_instalacje.svg")
    open("plan_0_podlogowka.svg", "w", encoding="utf-8").write(plan(LEVELS[0], uf=True)); files.append("plan_0_podlogowka.svg")
    open("przejscie_kanalizacja.svg", "w", encoding="utf-8").write(passage_sheet()); files.append("przejscie_kanalizacja.svg")
    open("przekroj.svg", "w", encoding="utf-8").write(section()); files.append("przekroj.svg")
    open("przekroj_B.svg", "w", encoding="utf-8").write(cross()); files.append("przekroj_B.svg")
    open("ogrod.svg", "w", encoding="utf-8").write(garden_sheet()); files.append("ogrod.svg")
    pdfs = []
    for fn in files:
        out = fn.replace(".svg", ".pdf")
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", out, fn], check=True)
        pdfs.append(out)
    print("ok", files)
