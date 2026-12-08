# Dom – model 3D, rzuty i przekroje

Model szeregowca z 1932 r. (Brugia) z przybudówką i ogrodem. Jedno źródło danych (`model.py`), z którego powstają:

- interaktywny model 3D (strona HTML, Three.js),
- rzuty parteru, piętra 1 i poddasza (1:100, A4),
- przekrój podłużny A–A (1:100) i poprzeczny B–B (1:50),
- arkusz działki z ogrodem (1:100, A3),
- jeden PDF ze wszystkimi arkuszami.

## Pliki

| Plik | Co robi |
|---|---|
| `model.py` | **Dane domu**: wymiary pomieszczeń, ściany, otwory, okna z oferty Malec O24/00997-2, dachy, schody, ogród. Na górze stałe i założenia (`ASSUMPTIONS`). Tu wprowadza się nowe pomiary. |
| `plans.py` | Rysuje rzuty, przekroje i arkusz ogrodu jako SVG i zamienia na PDF (`rsvg-convert`). |
| `build_page.py` | Składa stronę `index.html` z szablonu, danych i arkuszy SVG. `--local` używa lokalnej kopii Three.js z `node_modules`. |
| `template.html` | Szablon strony: wygląd, sterowanie, rysowanie modelu w Three.js. |
| `build.sh` | Wszystko naraz → `build/`. |
| `render.py` | Fotorealistyczny render w Blenderze (Cycles): `python3 render.py ulica 1600 128` (widoki: `ulica`, `ogrod`, `lotniczy`; szerokość; próbki). Wymaga `pip install bpy`. Sąsiednie domy są umowne. |

Pliki wynikowe (`model.json`, `*.svg`, `*.pdf`, `index.html`, `build/`) nie są w repozytorium – odtwarza je `./build.sh`.

## Wymagania (WSL / Ubuntu)

```bash
sudo apt install python3 librsvg2-bin poppler-utils
```

Strona ładuje Three.js r128 z CDN (cdnjs / jsdelivr), więc do oglądania potrzebny jest internet.

## Użycie

```bash
./build.sh
# wynik: build/rzuty_przekroje_ogrod.pdf, build/dom_3d.html
```

`build/dom_3d.html` otwiera się w przeglądarce (z Windows: `explorer.exe build/dom_3d.html`).

## Układ współrzędnych (metry)

- `x` – w poprzek domu, 0 = wewnętrzne lico lewego muru (strona holu i schodów),
- `y` – w głąb działki, 0 = wewnętrzne lico ściany frontowej (ulica),
- `z` – w górę, 0 = podłoga parteru.

## Praca z wersjami

- Każda zmiana danych = jeden commit, np. `git commit -am "Velux biuro 2: rozmiar MK04"`.
- Ważne wersje oznaczone tagami `v1`…`v8`; kolejne: `git tag v9`.
- Historia wymiarów: `git log -p model.py`; różnice między wersjami: `git diff v4 v5 -- model.py`.
- Notatki do każdej wersji (co zmierzone, co założone): vault Obsidian `Dom/Plan_domu/04_Model_3D.md`.

## Historia

| Wersja | Zmiany |
|---|---|
| v1 | rzuty, przekroje, model 3D z planu aktualnego i pomiarów wysokości |
| v2 | okna z oferty Malec (rama + 2 cm otworu), warstwa ogrodu, arkusz A3 |
| v3 | przejścia bez drzwi (jadalnia–kuchnia, kuchnia–hol, hol–oranżeria), drzwi sypialni i biura 2 do wewnątrz |
| v4 | szprosy w nadświetlach, nadproża z cegły na rąb, parapety, pilastry przy drzwiach (wg elewacji 1932) |
| v5 | stalowy słup w narożniku oranżerii, Velux w biurze 2 |
| v6 | warstwy pod posadzką parteru (chape zał., PUR 11, chudziak 11) i kanalizacja Ø 110: trasy, głębokości, piony z piętra; arkusz „Parter – kanalizacja” |
| v7 | kanalizacja w przejściu: szambo i zbiornik deszczówki (kręgi Ø ≈ 1,81, ok. 3 m³), studzienki R1–R3 PE Ø 315, trójnik Y na S1, rynny, przelewy, K6 do końca przejścia; arkusz „Przejście” 1:50 (A3) |
| v8 | instalacje na chudziaku i w ścianach (szkic v3 z 08.12.2026): gaz, woda główna, wiązki c/n rura po rurze (R1, R2, R4), deszczówka, czarne odpływy Ø 50/75, elektryka; przełącznik „Instalacje” z podziałem na systemy; K1, Ł1, K3 przesunięte wg zdjęć; arkusz „Parter – instalacje” |
| v9 | podłogówka (szkic v2.1 z 08.12.2026): folia Comap Rasterfolie z siatką 10 cm na PUR, rura Comap 16 × 2,0 (pomarańczowa) w spiralach przeciwbieżnych co 10 cm, 7 pętli z R3 (pralnia) z rurami przesyłowymi przez korytarz, kuchnię i jadalnię; przełącznik „Podłogówka” z tabelą długości; rura Ø 110 powietrza do kominka (w PUR); arkusz „Parter – podłogówka” |
| – | `render.py`: render fotorealistyczny (Blender/Cycles) |
