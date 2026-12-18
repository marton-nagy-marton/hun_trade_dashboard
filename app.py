# -*- coding: utf-8 -*-
"""Magyar kulkereskedelem - vezeto dashboard. Minden felhasznaloi szoveg magyarul.
Forras: data/hungary_comext_monthly.parquet (COMEXT DS-045409, HU, HS2+TOTAL)
"""
import html
import io
import json
import os
import re
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.analysis import (  # noqa: E402
    apply_dashboard_universe,
    period_distribution,
    period_group_totals,
    previous_year_flow_totals,
    rank_color_map,
    selectable_aggregate_names,
)
from src.overview import prepare_overview_data  # noqa: E402
from src.product_taxonomy import (  # noqa: E402
    HS2_PRODUCT_EXAMPLES,
    TAXONOMY_LEVELS,
    product_categories,
    product_category_names,
    product_codes_for_categories,
    remap_product_categories,
)
from src.reference import AGGREGATES, COUNTRY_NAMES  # noqa: E402

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "hungary_comext_monthly.parquet")
VINTAGE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "vintage", "comext_monthly.json")

MEGJELENITESI_NEVEK = dict(COUNTRY_NAMES)

# Viridis paletta - 10 lepcsos mintavetelezett viridis (matplotlib)
# A legnagyobb szegmens kapja a legsoetebb arnyalatot, majd vilagosodik.
EGYEB_SZIN = "#9E9E9E"
EGYEB_NEV = "Egyéb"
BETUTIPUS = "Georgia, 'Times New Roman', Times, serif"


def viridis_szinek(n):
    """Return n colors evenly sampled across the full Viridis palette."""
    if n <= 0:
        return []
    pozicio = [0.0] if n == 1 else [i / (n - 1) for i in range(n)]
    szinek = []
    for s in sample_colorscale("Viridis", pozicio):
        r, g, b = (int(float(x)) for x in re.findall(r"[\d.]+", s)[:3])
        szinek.append(f"#{r:02X}{g:02X}{b:02X}")
    return szinek


# Match the 5-color Viridis palette while avoiding adjacent dark colors in time series.
OVERVIEW_VIRIDIS = viridis_szinek(10)
OVERVIEW_CHART_HEIGHT = 420
BREAKDOWN_VIRIDIS = viridis_szinek(10)


def szoveg_szin(hex_szin):
    """Fekete vagy feher felirat a hatter vilagossaga szerint."""
    r, g, b = (int(hex_szin[i:i + 2], 16) for i in (1, 3, 5))
    return "#1A1A1A" if 0.299 * r + 0.587 * g + 0.114 * b > 150 else "white"

