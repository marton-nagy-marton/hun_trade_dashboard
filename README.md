# Magyar külkereskedelem — COMEXT dashboard

Forrás: Eurostat COMEXT, `DS-045409` — EU külkereskedelem 1988 óta HS2-4-6 és CN8 szerint.
Riporter: `HU` (Magyarország). Nyers ország- és speciális partnerkódok, összesítő aggregátumok nélkül.
Termékek: `TOTAL`, `00` (bizalmas partneradat-összesítés) és HS2 fejezetek
(01–76, 78–97, 99). Időszak: 2010-01-tól a legfrissebb hónapig.

## Miért HS2?

A CN8-szintű teljes letöltés (kb. 10 000 termék × ~190 partner × 2 forgalom × ~190 hónap)
több százmillió sor lenne, nem tárolható GitHubon és nem lekérdezhető gyorsan.
A HS2- és `00`-szint (98 termékkód) ugyanazt a vezetői logikát adja, kb. 6–7 millió sorral,
egyetlen tömörített Parquet fájlban (~50–90 MB).

Ha később CN8-ra van szükség, a `scripts/fetch_full.py` `--product-level` paramétere
bővíthető, de akkor particionált tárolás és DuckDB / BigQuery kell.

## Projektstruktúra

```
app.py                          # Streamlit dashboard (magyar nyelvű, 4 oldal)
src/
  comext.py                     # COMEXT API kliens, JSON-stat parse, retry
  reference.py                  # Országok, HS2, kontinensek, aggregátumok
scripts/
  fetch_full.py                 # Egyszeri teljes letöltés 2010-01-től
  update_monthly.py             # Havi frissítés: utolsó 3 hónap felülírása
  generate_demo.py              # Bemutató adat generálása (ha nincs valódi fájl)
data/
  hungary_comext_monthly.parquet # Konszolidált adat (GitHubon tárolva)
.github/workflows/
  monthly-update.yml            # Havi automatikus frissítés
  fetch-full.yml                # Manuális teljes letöltés
```

## Adatfájl formátuma

`data/hungary_comext_monthly.parquet` — egyetlen Parquet fájl, Snappy tömörítés:

| Oszlop | Típus | Leírás |
| --- | --- | --- |
| month | string `YYYY-MM` | Hónap |
| reporter | string | Mindig `HU` |
| partner | string | COMEXT partnerkód, pl. `DE`, `EL`, `UK`, `CN` |
| product | string | `TOTAL` vagy HS2 `01`–`97` |
| flow | int | `1` = behozatal, `2` = kivitel |
| value_eur | float | Érték euróban |
| quantity_100kg | float | Mennyiség 100 kg-ban (ha elérhető) |

Előnyök: oszlopos, gyorsan szűrhető DuckDB-vel, GitHubon tárolható (100 MB alatt),
verziózható, és a Streamlit `st.cache_data` + DuckDB pushdown-nal kis késleltetéssel
lekérdezhető. Nem CSV: a CSV lassú, nagy, és nincs típusa.

Görögország kódja COMEXT-ben `EL`, az Egyesült Királyságé `UK` (nem `GR` / `GB`).

## Telepítés

```bash
uv python install
uv sync --locked --no-dev --no-install-project
```

## Egyszeri letöltés

```bash
uv run --no-sync python scripts/fetch_full.py --start 2010-01 --out data/hungary_comext_monthly.parquet
```

Kb. 1500 API-hívás, 4 szállal, újraindítható (checkpoint). Ne kérj le egyszerre
minden partnert és minden terméket — a COMEXT 413-as aszinkron válasszal tér vissza.
A script partnereként és 24 hónapos ablakonként darabol.

## Dashboard futtatása

```bash
uv run --no-sync streamlit run app.py
```

## Havi frissítés helyben

```bash
uv run --no-sync python scripts/update_monthly.py --out data/hungary_comext_monthly.parquet --months 4
```

Ez csak az utolsó 4 hónapot tölti le újra (3 hónap felülírás + 1 hónap biztonsági
átfedés a revíziók miatt), majd a Parquet-ben kicseréli azokat a hónapokat.

## GitHub automatizáció

