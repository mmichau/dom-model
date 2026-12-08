import json, re, sys

local = "--local" in sys.argv
tpl = open("template.html", encoding="utf-8").read()
model = open("model.json", encoding="utf-8").read()
sheets = [("plan_0.svg", "Parter – rzut 1:100"), ("plan_1.svg", "Piętro 1 – rzut 1:100"), ("plan_2.svg", "Poddasze – rzut 1:100"), ("plan_0_kanalizacja.svg", "Parter – kanalizacja pod posadzką i w przejściu 1:100"), ("plan_0_instalacje.svg", "Parter – instalacje na chudziaku i w ścianach 1:100"), ("plan_0_podlogowka.svg", "Parter – podłogówka 1:100"), ("przejscie_kanalizacja.svg", "Przejście – szambo, deszczówka, studzienki 1:50 (A3)"),
          ("przekroj.svg", "Przekrój podłużny A–A 1:100"), ("przekroj_B.svg", "Przekrój poprzeczny B–B 1:50"), ("ogrod.svg", "Działka i ogród – rzut 1:100 (A3)")]
html = []
for fn, cap in sheets:
    s = open(fn, encoding="utf-8").read()
    s = re.sub(r'width="[\d.]+mm" height="[\d.]+mm" ', '', s, count=1)
    s = s.replace("<svg ", '<svg role="img" aria-label="%s" ' % cap, 1)
    # unikalne id markerów w każdym arkuszu
    tag = fn.split(".")[0]
    s = s.replace('id="arr"', f'id="arr_{tag}"').replace("url(#arr)", f"url(#arr_{tag})")
    html.append(f'<button class="sheet" type="button">{s}<span>{cap}</span></button>')
three = "node_modules/three/build/three.min.js" if local else "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"
orbit = "node_modules/three/examples/js/controls/OrbitControls.js" if local else "https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"
out = (tpl.replace("__SHEETS__", "".join(html)).replace("__MODEL__", model.replace("</", "<\\/"))
       .replace("__THREE__", three).replace("__ORBIT__", orbit))
fn = "test.html" if local else "index.html"
open(fn, "w", encoding="utf-8").write(out)
print(fn, len(out))
