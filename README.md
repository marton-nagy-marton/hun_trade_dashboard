# Magyar külkereskedelem — COMEXT dashboard

Forrás: Eurostat COMEXT, `DS-045409` — EU külkereskedelem 1988 óta HS2-4-6 és CN8 szerint.
Riporter: `HU` (Magyarország). Nyers ország- és speciális partnerkódok, összesítő aggregátumok nélkül.
Termékek: `TOTAL` és a KSH-adatokban szereplő HS2/KN2 fejezetek
(01–76, 78–97, 99; 97 fejezet). A COMEXT `00` kód (bizalmas
partneradat-összesítés) nem szerepel a KSH-adatokban, ezért a
dashboardból és a letöltésből is ki van zárva. Időszak: 2010-01-tól
a legfrissebb teljes hónapig.

## Miért HS2?

A CN8-szintű teljes letöltés (kb. 10 000 termék × ~190 partner × 2 forgalom × ~190 hónap)
több százmillió sor lenne, nem tárolható GitHubon és nem lekérdezhető gyorsan.
A HS2-szint (TOTAL + 97 fejezet) ugyanazt a vezetői logikát adja, kb. 6–7 millió sorral,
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
  update_monthly.py             # Teljességkapus napi frissítés (gate/probe/update)
  generate_demo.py              # Bemutató adat generálása (ha nincs valódi fájl)
data/
  hungary_comext_monthly.parquet # Konszolidált adat (GitHubon tárolva)