- `monthly-update.yml`: minden hónap 20-án 06:00 UTC-kor a `uv.lock` alapján
  telepíti a függőségeket, smoke testet futtat, lefuttatja `update_monthly.py`-t,
  és ha változott a Parquet, commitolja.

A Parquet 100 MB alatti, ezért sima Git tárolás elég. Ha 100 MB fölé nőne,
kapcsolj Git LFS-re (`git lfs track "*.parquet"`).

## Megjegyzések a dashboard logikájához

- Aggregátumok (EU, V4, szomszédok, kontinensek, világ) **a nyers országadatokból**
  számítódnak, nem a COMEXT aggregátumaiból, így nincs dupla számolás. A dashboard
  az elemzésből kihagyja a speciális partnerkódokat; ezek a Parquet-fájlban és a
  letöltési kódban változatlanul megmaradnak.
- Ha a felhasználó egy aggregátumot és annak egy tagországát is kiválasztja,
  a dashboard az **uniót** veszi, nem az összeget.
- Az időbontás (havi / negyedéves / éves) határozza meg a választható kezdő és
  záró időszakokat. Alapértelmezésben a legutóbbi időszak előző évi párjától
  indul a kijelölt tartomány. Az év/év KPI-változások az előző év azonos
  hónapjaiból számolódnak akkor is, ha azok kívül esnek a kijelölt tartományon.
- Ha a kijelölt záró negyedév vagy év nem teljes, az alkalmazás figyelmeztet,
  és az értéket csak a rendelkezésre álló hónapok alapján számolja.
- %-os nézetben a nevező mindig a teljes magyar forgalom (világösszesen)
  az adott időszakban és forgalomban.

## Diagramok

Az első, Áttekintés oldal a teljes külkereskedelmi forgalmat mutatja, és nem követi a földrajzi vagy termékoldal szűrőit. A helyzetkép fixen a 10 legnagyobb partnert és az 5 legnagyobb termékkategóriát mutatja; a globális kategóriaszám-beállítás ezeket nem módosítja. A KPI-listák a legutóbbi kiválasztott hónap, negyedév vagy év értékeit mutatják, nem a teljes kiválasztott tartomány összegét.
Az intra-/extra-EU besorolás a `src/reference.py` jelenlegi `Európai Unió` és `EU-n kívüli országok` aggregátumait használja, nem a történeti tagságot.

Termékbontási taxonómia: a bal oldali beállítások között kiválasztott felső szint 13, a középszint 28 kézzel kialakított HS-fejezetcsoportot tartalmaz; a részletes szint a meglévő HS2-kódokat használja. A kiválasztott szint közös beállításként érvényesül az oldalakon; a kategóriaszám-beállítás a földrajzi, termékbontási és összehasonlító diagramokra vonatkozik. Az Információ oldal táblázata közvetlenül a kódban definiált háromszintű besorolásból épül fel. A csoportosítás a WCO Harmonizált Rendszer fejezeteire és fejezetcsoportjaira épül: https://www.wcoomd.org/en/topics/nomenclature/instrument-and-tools/hs-nomenclature-2022-edition/hs-nomenclature-2022-edition.aspx. A csoportok nevei és határai a dashboard számára készültek; minden részletes termékkód pontosan egy csoportba tartozik minden szinten.

Az Összehasonlítás oldalon két ország vagy két termékkategória export- és importösszetétele hasonlítható össze. A termékkategória kiválasztásánál ugyanaz a három taxonómiai szint érhető el.

Halmozott oszlopdiagramok: a Viridis-paletta teljes színskálája a megjelenített kategóriák számához igazodik; a szegmensek nagyság szerint csökkenő sorrendben jelennek meg, az Egyéb kategória pedig mindig a rúd végén, szürkével (#9E9E9E). A Lekérdezés oldal az értékeket milliárd euróban (Mrd €), kerekítés nélkül mutatja és exportálja, függetlenül a globális Megjelenítés beállítástól.

## Helyi első letöltés

Lásd `LOCAL_FETCH.md` és `scripts/fetch_local.py` — először smoke test (1 hónap, 2 partner), majd teljes futás háttérben, checkpointtel újraindítható.