st.set_page_config(page_title="Termék-külkereskedelem", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
    <style>
    html, body, .stApp, .stMarkdown, [data-testid="stSidebar"], input, textarea, button, label, p, li, td, th {font-family: Georgia, 'Times New Roman', Times, serif;}
    .focim, .alcim, .kpi-kartya, .lista-kartya, .szakasz-cim, .leiras, .abra-cim, .abra-legenda {font-family: Georgia, 'Times New Roman', Times, serif;}
    .abra-cim {font-size: 17px; font-weight: 700; color: #0B2C4A; margin: 6px 0 4px 0;}
    .abra-magyarazat {font-size: 12px; color: #5A6B7C; margin: 0 0 6px 0;}
    .abra-legenda {display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 0 0 8px 0; font-size: 13px; color: #1A1A1A;}
    .abra-legenda-elem {display: inline-flex; align-items: center; white-space: nowrap;}
    .abra-legenda-minta {width: 12px; height: 12px; border-radius: 2px; margin-right: 6px; display: inline-block;}
    .abra-legenda-vonal {width: 18px; height: 0; margin-right: 6px; display: inline-block; border-top: 3px solid;}
    .abra-legenda-apro {display: flex; flex-wrap: wrap; gap: 3px 8px; margin: 0 0 4px 0; font-size: 10px; color: #1A1A1A;}
    .abra-legenda-apro .abra-legenda-elem {flex: 0 0 calc(50% - 8px); min-width: 0; white-space: nowrap; overflow: hidden;}
    .abra-legenda-apro .abra-legenda-minta {flex: 0 0 12px;}
    .abra-legenda-nev {display: inline-block; min-width: 0; overflow: hidden; text-overflow: ellipsis; vertical-align: bottom;}
    .overview-chart-head {height: 140px; box-sizing: border-box;}
    .overview-chart-head .abra-cim {font-size: 12px; line-height: 1.1; margin: 0 0 3px 0;}
    .overview-chart-head .abra-magyarazat {font-size: 10px; line-height: 1.15; margin-bottom: 3px;}
    .overview-chart-head .abra-legenda,
    .overview-chart-head .abra-legenda-apro {margin-bottom: 0;}
    @media (min-width: 1600px) {.overview-chart-head {height: 118px;}}
    .sor-tavolsag {height: 18px;}
    .focim {font-size: 30px; font-weight: 800; color: #0B2C4A; margin-bottom: 0;}
    .alcim {font-size: 14px; color: #5A6B7C; margin-top: 4px; margin-bottom: 14px;}
    .kpi-kartya {background: #FFFFFF; border: 1px solid #E3E8EE; border-radius: 14px; padding: 16px 16px 12px 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.06);}
    .kpi-cim {font-size: 13px; color: #5A6B7C; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em;}
    .kpi-ertek {font-size: 26px; font-weight: 800; color: #0B2C4A; margin: 6px 0 2px 0;}
    .kpi-delta {font-size: 13px; font-weight: 600;}
    .kpi-delta-poz {color: #1B7A4D;}
    .kpi-delta-neg {color: #B42318;}
    .kpi-delta-null {color: #5A6B7C;}
    .kpi-al {font-size: 12px; color: #8A9BAE;}
    .kpi-kartya-compact {padding: 12px 10px 10px;}
    .kpi-kartya-compact .kpi-cim {font-size: 11px;}
    .kpi-kartya-compact .kpi-ertek {font-size: 20px;}
    .kpi-kartya-compact .kpi-delta {font-size: 11px;}
    .sidebar-data-note {font-size: 10px !important; color: #808080; margin: -8px 0 0 0;}
    .lista-kartya {background: #FFFFFF; border: 1px solid #E3E8EE; border-radius: 14px; padding: 14px 16px;}
    .lista-cim {font-size: 13px; font-weight: 700; color: #0B2C4A; margin-bottom: 8px;}
    .lista-sor {display: flex; justify-content: space-between; font-size: 13px; padding: 4px 0; border-bottom: 1px dashed #EEF1F4;}
    .lista-sor:last-child {border-bottom: none;}
    .lista-nev {color: #1A1A1A;}
    .lista-ertek {font-weight: 700; color: #0B2C4A; white-space: nowrap; margin-left: 12px;}
    .szakasz-cim {font-size: 18px; font-weight: 800; color: #0B2C4A; margin: 18px 0 6px 0;}
    .leiras {font-size: 13px; color: #5A6B7C; margin-bottom: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Formazas ----------
def fmt_szam(v):
    if pd.isna(v):
        return "—"
    s = f"{v:,.1f}".replace(",", " ").replace(".", ",")
    return s


def fmt_osztas(v):
    return f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def fmt_eur(v):
    """Magyar formatum: Mrd € / M €."""
    if pd.isna(v):
        return "—"
    av = abs(v)
    if av >= 1_000_000_000:
        return f"{fmt_szam(v / 1_000_000_000)} Mrd €"
    if av >= 1_000_000:
        return f"{fmt_szam(v / 1_000_000)} M €"
    if av >= 1_000:
        return f"{fmt_szam(v / 1_000)} E €"
    return f"{fmt_szam(v)} €"


def fmt_szazalek(v):
    if pd.isna(v):
        return "—"
    return f"{str(round(float(v), 1)).replace('.', ',')} %"


def fmt_delta_szazalek(v):
    if pd.isna(v):
        return "—"
    elojel = "+" if v >= 0 else ""
    return f"{elojel}{str(round(float(v), 1)).replace('.', ',')} %"


def abra_plotly(fig, key=None):
    """Render a Plotly chart with a transparent canvas to match the page theme."""
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, width="stretch", key=key, theme="streamlit")


def excel_fajl_adatok(dataframe):
    """Generate an Excel workbook only when its download is requested."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="Adatok")
    return buffer.getvalue()


def delta_osztaly(v):
    if pd.isna(v) or v == 0:
        return "kpi-delta-null"
    return "kpi-delta-poz" if v > 0 else "kpi-delta-neg"


def honapbol_idoszak(honap: str, bontas: str) -> str:
    ev = honap[:4]
    ho = int(honap[5:7])
    if bontas == "Havi":
        return honap
    if bontas == "Negyedéves":
        negy = (ho - 1) // 3 + 1
        return f"{ev}-Q{negy}"
    return ev


def elozo_evi_idoszak(időszak: str, bontas: str) -> str:
    if bontas == "Havi":
        ev = int(időszak[:4]) - 1
        return f"{ev:04d}-{időszak[5:7]}"
    if bontas == "Negyedéves":
        ev = int(időszak[:4]) - 1
        return f"{ev:04d}-{időszak[5:]}"
    return str(int(időszak) - 1)


def idoszak_cimke(időszak: str, bontas: str) -> str:
    if bontas == "Havi":
        honapok = ["jan.", "feb.", "már.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec."]
        return f"{időszak[:4]} {honapok[int(időszak[5:7]) - 1]}"
    if bontas == "Negyedéves":
        return f"{időszak[:4]} Q{időszak[-1]}"
    return f"{időszak}"


# ---------- Adatbetoltes ----------
@st.cache_resource(show_spinner=False)
def adat_betoltes():
    """Load the shared source frame; downstream code must treat it as immutable."""
    if not os.path.exists(DATA_PATH):
        return None, []
    df = pd.read_parquet(DATA_PATH, columns=["month", "partner", "product", "flow", "value_eur"])
    df["partner"] = df["partner"].astype(str)
    df["product"] = df["product"].astype(str)
    df["flow"] = df["flow"].astype(int)
    df["value_eur"] = pd.to_numeric(df["value_eur"], errors="coerce").fillna(0)
    # KSH-comparable universe: special (confidential/unspecified)
    # partner codes and non-KSH product codes ("00") are excluded
    # from every total, aggregate and ranking.  The raw parquet keeps
    # special partners only for update validation vs COMEXT WORLD.
    df = apply_dashboard_universe(df)
    # Never serve a month past the vintage record's latest complete
    # month: a partial (e.g. non-EU-only) month in the parquet must
    # not be presented as complete.
    try:
        with open(VINTAGE_PATH, encoding="utf-8") as fh:
            latest_complete = json.load(fh).get("latest_complete_month")
    except (OSError, ValueError):
        latest_complete = None
    if latest_complete:
        df = df[df["month"] <= latest_complete]
    honapok = sorted(df["month"].unique().tolist())
    return df, honapok


df, honapok = adat_betoltes()

st.markdown('<div class="focim">Hazai termék-külkereskedelem</div>', unsafe_allow_html=True)
st.markdown('<div class="alcim">Magyarország kivitele és behozatala (Eurostat-adatok alapján)</div>', unsafe_allow_html=True)

if df is None or len(honapok) == 0:
    st.error("Adatfájl nem található. Futtassa a scripts/fetch_full.py fájlt, vagy a bemutatóhoz a scripts/generate_demo.py fájlt.")
    st.stop()

PAGE_WIDGET_KEYS = (
    "geo_selected_partners",
    "product_page_selected_categories",
    "comparison_mode",
    "comparison_partner_a",
    "comparison_partner_b",
    "comparison_category_a",
    "comparison_category_b",
    "query_countries",
    "query_products",
    "query_flow",
)


def persist_page_widget_state():
    for key in PAGE_WIDGET_KEYS:
        if key in st.session_state:
            value = st.session_state[key]
            st.session_state[f"_saved_page_{key}"] = (
                value.copy() if isinstance(value, list) else value
            )


def saved_page_widget_value(key, default, options=None):
    value = st.session_state.get(f"_saved_page_{key}", default)
    if options is None:
        return value
    if isinstance(value, list):
        matching = [item for item in value if item in options]
        return default if value and not matching else matching
    return value if value in options else default


def update_time_periods_for_aggregation():
    previous_aggregation = st.session_state.get("_previous_time_aggregation")
    current_aggregation = st.session_state["time_aggregation"]
    if previous_aggregation == current_aggregation:
        return

    previous_periods = sorted(
        {honapbol_idoszak(month, previous_aggregation) for month in honapok}
    )
    previous_start = st.session_state.get(
        f"time_start_{previous_aggregation}",
        previous_periods[0],
    )
    if previous_start not in previous_periods:
        previous_start = previous_periods[0]
    previous_end_key = f"time_end_{previous_aggregation}_{previous_start}"
    previous_end_options = [
        period for period in previous_periods if period >= previous_start
    ]
    previous_end = st.session_state.get(
        previous_end_key,
        previous_end_options[-1],
    )
    if previous_end not in previous_end_options:
        previous_end = previous_end_options[-1]

    start_months = [
        month
        for month in honapok
        if honapbol_idoszak(month, previous_aggregation) == previous_start
    ]
    end_months = [
        month
        for month in honapok
        if honapbol_idoszak(month, previous_aggregation) == previous_end
    ]
    if not start_months or not end_months:
        st.session_state["_previous_time_aggregation"] = current_aggregation
        return

    new_start = honapbol_idoszak(start_months[0], current_aggregation)
    new_end = honapbol_idoszak(end_months[-1], current_aggregation)
    st.session_state[f"time_start_{current_aggregation}"] = new_start
    st.session_state[f"time_end_{current_aggregation}_{new_start}"] = new_end
    st.session_state["_previous_time_aggregation"] = current_aggregation


def update_product_selections_for_level():
    previous_level = st.session_state.get("_previous_product_level")
    current_level = st.session_state["product_level"]
    if previous_level == current_level:
        return
    if previous_level not in TAXONOMY_LEVELS:
        st.session_state["_previous_product_level"] = current_level
        return

    def remap_widget_selection(key, multiple):
        saved_key = f"_saved_page_{key}"
        selected = st.session_state.get(key, st.session_state.get(saved_key))
        if selected is None:
            return
        mapped = remap_product_categories(selected, previous_level, current_level)
        if not multiple:
            if not mapped:
                return
            mapped = mapped[0]
        st.session_state[key] = mapped
        st.session_state[saved_key] = (
            mapped.copy() if isinstance(mapped, list) else mapped
        )

    for key in ("product_page_selected_categories", "query_products"):
        remap_widget_selection(key, multiple=True)
    for key in ("comparison_category_a", "comparison_category_b"):
        remap_widget_selection(key, multiple=False)
    st.session_state["_previous_product_level"] = current_level


def period_data_from_master(
    master,
    period_mask,
    period_lookup,
    product_level,
    partner_codes=None,
    product_codes=None,
):
    """Build a filtered, uncached working frame without mutating the master."""
    selected_rows = period_mask & (master["product"] != "TOTAL")
    if partner_codes is not None:
        selected_rows &= master["partner"].isin(partner_codes)
    if product_codes is not None:
        selected_rows &= master["product"].isin(product_codes)
    period_data = master.loc[selected_rows].copy()
    period_data["idoszak"] = period_data["month"].map(period_lookup)
    categories = period_data["product"].map(product_category_names(product_level))
    period_data["termekkategoria"] = categories.fillna(period_data["product"])
    return period_data


# ---------- Oldalsav: globalis beallitasok ----------
with st.sidebar:
    st.markdown("### Oldal kiválasztása")
    oldal = st.radio(
        "Oldal",
        [
            "Áttekintés",
            "Földrajzi bontás",
            "Termékbontás",
            "Összehasonlítás",
            "Lekérdezés",
            "Termékkategorizálási segédlet",
        ],
        label_visibility="collapsed",
        help="Váltás az áttekintés, a földrajzi és termékbontás, az összehasonlítás, a lekérdezés és a termékkategorizálás információi között.",
        on_change=persist_page_widget_state,
    )
    st.markdown("---")
    st.markdown("### Beállítások")
    if "_previous_time_aggregation" not in st.session_state:
        st.session_state["_previous_time_aggregation"] = st.session_state.get(
            "time_aggregation",
            "Negyedéves",
        )
    bontas = st.radio(
        "Időbeli bontás",
        ["Havi", "Negyedéves", "Éves"],
        index=1,
        key="time_aggregation",
        on_change=update_time_periods_for_aggregation,
        help="A kezdő és záró időszak választható havi, negyedéves vagy éves bontását határozza meg.",
    )
    period_options = sorted({honapbol_idoszak(month, bontas) for month in honapok})
    latest_available_period = period_options[-1]
    previous_year_period = elozo_evi_idoszak(latest_available_period, bontas)
    default_start_period = (
        previous_year_period
        if previous_year_period in period_options
        else period_options[0]
    )
    start_period = st.selectbox(
        "Kezdő időszak",
        period_options,
        index=period_options.index(default_start_period),
        format_func=lambda period: idoszak_cimke(period, bontas),
        key=f"time_start_{bontas}",
        help="A kiválasztott időbontás szerinti első vizsgált hónap, negyedév vagy év.",
    )
    end_period_options = [
        period for period in period_options if period >= start_period
    ]
    end_period = st.selectbox(
        "Záró időszak",
        end_period_options,
        index=len(end_period_options) - 1,
        format_func=lambda period: idoszak_cimke(period, bontas),
        key=f"time_end_{bontas}_{start_period}",
        help="A kiválasztott időbontás szerinti utolsó vizsgált hónap, negyedév vagy év.",
    )
    if bontas != "Havi":
        expected_months = 3 if bontas == "Negyedéves" else 12
        current_period_months = [
            month for month in honapok
            if honapbol_idoszak(month, bontas) == end_period
        ]
        if len(current_period_months) < expected_months:
            st.warning(
                f"A kiválasztott záró időszak ({idoszak_cimke(end_period, bontas)}) "
                "nem teljes; az értékek csak a rendelkezésre álló hónapokat tartalmazzák. "
                "Az év/év változást ugyanezen hónapok előző évi értékeihez viszonyítjuk."
            )
    megjelenites = st.radio(
        "Megjelenítés",
        ["Euró (€)", "Adott időszaki összeg arányában (%)"],
        help="A földrajzi, termékbontási és összehasonlító diagramokon, valamint KPI-kon euróértéket vagy a teljes magyar kivitel/behozatal arányát mutatja. Az áttekintés euróban, a lekérdezési táblázat milliárd euróban marad.",
    )
    szazalekos = megjelenites == "Adott időszaki összeg arányában (%)"
    if "_previous_product_level" not in st.session_state:
        st.session_state["_previous_product_level"] = st.session_state.get(
            "product_level",
            "Részletes (HS2)",
        )
    product_level = st.selectbox(
        "Termékkategóriák szintje",
        TAXONOMY_LEVELS,
        index=1,
        key="product_level",
        on_change=update_product_selections_for_level,
        help="A kiválasztott termékkategorizálást minden oldalon alkalmazza. A részletes szint az eredeti HS2-fejezeteket, az áttekintő szint 26 aggregált fejezetcsoport mutat.",
    )
    n_kategoria = st.selectbox(
        "Megjelenített kategóriák száma",
        [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
        index=2,
        key="number_categories",
        help="A földrajzi, termékbontási és összehasonlító diagramokon megjelenített legnagyobb kategóriák száma. Az áttekintés rögzítetten 10 országot és 5 termékkategóriát mutat.",
    )
    st.markdown("---")
    st.caption(f"Elérhető időtartam: {honapok[0]} - {honapok[-1]}")
    st.caption("Forrás: Eurostat COMEXT*")
    st.markdown(
        '<p class="sidebar-data-note">*Eurostat COMEXT-adatok; a KSH által közölt adatoktól módszertani okokból eltérhetnek (partnerfogalom, fejezetszintű lefedettség, revíziók; a bizalmas partnerkódok és a KSH-adatokban nem szereplő termékkódok ki vannak zárva).</p>',
        unsafe_allow_html=True,
    )

# Szűrt időszakok hónapjai
valasztott_honapok = [
    month
    for month in honapok
    if start_period <= honapbol_idoszak(month, bontas) <= end_period
]
period_lookup = {
    month: honapbol_idoszak(month, bontas)
    for month in valasztott_honapok
}
period_mask = df["month"].isin(valasztott_honapok)
idoszakok = sorted(set(period_lookup.values()))
legfrissebb_idoszak = idoszakok[-1] if idoszakok else None

# Aggregate from one narrow temporary selection of the shared master frame.
vilag_adatok = df.loc[
    period_mask & (df["product"] != "TOTAL"),
    ["month", "flow", "value_eur"],
].copy()
vilag_adatok["idoszak"] = vilag_adatok["month"].map(period_lookup)
vilag_osszes = vilag_adatok.groupby(["idoszak", "flow"])["value_eur"].sum().to_dict()
del vilag_adatok


def vilag_ertek(idoszak, flow):
    return vilag_osszes.get((idoszak, flow), 0)


def vilag_idoszaki_osszeg(flow):
    return sum(vilag_ertek(idszak, flow) for idszak in idoszakok)


def osszesitett(df_szurt, csoportositas):
    """df_szurt: mar szurt partner/termek halmaz. Csoportosit idoszak x flow x csoport."""
    if df_szurt.empty:
        return pd.DataFrame(columns=["idoszak", "flow", "csoport", "value_eur"])
    g = df_szurt.groupby(["idoszak", "flow", csoportositas], as_index=False)["value_eur"].sum()
    return g.rename(columns={csoportositas: "csoport"})


def kpi_ertekek(df_szurt, df_yoy, yoy_mask=None):
    """Legfrissebb idoszak + elozo evi azonos idoszak osszesitve."""
    def osszeg(idoszak_lista, flow):
        m = df_szurt[
            df_szurt["month"].isin(idoszak_lista) & (df_szurt["flow"] == flow)
        ]["value_eur"].sum()
        return float(m)
    # Legfrissebb idoszak honapjai
    leg_honapok = [h for h in valasztott_honapok if honapbol_idoszak(h, bontas) == legfrissebb_idoszak]
    kiv = osszeg(leg_honapok, 2)
    beh = osszeg(leg_honapok, 1)
    egy = kiv - beh
    previous_year_totals = previous_year_flow_totals(
        df_yoy,
        leg_honapok,
        row_mask=yoy_mask,
    )
    kiv_e = previous_year_totals[2]
    beh_e = previous_year_totals[1]
    egy_e = kiv_e - beh_e
    def delta_sz(v, ve):
        if ve == 0 or pd.isna(ve):
            return None
        return (v - ve) / abs(ve) * 100
    return {
        "kivitel": kiv, "behozatal": beh, "egyenleg": egy,
        "kivitel_elozo": kiv_e, "behozatal_elozo": beh_e, "egyenleg_elozo": egy_e,
        "kivitel_delta": delta_sz(kiv, kiv_e),
        "behozatal_delta": delta_sz(beh, beh_e),
        "egyenleg_valtozas": egy - egy_e,
        "leg_honapok": leg_honapok,
    }


def kpi_kartya(
    cim,
    ertek,
    delta_szoveg,
    delta_ert,
    al_szoveg,
    szazalekos,
    vilag_nevezo=None,
    compact=False,
):
    if szazalekos and vilag_nevezo not in (None, 0):
        fo = fmt_szazalek(ertek / vilag_nevezo * 100)
    else:
        fo = fmt_eur(ertek)
    if delta_ert is None:
        delta_html = '<div class="kpi-delta kpi-delta-null">—</div>'
    else:
        delta_html = f'<div class="kpi-delta {delta_osztaly(delta_ert)}">{delta_szoveg}</div>'
    st.markdown(
        f'<div class="kpi-kartya{" kpi-kartya-compact" if compact else ""}"><div class="kpi-cim">{cim}</div><div class="kpi-ertek">{fo}</div>{delta_html}<div class="kpi-al">{al_szoveg}</div></div>',
        unsafe_allow_html=True,
    )


def top3_lista(cim, sorok, szazalekos, vilag_nevezo, period_label):
    # sorok: [(nev, ertek)]
    html_parts = [f'<div class="lista-kartya"><div class="lista-cim">{cim}</div>']
    for nev, ert in sorok:
        if szazalekos:
            ertek = fmt_szazalek(ert / vilag_nevezo * 100) if vilag_nevezo else "—"
        else:
            ertek = fmt_eur(ert)
        html_parts.append(f'<div class="lista-sor"><span class="lista-nev">{nev}</span><span class="lista-ertek">{ertek}</span></div>')
    if not sorok:
        html_parts.append('<div class="lista-sor"><span class="lista-nev">Nincs adat</span><span></span></div>')
    html_parts.append(
        f'<div class="kpi-al">{html.escape(period_label)}</div>'
    )
    html_parts.append("</div>")
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def halmozott_diagram(agg, cim, szazalekos, vilag_osszes_dict, x_cim, bontas="Havi"):
    """agg: idoszak, csoport, value_eur. Visszaad Plotly abra."""
    if agg.empty:
        fig = go.Figure()
        fig.add_annotation(text="Nincs adat", showarrow=False, x=0.5, y=0.5)
        return fig
    # Osszesites idoszakonkent
    agg = agg.copy()
    agg["idoszak_cimke"] = agg["idoszak"].apply(lambda x: idoszak_cimke(x, bontas))
    ossz = agg.groupby("idoszak")["value_eur"].sum().to_dict()
    rendezett_idoszakok = sorted(
        agg["idoszak"].unique().tolist(), reverse=True
    )
    idoszak_sorrend = [
        idoszak_cimke(period, bontas) for period in rendezett_idoszakok
    ]
    idoszak_kategoriak = [
        period_axis_value(period, bontas) for period in rendezett_idoszakok
    ]
    fig = go.Figure()
    # Csoportok sorrendje: osszesitett ertek szerint csokkeno,
    # az Egyeb mindig a rud vegen (jobb oldalon), fuggetlenul a meretetol.
    csoport_sorrend = agg.groupby("csoport")["value_eur"].sum().sort_values(
        ascending=False,
        kind="stable",
    ).index.tolist()
    if EGYEB_NEV in csoport_sorrend:
        csoport_sorrend = [
            group for group in csoport_sorrend if group != EGYEB_NEV
        ] + [EGYEB_NEV]
    palette = viridis_szinek(sum(group != EGYEB_NEV for group in csoport_sorrend))
    color_map = rank_color_map(csoport_sorrend, palette, EGYEB_NEV)
    for cs in csoport_sorrend:
        resz = agg[agg["csoport"] == cs].copy()
        resz = resz.set_index("idoszak").reindex(sorted(agg["idoszak"].unique().tolist())).reset_index()
        resz["idoszak_cimke"] = resz["idoszak"].apply(lambda x: idoszak_cimke(x, bontas))
        resz["value_eur"] = resz["value_eur"].fillna(0)
        vilag_ertekek = [
            vilag_osszes_dict.get(idsz, 0) for idsz in resz["idoszak"]
        ]
        if szazalekos:
            x_ertekek = [
                value / total * 100 if total else 0
                for value, total in zip(resz["value_eur"], vilag_ertekek)
            ]
        else:
            x_ertekek = resz["value_eur"].tolist()
        szazalekok = []
        for (_, sor), vilag_ertek in zip(resz.iterrows(), vilag_ertekek):
            o = ossz.get(sor["idoszak"], 0)
            if szazalekos:
                sz = sor["value_eur"] / vilag_ertek * 100 if vilag_ertek else 0
            else:
                sz = sor["value_eur"] / o * 100 if o else 0
            szazalekok.append(f"{fmt_osztas(sz)} %" if sz > 0 else "")
        fig.add_trace(
            go.Bar(
                y=[
                    period_axis_value(period, bontas)
                    for period in resz["idoszak"]
                ],
                x=x_ertekek,
                name=cs,
                orientation="h",
                marker_color=color_map[cs],
                customdata=resz["idoszak_cimke"].tolist(),
                text=szazalekok,
                textposition="inside",
                textfont=dict(color=szoveg_szin(color_map[cs]), size=11, family=BETUTIPUS),
                hovertemplate=(
                    f"Csoport: {cs}<br>Időszak: %{{customdata}}<br>"
                    + ("Világ összesen arányában: %{x:.1f} %" if szazalekos else "Érték: %{x:,.1f} €")
                    + "<extra></extra>"
                ),
                cliponaxis=False,
            )
        )
    # Osszesen feliratok a rudak vegen
    for idsz in sorted(agg["idoszak"].unique().tolist()):
        o = ossz.get(idsz, 0)
        idsz_cimke = idoszak_cimke(idsz, bontas)
        if szazalekos:
            v = vilag_osszes_dict.get(idsz, 0)
            felirat = fmt_szazalek(o / v * 100) if v else "—"
            xpos = (o / v * 100) if v else 0
        else:
            felirat = fmt_eur(o)
            xpos = o
        fig.add_annotation(
            x=xpos,
            y=period_axis_value(idsz, bontas),
            text=felirat,
            showarrow=False,
            xanchor="left",
            xshift=6,
            font=dict(size=12, color="#0B2C4A", family=BETUTIPUS),
        )
    idoszaki_osszegek = {}
    for trace in fig.data:
        for period_label, ertek in zip(trace.y, trace.x):
            idoszaki_osszegek[period_label] = idoszaki_osszegek.get(period_label, 0) + ertek
    max_x = max(idoszaki_osszegek.values(), default=0)
    if szazalekos:
        tickvals = [max_x * i / 5 for i in range(6)]
        ticktext = [f"{fmt_osztas(tick)} %" for tick in tickvals]
    else:
        egyseg = 1_000_000_000 if max_x >= 1_000_000_000 else 1_000_000
        prefix = "Mrd €" if egyseg == 1_000_000_000 else "M €"
        tickvals = [max_x * i / 5 for i in range(6)]
        ticktext = [
            f"{fmt_osztas(tick / egyseg)} {prefix}" for tick in tickvals
        ]
    fig.update_layout(
        barmode="stack",
        height=max(380, len(idoszak_sorrend) * 42 + 80),
        uniformtext_minsize=11,
        uniformtext_mode="hide",
        margin=dict(l=90, r=90, t=20, b=60),
        xaxis=dict(
            tickmode="array",
            tickvals=tickvals,
            ticktext=ticktext,
            range=[0, max_x * 1.2 if max_x else 1],
        ),
        showlegend=False,
        font=dict(family=BETUTIPUS, color="#1A1A1A"),
        hoverlabel=dict(font=dict(family=BETUTIPUS)),
        xaxis_title=x_cim,
        yaxis_title="Időszak",
        yaxis=period_axis_options(idoszak_kategoriak, idoszak_sorrend),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    fig.update_xaxes(gridcolor="#EEF1F4")
    fig.update_yaxes(gridcolor="#EEF1F4")
    return fig


def abra_megjelenit(fig, cim, szazalekos):
    """Cim + a savok sorrendjet kovető jelmagyarazat az abra folott (HTML, sosem takarja az abrat)."""
    magyarazat = (
        "A sávon belüli címkék az egyes kategóriák értékét mutatják az adott időszak "
        "összes sorának összegéhez képest; a sáv végén a kiválasztott "
        "kategóriák együttes aránya látható."
        if szazalekos
        else "A sávon belüli százalékok az adott időszak kiválasztott kategóriáinak "
        "összegéből való részesedést mutatják; a sáv végén ezek összege látható euróban."
    )
    elemek = "".join(
        f'<span class="abra-legenda-elem"><span class="abra-legenda-minta" style="background:{t.marker.color}"></span>{html.escape(t.name)}</span>'
        for t in fig.data
    )
    st.markdown(
        f'<div class="abra-cim">{html.escape(cim)}</div>'
        f'<div class="abra-magyarazat">{html.escape(magyarazat)}</div>'
        f'<div class="abra-legenda">{elemek}</div>',
        unsafe_allow_html=True,
    )
    abra_plotly(fig)


def top_n_atcsoportositas(agg, n):
    """agg: idoszak, flow, csoport, value. Flow-onkent kulon top N + Egyeb."""
    out_list = []
    for flow in [1, 2]:
        resz = agg[agg["flow"] == flow].copy()
        if resz.empty:
            continue
        ossz_csoport = resz.groupby("csoport")["value_eur"].sum().sort_values(ascending=False)
        megtart = ossz_csoport.head(n).index.tolist()
        resz["csoport2"] = resz["csoport"].apply(lambda c: c if c in megtart else EGYEB_NEV)
        resz = resz.groupby(["idoszak", "flow", "csoport2"], as_index=False)["value_eur"].sum()
        resz = resz.rename(columns={"csoport2": "csoport"})
        out_list.append(resz)
    if not out_list:
        return pd.DataFrame(columns=["idoszak", "flow", "csoport", "value_eur"])
    return pd.concat(out_list, ignore_index=True)


def overview_period_label(period, bontas):
    return idoszak_cimke(period, bontas)


def period_axis_value(period, bontas):
    label = idoszak_cimke(period, bontas)
    return f"year:{label}" if bontas == "Éves" else label


def period_axis_options(categories, labels):
    options = {
        "type": "category",
        "categoryorder": "array",
        "categoryarray": categories,
    }
    if categories != labels:
        options.update(tickmode="array", tickvals=categories, ticktext=labels)
    return options


def overview_eur_scale(values):
    maximum = max((abs(float(value)) for value in values), default=0)
    if maximum >= 1_000_000_000:
        return 1_000_000_000, "Mrd €"
    if maximum >= 1_000_000:
        return 1_000_000, "M €"
    if maximum >= 1_000:
        return 1_000, "E €"
    return 1, "€"


def overview_axis_ticks(values):
    scale, unit = overview_eur_scale(values)
    maximum = max((abs(float(value)) for value in values), default=0)
    limit = maximum * 1.15 if maximum else scale
    ticks = [limit * step / 3 for step in range(-3, 4)]
    labels = [fmt_osztas(tick / scale) for tick in ticks]
    return ticks, labels, [-limit, limit], unit


def overview_chart_header(fig, title, explanation):
    legend_items = []
    for trace in fig.data:
        if trace.showlegend is False:
            continue
        if trace.type == "scatter":
            color = trace.line.color or "#1A1A1A"
            swatch = f'<span class="abra-legenda-vonal" style="border-color:{html.escape(str(color), quote=True)}"></span>'
        else:
            color = trace.marker.color or "#1A1A1A"
            swatch = f'<span class="abra-legenda-minta" style="background:{html.escape(str(color), quote=True)}"></span>'
        legend_items.append(
            f'<span class="abra-legenda-elem">{swatch}{html.escape(trace.name)}</span>'
        )
    st.markdown(
        f'<div class="abra-cim">{html.escape(title)}</div>'
        f'<div class="abra-magyarazat">{html.escape(explanation)}</div>'
        f'<div class="abra-legenda">{"".join(legend_items)}</div></div>',
        unsafe_allow_html=True,
    )


def overview_ranked_bar_figure(items):
    labels = [label for label, _, _ in items]
    values = [value for _, value, _ in items]
    shares = [share for _, _, share in items]
    maximum = max(values, default=0)
    scale, unit = overview_eur_scale(values)
    colors = [
        EGYEB_SZIN if label == EGYEB_NEV else BREAKDOWN_VIRIDIS[0]
        for label in labels
    ]
    fig = go.Figure()
    if items:
        fig.add_trace(
            go.Bar(
                x=values,
                y=labels,
                orientation="h",
                marker_color=colors,
                text=[
                    f"{fmt_eur(value)} · {fmt_szazalek(share)}"
                    for value, share in zip(values, shares)
                ],
                textposition="outside",
                textfont=dict(family=BETUTIPUS, size=11, color="#1A1A1A"),
                customdata=shares,
                hovertemplate=(
                    "%{y}<br>Érték: %{x:,.0f} €"
                    "<br>Részesedés: %{customdata:.1f} %<extra></extra>"
                ),
                cliponaxis=False,
            )
        )
    else:
        fig.add_annotation(text="Nincs adat", showarrow=False, x=0.5, y=0.5)

    tick_limit = maximum if maximum else scale
    tick_values = [tick_limit * step / 4 for step in range(5)]
    fig.update_layout(
        height=max(OVERVIEW_CHART_HEIGHT, 175 + len(items) * 28),
        margin=dict(l=12, r=145, t=8, b=52),
        showlegend=False,
        font=dict(family=BETUTIPUS, color="#1A1A1A"),
        hoverlabel=dict(font=dict(family=BETUTIPUS)),
        xaxis=dict(
            title=f"Érték ({unit})",
            tickmode="array",
            tickvals=tick_values,
            ticktext=[fmt_osztas(value / scale) for value in tick_values],
            range=[0, maximum * 1.65 if maximum else 1],
            gridcolor="#EEF1F4",
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=labels,
            autorange="reversed",
            automargin=True,
        ),
    )
    return fig


def overview_ranked_bar_panel(data, period, flow, dimension, limit, title, key):
    if dimension == "partner":
        rankings = period_distribution(data, period, flow, "partner", limit)
        name_map = COUNTRY_NAMES
    else:
        latest_period_data = data.loc[data["idoszak"] == period].copy()
        latest_period_data["termekkategoria"] = (
            latest_period_data["product"]
            .map(product_category_names(product_level))
            .fillna(latest_period_data["product"])
        )
        rankings = period_distribution(
            latest_period_data,
            period,
            flow,
            "termekkategoria",
            limit,
        )
        name_map = {}
    items = [
        (name_map.get(code, code), value, share)
        for code, value, share in rankings
    ]
    category_type = "ország" if dimension == "partner" else "termékkategória"
    category_in_caption = "országokat" if dimension == "partner" else "termékkategóriákat"
    st.markdown(
        f'<div class="abra-cim">{html.escape(title)}</div>'
        f'<div class="abra-magyarazat">A legutóbbi időszak értékei és részesedése a teljes '
        f'forgalomból. Az „Egyéb” a további {html.escape(category_in_caption)} összesíti.</div>',
        unsafe_allow_html=True,
    )
    abra_plotly(overview_ranked_bar_figure(items), key=key)


def comparison_breakdown_panel(
    data, flow, group_column, limit, title, key, periods, bontas, szazalekos
):
    flow_data = data[data["flow"] == flow]
    agg = osszesitett(flow_data, group_column)
    agg = top_n_atcsoportositas(agg, limit)
    world_totals = {period: vilag_ertek(period, flow) for period in periods}
    x_title = (
        "A teljes magyar kivitel %-ában"
        if szazalekos and flow == 2
        else "A teljes magyar behozatal %-ában"
        if szazalekos
        else "Érték (euró)"
    )
    fig = halmozott_diagram(
        agg, title, szazalekos, world_totals, x_title, bontas
    )
    abra_megjelenit(fig, title, szazalekos)


def overview_trade_chart(data, periods, bontas):
    flow_totals = (
        data.groupby(["idoszak", "flow"])["value_eur"]
        .sum()
        .unstack("flow")
        .reindex(index=periods, columns=[1, 2], fill_value=0)
        .fillna(0)
    )
    imports = flow_totals[1].astype(float)
    exports = flow_totals[2].astype(float)
    balance = exports - imports
    labels = [overview_period_label(period, bontas) for period in periods]
    colors = [OVERVIEW_VIRIDIS[0], OVERVIEW_VIRIDIS[6], OVERVIEW_VIRIDIS[4]]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=labels,
            y=exports.tolist(),
            name="Kivitel",
            marker_color=colors[0],
            customdata=[fmt_eur(value) for value in exports],
            hovertemplate="Kivitel: %{customdata}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=labels,
            y=(-imports).tolist(),
            name="Behozatal",
            marker_color=colors[1],
            customdata=[fmt_eur(value) for value in imports],
            hovertemplate="Behozatal: %{customdata}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=balance.tolist(),
            name="Kereskedelmi egyenleg",
            mode="lines+markers",
            line=dict(color=colors[2], width=3),
            marker=dict(size=6),
            customdata=[fmt_eur(value) for value in balance],
            hovertemplate="Kereskedelmi egyenleg: %{customdata}<extra></extra>",
        ),
        secondary_y=True,
    )
    left_ticks, left_text, left_range, left_unit = overview_axis_ticks(
        list(exports) + list(-imports)
    )
    right_ticks, right_text, right_range, right_unit = overview_axis_ticks(balance)
    fig.update_layout(
        barmode="relative",
        height=OVERVIEW_CHART_HEIGHT,
        margin=dict(l=56, r=58, t=10, b=70),
        showlegend=False,
        font=dict(family=BETUTIPUS, color="#1A1A1A"),
        hoverlabel=dict(font=dict(family=BETUTIPUS)),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    fig.update_xaxes(
        tickangle=-45,
        automargin=True,
        gridcolor="#EEF1F4",
        **period_axis_options(labels, labels),
    )
    fig.update_yaxes(
        title_text=f"Forgalom ({left_unit})",
        tickmode="array",
        tickvals=left_ticks,
        ticktext=left_text,
        range=left_range,
        gridcolor="#EEF1F4",
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text=f"Egyenleg ({right_unit})",
        tickmode="array",
        tickvals=right_ticks,
        ticktext=right_text,
        range=right_range,
        showgrid=False,
        secondary_y=True,
    )
    return fig


def overview_balance_chart(data, periods, bontas):
    labels = [overview_period_label(period, bontas) for period in periods]
    colors = [OVERVIEW_VIRIDIS[0], OVERVIEW_VIRIDIS[6]]
    fig = go.Figure()
    balances = []
    for zone, color in zip(["EU-n belüli", "EU-n kívüli"], colors):
        flow_totals = (
            data[data["eu_zone"] == zone]
            .groupby(["idoszak", "flow"])["value_eur"]
            .sum()
            .unstack("flow")
            .reindex(index=periods, columns=[1, 2], fill_value=0)
            .fillna(0)
        )
        balance = flow_totals[2] - flow_totals[1]
        balances.extend(balance.tolist())
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=balance.tolist(),
                name=zone,
                mode="lines+markers",
                line=dict(color=color, width=3),
                marker=dict(size=6),
                customdata=[fmt_eur(value) for value in balance],
                hovertemplate="%{x}<br>%{fullData.name}: %{customdata}<extra></extra>",
            )
        )
    ticks, tick_text, axis_range, unit = overview_axis_ticks(balances)
    fig.update_layout(
        height=OVERVIEW_CHART_HEIGHT,
        margin=dict(l=56, r=18, t=10, b=70),
        showlegend=False,
        font=dict(family=BETUTIPUS, color="#1A1A1A"),
        hoverlabel=dict(font=dict(family=BETUTIPUS)),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    fig.update_xaxes(
        tickangle=-45,
        automargin=True,
        gridcolor="#EEF1F4",
        **period_axis_options(labels, labels),
    )
    fig.update_yaxes(
        title_text=f"Egyenleg ({unit})",
        tickmode="array",
        tickvals=ticks,
        ticktext=tick_text,
        range=axis_range,
        gridcolor="#EEF1F4",
        zeroline=True,
        zerolinecolor="#7A8793",
    )
    return fig


# ---------- FOLDRAJZI OLDAL ----------
if oldal == "Áttekintés":
    st.markdown('<div class="szakasz-cim">Áttekintés</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="leiras">A teljes magyar külkereskedelmi forgalom összefoglalója.</div>',
        unsafe_allow_html=True,
    )

    overview_data = prepare_overview_data(
        df,
        lambda month: honapbol_idoszak(month, bontas),
        row_mask=period_mask,
    )
    overview_kpi = kpi_ertekek(
        overview_data,
        df,
        yoy_mask=df["product"] != "TOTAL",
    )
    k1, k2, k3 = st.columns(3, gap="large")
    with k1:
        kpi_kartya(
            "Hazai kivitel",
            overview_kpi["kivitel"],
            f"{fmt_delta_szazalek(overview_kpi['kivitel_delta'])} az előző év azonos időszakához képest",
            overview_kpi["kivitel_delta"],
            idoszak_cimke(legfrissebb_idoszak, bontas),
            False,
        )
    with k2:
        kpi_kartya(
            "Hazai behozatal",
            overview_kpi["behozatal"],
            f"{fmt_delta_szazalek(overview_kpi['behozatal_delta'])} az előző év azonos időszakához képest",
            overview_kpi["behozatal_delta"],
            idoszak_cimke(legfrissebb_idoszak, bontas),
            False,
        )
    with k3:
        kpi_kartya(
            "Hazai kereskedelmi egyenleg",
            overview_kpi["egyenleg"],
            f"Változás: {fmt_eur(overview_kpi['egyenleg_valtozas'])} az előző év azonos időszakához képest",
            0 if overview_kpi["egyenleg_valtozas"] == 0 else (1 if overview_kpi["egyenleg_valtozas"] > 0 else -1),
            idoszak_cimke(legfrissebb_idoszak, bontas),
            False,
        )

    overview_periods = sorted(overview_data["idoszak"].unique().tolist())
    st.markdown('<div class="szakasz-cim">Helyzetkép</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="leiras">A legutóbbi időszak ({html.escape(idoszak_cimke(legfrissebb_idoszak, bontas))}) '
        'legnagyobb hazai export- és importpartnerei, valamint termékkategóriái.</div>',
        unsafe_allow_html=True,
    )
    export_partner_col, import_partner_col = st.columns(2, gap="large")
    with export_partner_col:
        overview_ranked_bar_panel(
            overview_data, legfrissebb_idoszak, 2, "partner", 10,
            "Magyarország legnagyobb 10 exportpartnere", "overview-export-partners",
        )
    with import_partner_col:
        overview_ranked_bar_panel(
            overview_data, legfrissebb_idoszak, 1, "partner", 10,
            "Magyarország legnagyobb 10 importpartnere", "overview-import-partners",
        )

    export_product_col, import_product_col = st.columns(2, gap="large")
    with export_product_col:
        overview_ranked_bar_panel(
            overview_data, legfrissebb_idoszak, 2, "product", 5,
            "Magyarország legnagyobb 5 export-termékkategóriája", "overview-export-products",
        )
    with import_product_col:
        overview_ranked_bar_panel(
            overview_data, legfrissebb_idoszak, 1, "product", 5,
            "Magyarország legnagyobb 5 import-termékkategóriája", "overview-import-products",
        )

    st.markdown('<div class="szakasz-cim">Idősorok</div>', unsafe_allow_html=True)
    st.markdown('<div class="sor-tavolsag"></div>', unsafe_allow_html=True)
    trade_col, balance_col = st.columns(2, gap="large")
    with trade_col:
        trade_fig = overview_trade_chart(overview_data, overview_periods, bontas)
        overview_chart_header(
            trade_fig,
            "Hazai kivitel, behozatal, egyenleg",
            "Oszlopok: kivitel (+), behozatal (−), bal tengely. Vonal: egyenleg, jobb tengely.",
        )
        abra_plotly(trade_fig, key="overview-trade")
    with balance_col:
        balance_fig = overview_balance_chart(overview_data, overview_periods, bontas)
        overview_chart_header(
            balance_fig,
            "Hazai kereskedelmi egyenleg - EU-n belül és kívül",
            "Vonalak: kivitel mínusz behozatal, EU-n belüli és kívüli országokkal számítva.",
        )
        abra_plotly(balance_fig, key="overview-eu-balance")

# ---------- FOLDRAJZI OLDAL ----------
elif oldal == "Földrajzi bontás":
    st.markdown('<div class="szakasz-cim">Földrajzi bontás: mit kereskedünk adott partnerekkel?</div>', unsafe_allow_html=True)
    st.markdown('<div class="leiras">Válassza ki, mely országokkal vagy országcsoportokkal kíván számolni. Az oldalon megjelenő adatok a hazai külkereskedelem értékeit mutatják a kiválasztott partnerekkel.</div>', unsafe_allow_html=True)

    aggregatum_nevek = selectable_aggregate_names()
    orszag_nevek = sorted([COUNTRY_NAMES[c] for c in COUNTRY_NAMES if c != "HU"], key=lambda x: x)
    nev_kod = {v: k for k, v in COUNTRY_NAMES.items()}
    valaszthato = aggregatum_nevek + orszag_nevek

    geo_selection = saved_page_widget_value(
        "geo_selected_partners", ["Világ összesen"], valaszthato
    )
    kivalasztott = st.multiselect(
        "Külkereskedelmi partnerek",
        valaszthato,
        default=geo_selection,
        key="geo_selected_partners",
        help="Válasszon egy vagy több országot vagy országcsoportot. Átfedő csoportok esetén az országok csak egyszer szerepelnek.",
    )

    # Unio kepzese
    partner_hal = set()
    for val in kivalasztott:
        if val in AGGREGATES:
            partner_hal.update(AGGREGATES[val])
        elif val in nev_kod:
            partner_hal.add(nev_kod[val])
    if not kivalasztott:
        st.warning("Válasszon legalább egy országot vagy országcsoportot.")
        st.stop()

    df_geo = period_data_from_master(
        df,
        period_mask,
        period_lookup,
        product_level,
        partner_codes=partner_hal,
    )
    df_geo["csoport"] = df_geo["termekkategoria"]
    kpi_yoy_mask = df["partner"].isin(partner_hal) & (df["product"] != "TOTAL")
    kpi = kpi_ertekek(df_geo, df, yoy_mask=kpi_yoy_mask)

    # KPI sor
    c1, c2, c3 = st.columns(3, gap="large")
    vilag_kiv = vilag_ertek(legfrissebb_idoszak, 2)
    vilag_beh = vilag_ertek(legfrissebb_idoszak, 1)
    # Egyenleg szazalekos nevezonek a vilag kivitel-behozatal kulonbseget vesszuk
    vilag_egy = vilag_kiv - vilag_beh
    with c1:
        kpi_kartya("Hazai kivitel", kpi["kivitel"], f"{fmt_delta_szazalek(kpi['kivitel_delta'])} az előző év azonos időszakához képest", kpi["kivitel_delta"], idoszak_cimke(legfrissebb_idoszak, bontas), szazalekos, vilag_kiv)
    with c2:
        kpi_kartya("Hazai behozatal", kpi["behozatal"], f"{fmt_delta_szazalek(kpi['behozatal_delta'])} az előző év azonos időszakához képest", kpi["behozatal_delta"], idoszak_cimke(legfrissebb_idoszak, bontas), szazalekos, vilag_beh)
    with c3:
        if szazalekos:
            # Egyenleg %-ban: nem ertelmezheto egyetlen nevezovel, ezert euroban mutatjuk a valtozast
            kpi_kartya("Hazai kereskedelmi egyenleg", kpi["egyenleg"], f"Változás: {fmt_eur(kpi['egyenleg_valtozas'])} az előző év azonos időszakához képest", 0 if kpi["egyenleg_valtozas"] == 0 else (1 if kpi["egyenleg_valtozas"] > 0 else -1), idoszak_cimke(legfrissebb_idoszak, bontas), False, None)
        else:
            kpi_kartya("Hazai kereskedelmi egyenleg", kpi["egyenleg"], f"Változás: {fmt_eur(kpi['egyenleg_valtozas'])} az előző év azonos időszakához képest", 0 if kpi["egyenleg_valtozas"] == 0 else (1 if kpi["egyenleg_valtozas"] > 0 else -1), idoszak_cimke(legfrissebb_idoszak, bontas), False, None)

    # Top 3 kategoriak
    top_kiv = period_group_totals(
        df_geo, legfrissebb_idoszak, 2, "csoport"
    ).head(3)
    top_beh = period_group_totals(
        df_geo, legfrissebb_idoszak, 1, "csoport"
    ).head(3)
    vilag_kiv_kivalasztott = vilag_ertek(legfrissebb_idoszak, 2)
    vilag_beh_kivalasztott = vilag_ertek(legfrissebb_idoszak, 1)
    st.markdown('<div class="sor-tavolsag"></div>', unsafe_allow_html=True)
    d1, d2 = st.columns(2, gap="large")
    with d1:
            top3_lista(
                "3 legnagyobb hazai exportkategória",
                list(top_kiv.items()),
                szazalekos,
                vilag_kiv_kivalasztott,
                idoszak_cimke(legfrissebb_idoszak, bontas),
            )
    with d2:
            top3_lista(
                "3 legnagyobb hazai importkategória",
                list(top_beh.items()),
                szazalekos,
                vilag_beh_kivalasztott,
                idoszak_cimke(legfrissebb_idoszak, bontas),
            )

    # Diagramok
    agg_geo = df_geo.groupby(["idoszak", "flow", "csoport"], as_index=False)["value_eur"].sum()
    agg_geo = top_n_atcsoportositas(agg_geo, n_kategoria)

    # Vilag osszes flow-onkent idoszakonkent a %-os nezethez
    vilag_flow = {}
    for idsz in idoszakok:
        vilag_flow[(idsz, 1)] = vilag_ertek(idsz, 1)
        vilag_flow[(idsz, 2)] = vilag_ertek(idsz, 2)

    st.markdown('<div class="sor-tavolsag"></div>', unsafe_allow_html=True)
    e1, e2 = st.columns(2, gap="large")
    with e1:
        agg_kiv = agg_geo[agg_geo["flow"] == 2].copy()
        vilag_dict_kiv = {k: vilag_flow[(k, 2)] for k in idoszakok}
        fig_kiv = halmozott_diagram(
            agg_kiv,
            "Hazai kivitel termékkategóriák szerint",
            szazalekos,
            vilag_dict_kiv,
            "A teljes magyar kivitel %-ában" if szazalekos else "Érték (euró)",
            bontas,
        )
        abra_megjelenit(fig_kiv, "Hazai kivitel termékkategóriák szerint", szazalekos)
    with e2:
        agg_beh = agg_geo[agg_geo["flow"] == 1].copy()
        vilag_dict_beh = {k: vilag_flow[(k, 1)] for k in idoszakok}
        fig_beh = halmozott_diagram(
            agg_beh,
            "Hazai behozatal termékkategóriák szerint",
            szazalekos,
            vilag_dict_beh,
            "A teljes magyar behozatal %-ában" if szazalekos else "Érték (euró)",
            bontas,
        )
        abra_megjelenit(fig_beh, "Hazai behozatal termékkategóriák szerint", szazalekos)

# ---------- TERMEK OLDAL ----------
elif oldal == "Termékbontás":
    st.markdown('<div class="szakasz-cim">Termékbontás: hol kereskedünk adott termékekkel?</div>', unsafe_allow_html=True)
    st.markdown('<div class="leiras">Válassza ki a vizsgálni kívánt termékkategóriákat. Az oldal a kiválasztott termékkategóriákra vonatkozóan jeleníti meg a hazai külkereskedelmi adatokat.</div>', unsafe_allow_html=True)

    product_options = product_categories(product_level)
    product_selection = saved_page_widget_value(
        "product_page_selected_categories", product_options, product_options
    )
    if "product_page_selected_categories" not in st.session_state:
        st.session_state["product_page_selected_categories"] = product_selection
    kivalasztott_termek = st.multiselect(
        "Termékkategóriák",
        product_options,
        key="product_page_selected_categories",
        help="Alapértelmezésben minden kategória ki van választva. A szint a bal oldali beállítások között módosítható.",
    )

    if not kivalasztott_termek:
        st.warning("Válasszon legalább egy termékkategóriát.")
        st.stop()

    termek_hal = product_codes_for_categories(product_level, kivalasztott_termek)
    df_term = period_data_from_master(
        df,
        period_mask,
        period_lookup,
        product_level,
        product_codes=termek_hal,
    )
    df_term["csoport"] = df_term["partner"].map(MEGJELENITESI_NEVEK).fillna(df_term["partner"])
    kpi_yoy_mask = df["product"].isin(termek_hal) & (df["product"] != "TOTAL")
    kpi = kpi_ertekek(df_term, df, yoy_mask=kpi_yoy_mask)

    c1, c2, c3 = st.columns(3, gap="large")
    vilag_kiv = vilag_ertek(legfrissebb_idoszak, 2)
    vilag_beh = vilag_ertek(legfrissebb_idoszak, 1)
    with c1:
        kpi_kartya("Hazai kivitel", kpi["kivitel"], f"{fmt_delta_szazalek(kpi['kivitel_delta'])} az előző év azonos időszakához képest", kpi["kivitel_delta"], idoszak_cimke(legfrissebb_idoszak, bontas), szazalekos, vilag_kiv)
    with c2:
        kpi_kartya("Hazai behozatal", kpi["behozatal"], f"{fmt_delta_szazalek(kpi['behozatal_delta'])} az előző év azonos időszakához képest", kpi["behozatal_delta"], idoszak_cimke(legfrissebb_idoszak, bontas), szazalekos, vilag_beh)
    with c3:
        kpi_kartya("Hazai kereskedelmi egyenleg", kpi["egyenleg"], f"Változás: {fmt_eur(kpi['egyenleg_valtozas'])} az előző év azonos időszakához képest", 0 if kpi["egyenleg_valtozas"] == 0 else (1 if kpi["egyenleg_valtozas"] > 0 else -1), idoszak_cimke(legfrissebb_idoszak, bontas), False, None)

    top_kiv_o = period_group_totals(
        df_term, legfrissebb_idoszak, 2, "csoport", exclude_specials=True
    ).head(3)
    top_beh_o = period_group_totals(
        df_term, legfrissebb_idoszak, 1, "csoport", exclude_specials=True
    ).head(3)
    vilag_kiv_kivalasztott = vilag_ertek(legfrissebb_idoszak, 2)
    vilag_beh_kivalasztott = vilag_ertek(legfrissebb_idoszak, 1)
    st.markdown('<div class="sor-tavolsag"></div>', unsafe_allow_html=True)
    d1, d2 = st.columns(2, gap="large")
    with d1:
        top3_lista(
            "3 legnagyobb hazai export-célország",
            list(top_kiv_o.items()),
            szazalekos,
            vilag_kiv_kivalasztott,
            idoszak_cimke(legfrissebb_idoszak, bontas),
        )
    with d2:
        top3_lista(
            "3 legnagyobb hazai import-forrásország",
            list(top_beh_o.items()),
            szazalekos,
            vilag_beh_kivalasztott,
            idoszak_cimke(legfrissebb_idoszak, bontas),
        )

    agg_term = df_term.groupby(["idoszak", "flow", "csoport"], as_index=False)["value_eur"].sum()
    agg_term = top_n_atcsoportositas(agg_term, n_kategoria)

    vilag_flow = {}
    for idsz in idoszakok:
        vilag_flow[(idsz, 1)] = vilag_ertek(idsz, 1)
        vilag_flow[(idsz, 2)] = vilag_ertek(idsz, 2)

    st.markdown('<div class="sor-tavolsag"></div>', unsafe_allow_html=True)
    e1, e2 = st.columns(2, gap="large")
    with e1:
        agg_kiv = agg_term[agg_term["flow"] == 2].copy()
        vilag_dict_kiv = {k: vilag_flow[(k, 2)] for k in idoszakok}
        fig_kiv = halmozott_diagram(
            agg_kiv,
            "Hazai kivitel országok szerint",
            szazalekos,
            vilag_dict_kiv,
            "A teljes magyar kivitel %-ában" if szazalekos else "Érték (euró)",
            bontas,
        )
        abra_megjelenit(fig_kiv, "Hazai kivitel országok szerint", szazalekos)
    with e2:
        agg_beh = agg_term[agg_term["flow"] == 1].copy()
        vilag_dict_beh = {k: vilag_flow[(k, 1)] for k in idoszakok}
        fig_beh = halmozott_diagram(
            agg_beh,
            "Hazai behozatal országok szerint",
            szazalekos,
            vilag_dict_beh,
            "A teljes magyar behozatal %-ában" if szazalekos else "Érték (euró)",
            bontas,
        )
        abra_megjelenit(fig_beh, "Hazai behozatal országok szerint", szazalekos)

elif oldal == "Összehasonlítás":
    st.markdown('<div class="szakasz-cim">Összehasonlítás</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="leiras">Két ország vagy termékkategória hazai export- és importösszetételének összehasonlítása.</div>',
        unsafe_allow_html=True,
    )
    comparison_modes = ["Országokat", "Termékkategóriákat"]
    compare_mode = st.radio(
        "Mit szeretne összehasonlítani?",
        comparison_modes,
        index=comparison_modes.index(
            saved_page_widget_value("comparison_mode", comparison_modes[0])
        ),
        horizontal=True,
        key="comparison_mode",
        on_change=persist_page_widget_state,
    )
    if compare_mode == "Országokat":
        partner_options = selectable_aggregate_names() + sorted(
            [COUNTRY_NAMES[code] for code in COUNTRY_NAMES if code != "HU"]
        )
        partner_code_by_name = {
            name: code for code, name in COUNTRY_NAMES.items() if code != "HU"
        }
        col_a, col_b = st.columns(2)
        partner_a_default = saved_page_widget_value(
            "comparison_partner_a", "Ausztria", partner_options
        )
        partner_b_default = saved_page_widget_value(
            "comparison_partner_b", "Németország", partner_options
        )
        with col_a:
            compare_a = st.selectbox(
                "Első ország",
                partner_options,
                index=partner_options.index(partner_a_default),
                key="comparison_partner_a",
            )
        with col_b:
            compare_b = st.selectbox(
                "Második ország",
                partner_options,
                index=partner_options.index(partner_b_default),
                key="comparison_partner_b",
            )
        group_column = "comparison_group"
    else:
        col_a, col_b = st.columns(2)
        comparison_categories = product_categories(product_level)
        category_a_default = saved_page_widget_value(
            "comparison_category_a",
            comparison_categories[0],
            comparison_categories,
        )
        category_b_default = saved_page_widget_value(
            "comparison_category_b",
            comparison_categories[1],
            comparison_categories,
        )
        if "comparison_category_a" not in st.session_state:
            st.session_state["comparison_category_a"] = category_a_default
        if "comparison_category_b" not in st.session_state:
            st.session_state["comparison_category_b"] = category_b_default
        with col_a:
            compare_a = st.selectbox(
                "Első termékkategória",
                comparison_categories,
                key="comparison_category_a",
            )
        with col_b:
            compare_b = st.selectbox(
                "Második termékkategória",
                comparison_categories,
                key="comparison_category_b",
            )
        partner_options = None
        partner_code_by_name = None
        group_column = "comparison_group"

    if compare_a == compare_b:
        st.warning("Válasszon két különböző elemet az összehasonlításhoz.")
        st.stop()

    if compare_mode == "Országokat":
        comparison_partners_a = (
            set(AGGREGATES[compare_a])
            if compare_a in AGGREGATES
            else {partner_code_by_name[compare_a]}
        )
        comparison_partners_b = (
            set(AGGREGATES[compare_b])
            if compare_b in AGGREGATES
            else {partner_code_by_name[compare_b]}
        )
        comparison_a_data = period_data_from_master(
            df,
            period_mask,
            period_lookup,
            product_level,
            partner_codes=comparison_partners_a,
        )
        comparison_b_data = period_data_from_master(
            df,
            period_mask,
            period_lookup,
            product_level,
            partner_codes=comparison_partners_b,
        )
        comparison_yoy_a_mask = (
            df["partner"].isin(comparison_partners_a) & (df["product"] != "TOTAL")
        )
        comparison_yoy_b_mask = (
            df["partner"].isin(comparison_partners_b) & (df["product"] != "TOTAL")
        )
        for comparison_data in (comparison_a_data, comparison_b_data):
            comparison_data["comparison_group"] = comparison_data[
                "termekkategoria"
            ]
    else:
        codes_a = product_codes_for_categories(product_level, [compare_a])
        codes_b = product_codes_for_categories(product_level, [compare_b])
        comparison_a_data = period_data_from_master(
            df,
            period_mask,
            period_lookup,
            product_level,
            product_codes=codes_a,
        )
        comparison_b_data = period_data_from_master(
            df,
            period_mask,
            period_lookup,
            product_level,
            product_codes=codes_b,
        )
        comparison_yoy_a_mask = (
            df["product"].isin(codes_a) & (df["product"] != "TOTAL")
        )
        comparison_yoy_b_mask = (
            df["product"].isin(codes_b) & (df["product"] != "TOTAL")
        )
        for comparison_data in (comparison_a_data, comparison_b_data):
            comparison_data["comparison_group"] = comparison_data["partner"].map(
                COUNTRY_NAMES
            ).fillna(comparison_data["partner"])

    comparison_kpis = (
        (
            compare_a,
            kpi_ertekek(comparison_a_data, df, yoy_mask=comparison_yoy_a_mask),
        ),
        (
            compare_b,
            kpi_ertekek(comparison_b_data, df, yoy_mask=comparison_yoy_b_mask),
        ),
    )
    comparison_kpi_cards = []
    for name, kpi in comparison_kpis:
        comparison_kpi_cards.extend(
            [
                (
                    f"Hazai kivitel ({name})",
                    kpi["kivitel"],
                    f"{fmt_delta_szazalek(kpi['kivitel_delta'])} év/év",
                    kpi["kivitel_delta"],
                    True,
                    vilag_ertek(legfrissebb_idoszak, 2),
                ),
                (
                    f"Hazai behozatal ({name})",
                    kpi["behozatal"],
                    f"{fmt_delta_szazalek(kpi['behozatal_delta'])} év/év",
                    kpi["behozatal_delta"],
                    True,
                    vilag_ertek(legfrissebb_idoszak, 1),
                ),
                (
                    f"Hazai egyenleg ({name})",
                    kpi["egyenleg"],
                    f"Változás: {fmt_eur(kpi['egyenleg_valtozas'])} év/év",
                    0
                    if kpi["egyenleg_valtozas"] == 0
                    else (1 if kpi["egyenleg_valtozas"] > 0 else -1),
                    False,
                    None,
                ),
            ]
        )
    st.markdown('<div class="szakasz-cim">Legutóbbi időszak mutatói</div>', unsafe_allow_html=True)
    comparison_kpi_columns = st.columns(6, gap="small")
    for column, (title, value, delta_text, delta_value, percentage, denominator) in zip(
        comparison_kpi_columns, comparison_kpi_cards
    ):
        with column:
            kpi_kartya(
                title,
                value,
                delta_text,
                delta_value,
                idoszak_cimke(legfrissebb_idoszak, bontas),
                szazalekos and percentage,
                denominator,
                compact=True,
            )

    st.markdown('<div class="szakasz-cim">Top kategóriák</div>', unsafe_allow_html=True)
    export_kpi_a, export_kpi_b = st.columns(2, gap="large")
    for column, comparison_data, name in (
        (export_kpi_a, comparison_a_data, compare_a),
        (export_kpi_b, comparison_b_data, compare_b),
    ):
        latest_export_totals = period_group_totals(
            comparison_data, legfrissebb_idoszak, 2, group_column
        )
        latest_export = latest_export_totals.head(3)
        with column:
            top3_lista(
                f"Top 3 termékkategória a(z) {name} felé irányuló hazai exportban" if compare_mode == "Országokat" else f"Top 3 célország a(z) {name.lower()} hazai exportjában",
                list(latest_export.items()),
                szazalekos,
                vilag_ertek(legfrissebb_idoszak, 2),
                idoszak_cimke(legfrissebb_idoszak, bontas),
            )

    st.markdown('<div class="sor-tavolsag"></div>', unsafe_allow_html=True)
    import_kpi_a, import_kpi_b = st.columns(2, gap="large")
    for column, comparison_data, name in (
        (import_kpi_a, comparison_a_data, compare_a),
        (import_kpi_b, comparison_b_data, compare_b),
    ):
        latest_import_totals = period_group_totals(
            comparison_data, legfrissebb_idoszak, 1, group_column
        )
        latest_import = latest_import_totals.head(3)
        with column:
            top3_lista(
                f"Top 3 termékkategória a(z) {name} felől jövő hazai importban" if compare_mode == "Országokat" else f"Top 3 forrásország a(z) {name.lower()} hazai importjában",
                list(latest_import.items()),
                szazalekos,
                vilag_ertek(legfrissebb_idoszak, 1),
                idoszak_cimke(legfrissebb_idoszak, bontas),
            )

    st.markdown('<div class="szakasz-cim">Kivitel</div>', unsafe_allow_html=True)
    export_a, export_b = st.columns(2, gap="large")
    with export_a:
        comparison_breakdown_panel(
            comparison_a_data, 2, group_column, n_kategoria,
            f"Hazai kivitel termékösszetétele {compare_a} felé" if compare_mode == "Országokat" else f"{compare_a[0].upper() + compare_a[1:].lower()} hazai kivitelének országösszetétele",
            "comparison-export-a",
            idoszakok, bontas, szazalekos,
        )
    with export_b:
        comparison_breakdown_panel(
            comparison_b_data, 2, group_column, n_kategoria,
            f"Hazai kivitel termékösszetétele {compare_b} felé" if compare_mode == "Országokat" else f"{compare_b[0].upper() + compare_b[1:].lower()} hazai kivitelének országösszetétele",
            "comparison-export-b",
            idoszakok, bontas, szazalekos,
        )

    st.markdown('<div class="szakasz-cim">Behozatal</div>', unsafe_allow_html=True)
    import_a, import_b = st.columns(2, gap="large")
    with import_a:
        comparison_breakdown_panel(
            comparison_a_data, 1, group_column, n_kategoria,
            f"Hazai behozatal termékösszetétele {compare_a} felől" if compare_mode == "Országokat" else f"{compare_a[0].upper() + compare_a[1:].lower()} hazai behozatalának országösszetétele",
            "comparison-import-a",
            idoszakok, bontas, szazalekos,
        )
    with import_b:
        comparison_breakdown_panel(
            comparison_b_data, 1, group_column, n_kategoria,
            f"Hazai behozatal termékösszetétele {compare_b} felől" if compare_mode == "Országokat" else f"{compare_b[0].upper() + compare_b[1:].lower()} hazai behozatalának országösszetétele",
            "comparison-import-b",
            idoszakok, bontas, szazalekos,
        )

# ---------- LEKERDEZES OLDAL ----------
elif oldal == "Lekérdezés":
    st.markdown('<div class="szakasz-cim">Részletes hazai külkereskedelmi adatok lekérdezése</div>', unsafe_allow_html=True)
    st.markdown('<div class="leiras">Válasszon országokat és termékkategóriákat. A termékkategóriák a bal oldali beállításokban kiválasztott szint szerint jelennek meg és összegeződnek. A táblázat Excel-fájlként is letölthető. Az értékek a hazai külkereskedelemre vonatkoznak.</div>', unsafe_allow_html=True)

    aggregatum_nevek = selectable_aggregate_names()
    orszag_nevek = sorted([COUNTRY_NAMES[c] for c in COUNTRY_NAMES if c != "HU"], key=lambda x: x)
    nev_kod = {v: k for k, v in COUNTRY_NAMES.items()}
    valaszthato_o = aggregatum_nevek + orszag_nevek
    termek_nevek = product_categories(product_level)
    termek_nev_kod = product_category_names(product_level)
    alap_termekek = list(
        dict.fromkeys(termek_nev_kod[code] for code in ("87", "85"))
    )
    query_product_selection = saved_page_widget_value(
        "query_products", alap_termekek, termek_nevek
    )
    query_country_selection = saved_page_widget_value(
        "query_countries",
        ["Németország", "Ausztria"],
        valaszthato_o,
    )
    query_flows = ["Kivitel", "Behozatal", "Egyenleg", "Kivitel és behozatal"]
    query_flow_selection = saved_page_widget_value(
        "query_flow", query_flows[0], query_flows
    )
    if "query_products" not in st.session_state:
        st.session_state["query_products"] = query_product_selection
    if "query_countries" not in st.session_state:
        st.session_state["query_countries"] = query_country_selection
    if "query_flow" not in st.session_state:
        st.session_state["query_flow"] = query_flow_selection

    col1, col2, col3 = st.columns(3)
    with col1:
        q_orszag = st.multiselect(
            "Országok és országcsoportok",
            valaszthato_o,
            key="query_countries",
            help="Válasszon egy vagy több országot vagy országcsoportot a lekérdezéshez. Átfedő csoportok esetén az országok csak egyszer szerepelnek.",
        )
    with col2:
        q_termek = st.multiselect(
            "Termékkategóriák",
            termek_nevek,
            key="query_products",
            help="Válasszon egy vagy több, a bal oldali kategorizálási szintnek megfelelő termékkategóriát; a táblázat ezek adatait összesíti.",
        )
    with col3:
        q_forgalom = st.selectbox(
            "Mutatott forgalom",
            query_flows,
            key="query_flow",
            help="Válassza ki, mely forgalmi értékek jelenjenek meg. Az egyenleg a kivitel és a behozatal különbsége.",
        )

    partner_hal = set()
    for val in q_orszag:
        if val in AGGREGATES:
            partner_hal.update(AGGREGATES[val])
        elif val in nev_kod:
            partner_hal.add(nev_kod[val])
    termek_hal = product_codes_for_categories(product_level, q_termek)

    if not partner_hal or not termek_hal:
        st.warning("Válasszon legalább egy országot és egy termékkategóriát.")
        st.stop()

    df_q = period_data_from_master(
        df,
        period_mask,
        period_lookup,
        product_level,
        partner_codes=partner_hal,
        product_codes=termek_hal,
    )
    # Pivot forgalom szerint
    piv = df_q.pivot_table(index=["idoszak", "partner", "termekkategoria"], columns="flow", values="value_eur", aggfunc="sum", fill_value=0).reset_index()
    for col in [1, 2]:
        if col not in piv.columns:
            piv[col] = 0
    piv["egyenleg"] = piv[2] - piv[1]

    period_labels = {
        period: idoszak_cimke(period, bontas)
        for period in idoszakok
    }
    query_rows = pd.DataFrame(
        {
            "Időszak": piv["idoszak"].map(period_labels),
            "Ország": piv["partner"].map(MEGJELENITESI_NEVEK).fillna(
                piv["partner"]
            ),
            "Termékkategória": piv["termekkategoria"],
        }
    )
    if q_forgalom == "Kivitel és behozatal":
        tablazat = pd.concat(
            [
                query_rows.assign(
                    Forgalom="Kivitel",
                    Érték=piv[2].to_numpy(),
                ),
                query_rows.assign(
                    Forgalom="Behozatal",
                    Érték=piv[1].to_numpy(),
                ),
            ],
            ignore_index=True,
        )
    else:
        value_column = {
            "Kivitel": 2,
            "Behozatal": 1,
            "Egyenleg": "egyenleg",
        }[q_forgalom]
        tablazat = query_rows.assign(
            Forgalom=q_forgalom,
            Érték=piv[value_column].to_numpy(),
        )
    if tablazat.empty:
        st.warning("Nincs adat a kiválasztott szűrőkre.")
        st.stop()

    # Lekérdezés oldal: mindig Mrd €-ban, a globális Megjelenítés beállítástól függetlenül.
    # A %-os megjelenítés csak a bontási és összehasonlító oldalakon alkalmazott.
    tablazat["Érték (Mrd €)"] = tablazat["Érték"] / 1_000_000_000
    tablazat = tablazat.drop(columns=["Érték"])
    st.markdown(f"Találatok száma: {len(tablazat)} sor")
    st.dataframe(tablazat, width='content', height=520)
    st.download_button(
        "Letöltés Excel fájlként",
        data=lambda: excel_fajl_adatok(tablazat),
        file_name="magyar_kulkereskedelem_lekerdezes.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        on_click="ignore",
        help="A fenti szűréseknek megfelelő táblázat letöltése Excel-fájlként. Az értékek milliárd euróban (Mrd €) szerepelnek, kerekítés nélkül.",
    )

else:
    st.markdown('<div class="szakasz-cim">Termékcsoportok kategorizálása</div>', unsafe_allow_html=True)
    middle_level_names = product_category_names("Áttekintő szint")
    detailed_names = product_category_names("Részletes (HS2)")
    codes = sorted(detailed_names, key=int)
    taxonomy_table = pd.DataFrame(
        [
            {
                "HS2-kód": code,
                "Részletes kategória": detailed_names[code],
                "Jellemző termékpéldák": HS2_PRODUCT_EXAMPLES[code],
                "Áttekintő kategória": middle_level_names.get(code, "—"),
            }
            for code in codes
        ]
    )
    st.markdown(
        f'<div class="leiras">A táblázat az alkalmazásban definiált teljes termékkategorizálást mutatja: '
        f'{len(product_categories("Áttekintő szint"))} áttekintő kategória és '
        f'{len(detailed_names)} részletes HS2-kód. A termékpéldák szemléltető jellegűek, nem teljes felsorolások.</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(
        taxonomy_table,
        width="stretch",
        hide_index=True,
        height=650,
    )