.github/workflows/
  monthly-update.yml            # Napi gate + probe; csak teljes hónap commitolódik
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
verziózható, és a Streamlit `st.cache_resource` megosztja a csak olvasható betöltött
adatkeretet az újrafuttatások között, alacsonyan tartva a memóriahasználatot. Nem CSV:
a CSV lassú, nagy, és nincs típusa.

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
python3 scripts/update_monthly.py --gate
python3 scripts/update_monthly.py --probe
uv run --no-sync python scripts/update_monthly.py --update --months 4 --out data/hungary_comext_monthly.parquet
```

Az update csak akkor tölt le, ha a probe szerint a várt hónap teljes
(WORLD mindkét forgalomra, mind a 26 EU-partner és a nem-EU őrpartnerek
pozitív értékkel). Az Intrastat (EU) később érkezik, mint az Extrastat
(nem-EU); a részleges hónap soha nem íródik be. Letöltéskor az utolsó
4 hónap minden hónapja validálódik írás előtt, a csere atomi, a
`data/vintage/comext_monthly.json` rögzíti a legfrissebb teljes hónapot.
A dashboard nem mutat a vintage szerinti legfrissebb teljes hónapnál
későbbi hónapot.

## GitHub automatizáció

- `monthly-update.yml`: naponta 07:15-kor (Europe/Budapest) stdlib-only
  gate; a publikálási ablakon kívül nincs hálózati forgalom. Ablakban
  probe, és csak teljes hónap esetén update + commit (Parquet + vintage
  együtt). Kihagyott megjelenés / hiba esetén dedupált GitHub issue
  nyílik (`missed-release` / `update-failure`), sikeres teljes commit
  után automatikusan záródik. Részletek: `docs/monthly-update-redesign.md`.

A Parquet 100 MB alatti, ezért sima Git tárolás elég. Ha 100 MB fölé nőne,
kapcsolj Git LFS-re (`git lfs track "*.parquet"`).

## Megjegyzések a dashboard logikájához

- Aggregátumok (EU, V4, szomszédok, kontinensek, világ) **a nyers partneradatokból**
  számítódnak, nem a COMEXT aggregátumaiból, így nincs dupla számolás.
  A dashboard KSH-val összevethető univerzumot mutat: a speciális
  partnerkódok (QP–QZ, bizalmas/meg nem nevezett forgalom) minden
  összesenből, aggregátumból és rangsorból ki vannak zárva; a
  „Világ összesen" a rendes partnerek fejezetösszege, nem a COMEXT
  WORLD összesen. EU + EU-n kívüli = világ, kontinensek összege =
  világ. A nyers Parquet a speciális kódokat csak a frissítés
  teljességvalidálásához (COMEXT WORLD) őrzi meg.
- **Eltérés a KSH-adatoktól (módszertan, nem hiba):** a speciális
  partnerkódok kizárása után 2026 Q3-ban a dashboard behozatala
  41,08 Mrd € (KSH: 41,34 Mrd €, −0,6%), kivitele 42,74 Mrd €
  (KSH: 42,67 Mrd €, +0,2%). A maradék eltérés fő okai: eltérő
  partnerfogalom (származás/feladás), ami egyes importpartnereknél
  nagy, fejezetszintű lefedettségi különbségek (pl. 30-as fejezet
  gyógyszer magasabb, 88-as alacsonyabb a COMEXT-ben), továbbá
  revíziós vintage-eltérések. Teljes egyezés csak KSH-forrással vagy
  a COMEXT-összesenek KSH-hoz skálázásával érhető el; utóbbit a
  dashboard nem teszi.
- Ha a felhasználó egy aggregátumot és annak egy tagországát is kiválasztja,
  a dashboard az **uniót** veszi, nem az összeget.
- Az időbontás (havi / negyedéves / éves) határozza meg a választható kezdő és
  záró időszakokat. Alapértelmezésben a legutóbbi időszak előző évi párjától
  indul a kijelölt tartomány. Az év/év KPI-változások az előző év azonos
  hónapjaiból számolódnak akkor is, ha azok kívül esnek a kijelölt tartományon.
- Ha a kijelölt záró negyedév vagy év nem teljes, az alkalmazás figyelmeztet,
  és az értéket csak a rendelkezésre álló hónapok alapján számolja.
- %-os nézetben a nevező mindig a dashboard-univerzum teljes forgalma (rendes partnerek világösszesene)
  az adott időszakban és forgalomban.

## Diagramok

Az első, Áttekintés oldal a teljes külkereskedelmi forgalmat mutatja, és nem követi a földrajzi vagy termékoldal szűrőit. A helyzetkép fixen a 10 legnagyobb partnert és az 5 legnagyobb termékkategóriát mutatja; a globális kategóriaszám-beállítás ezeket nem módosítja. A KPI-listák a legutóbbi kiválasztott hónap, negyedév vagy év értékeit mutatják, nem a teljes kiválasztott tartomány összegét.
Az intra-/extra-EU besorolás a `src/reference.py` jelenlegi `Európai Unió` és `EU-n kívüli országok` aggregátumait használja, nem a történeti tagságot.

Termékbontási taxonómia: a részletes HS2-kódok az alapértelmezett nézet; az áttekintő szint 26 kézzel kialakított HS-fejezetcsoportot tartalmaz. A kiválasztott szint közös beállításként érvényesül az oldalakon; a kategóriaszám-beállítás a földrajzi, termékbontási és összehasonlító diagramokra vonatkozik. A kategorizálási segédlet táblázata a HS2-kódokat, a példákat és a áttekintő besorolást mutatja. A csoportosítás a WCO Harmonizált Rendszer fejezeteire és fejezetcsoportjaira épül: https://www.wcoomd.org/en/topics/nomenclature/instrument-and-tools/hs-nomenclature-2022-edition/hs-nomenclature-2022-edition.aspx. A csoportok nevei és határai a dashboard számára készültek; minden részletes termékkód pontosan egy áttekintő csoportba tartozik.

Az Összehasonlítás oldalon két országot, országcsoportot vagy termékkategóriát lehet összehasonlítani; a legfrissebb időszak export-, import- és egyenleg-KPI-jai is megjelennek.

Halmozott oszlopdiagramok: a Viridis-paletta teljes színskálája a megjelenített kategóriák számához igazodik; a szegmensek nagyság szerint csökkenő sorrendben jelennek meg, az Egyéb kategória pedig mindig a rúd végén, szürkével (#9E9E9E). A Lekérdezés oldal az értékeket milliárd euróban (Mrd €), kerekítés nélkül mutatja és exportálja, függetlenül a globális Megjelenítés beállítástól.

## Helyi első letöltés

Lásd `LOCAL_FETCH.md` és `scripts/fetch_local.py` — először smoke test (1 hónap, 2 partner), majd teljes futás háttérben, checkpointtel újraindítható.
