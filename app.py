from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import plotly.express as px
import streamlit as st


APP_DIR = Path(__file__).parent
PARQUET_FILE = APP_DIR / "Xunta_galicia_cpv_formalizado.parquet"
CSV_FILE = APP_DIR / "Xunta_galicia_cpv_formalizado.csv"
OFFICIAL_URL = (
    "https://transparencia.xunta.gal/tema/"
    "informacion-economica-orzamentaria-e-estatistica/contratacion-publica"
)
ALLOWED_LINK_HOSTS = {
    "www.contratosdegalicia.gal",
    "contratosdegalicia.gal",
    "transparencia.xunta.gal",
}


st.set_page_config(
    page_title="Xunta de Galicia | CPV Publicidad Formalizado",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def clean_text(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    return " ".join(text.replace("\u00a0", " ").split()).strip()


def get_text_series(df: pd.DataFrame, column: str) -> pd.Series:
    if column in df.columns:
        return df[column].fillna("").map(clean_text)
    return pd.Series("", index=df.index, dtype="string")


def parse_int_amount(value: object) -> int:
    text = clean_text(value).replace("€", "").replace("EUR", "").replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")

    try:
        return int(round(float(text)))
    except (TypeError, ValueError):
        digits = "".join(ch for ch in text if ch.isdigit() or ch == "-")
        return int(digits) if digits not in {"", "-"} else 0


def fmt_eur(value: float | int) -> str:
    return f"{int(round(float(value))):,}".replace(",", ".") + " EUR"


def safe_url(value: object) -> str:
    url = clean_text(value)
    try:
        parsed = urlparse(url)
    except ValueError:
        return ""
    if parsed.scheme not in {"http", "https"}:
        return ""
    if parsed.netloc.lower() not in ALLOWED_LINK_HOSTS:
        return ""
    return url


@st.cache_data(show_spinner="Cargando datos CPV formalizados...")
def load_data(parquet_path: Path, csv_path: Path) -> pd.DataFrame:
    if parquet_path.exists():
        df = pd.read_parquet(parquet_path)
    elif csv_path.exists():
        df = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str, low_memory=False)
    else:
        raise FileNotFoundError(
            f"No existe ningún archivo de datos en {parquet_path.name} o {csv_path.name}"
        )

    df = df.copy()
    df.columns = [clean_text(col) for col in df.columns]
    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].fillna("").map(clean_text)

    df["importe_num"] = get_text_series(df, "resolucion_importe_num").map(parse_int_amount)
    df["fecha_difusion_dt"] = pd.to_datetime(
        get_text_series(df, "resolucion_fecha_difusion"),
        dayfirst=True,
        errors="coerce",
    )
    df["fecha_cpg_dt"] = pd.to_datetime(
        get_text_series(df, "fecha_cpg"),
        dayfirst=True,
        errors="coerce",
    )
    df["anio"] = df["fecha_difusion_dt"].dt.year.fillna(df["fecha_cpg_dt"].dt.year).astype("Int64")
    df["anio_txt"] = df["anio"].astype(str).replace("<NA>", "Sin año")
    df["adjudicatario"] = get_text_series(df, "resolucion_adjudicatario").replace("", "Sin especificar")
    df["organismo"] = get_text_series(df, "organismo").replace("", "Sin especificar")
    df["url_segura"] = get_text_series(df, "url").map(safe_url)

    return df


try:
    df_raw = load_data(PARQUET_FILE, CSV_FILE)
except Exception as exc:
    st.error(f"Error al cargar datos: {exc}")
    st.stop()


st.title("Xunta de Galicia | Contratación CPV Publicidad (Formalizado)")
st.caption(
    "Dashboard de análisis sobre contratos formalizados del conjunto CPV de publicidad y marketing."
)

st.info(
    "Descargo legal: visualización informativa no oficial. "
    "Para descarga y validación jurídica debes usar la fuente oficial de la Xunta: "
    f"[Contratación pública - Xunta de Galicia]({OFFICIAL_URL})."
)

with st.sidebar:
    st.header("Filtros")

    years = sorted([int(x) for x in df_raw["anio"].dropna().unique().tolist()], reverse=True)
    sel_year = st.selectbox("Año", options=["Todos"] + [str(y) for y in years], index=0)

    orgs = sorted(df_raw["organismo"].dropna().unique().tolist())
    sel_org = st.selectbox("Organismo", options=["Todos"] + orgs, index=0)

    adj_options = sorted(df_raw["adjudicatario"].dropna().unique().tolist())
    sel_adj = st.multiselect("Lista de adjudicatarios", options=adj_options, default=[])

    adj_search = st.text_input("Buscar adjudicatario (texto)", value="").strip().lower()


df = df_raw.copy()
if sel_year != "Todos":
    df = df[df["anio_txt"] == sel_year]
if sel_org != "Todos":
    df = df[df["organismo"] == sel_org]
if sel_adj:
    df = df[df["adjudicatario"].isin(sel_adj)]
if adj_search:
    df = df[df["adjudicatario"].str.lower().str.contains(adj_search, na=False, regex=False)]


k1, k2, k3, k4 = st.columns(4)
k1.metric("Expedientes", f"{len(df):,}".replace(",", "."))
k2.metric("Importe total resolución", fmt_eur(df["importe_num"].sum()))
k3.metric("Órganos distintos", f"{df['organismo'].nunique():,}".replace(",", "."))
k4.metric("Adjudicatarios", f"{df['adjudicatario'].nunique():,}".replace(",", "."))

st.markdown("---")

left, right = st.columns([1.25, 1])

with left:
    st.subheader("Evolución anual de importe")
    evo = (
        df[df["anio_txt"] != "Sin año"]
        .groupby("anio_txt", as_index=False)["importe_num"]
        .sum()
        .sort_values("anio_txt")
    )
    if evo.empty:
        st.warning("No hay datos para gráfico anual con los filtros actuales.")
    else:
        evo["importe_txt"] = evo["importe_num"].map(fmt_eur)
        fig_evo = px.bar(
            evo,
            x="anio_txt",
            y="importe_num",
            text="importe_txt",
            color="importe_num",
            color_continuous_scale="Blues",
        )
        fig_evo.update_traces(textposition="outside", hovertemplate="%{x}<br>%{text}<extra></extra>")
        fig_evo.update_layout(
            xaxis_title="Año",
            yaxis_title="Importe (EUR)",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10),
            showlegend=False,
        )
        st.plotly_chart(fig_evo, use_container_width=True)

with right:
    st.subheader("Distribución por estado de resolución")
    dist = df.groupby("resolucion_estado", as_index=False).size().rename(columns={"size": "n"})
    if dist.empty:
        st.warning("No hay datos para estado de resolución.")
    else:
        fig_dist = px.pie(dist, values="n", names="resolucion_estado", hole=0.35)
        fig_dist.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10),
        )
        st.plotly_chart(fig_dist, use_container_width=True)

st.subheader("Top 15 organismos por importe de resolución")
top_org = df.groupby("organismo", as_index=False)["importe_num"].sum().nlargest(15, "importe_num")
if top_org.empty:
    st.warning("No hay datos para ranking de organismos.")
else:
    top_org["importe_txt"] = top_org["importe_num"].map(fmt_eur)
    fig_org = px.bar(
        top_org.sort_values("importe_num"),
        x="importe_num",
        y="organismo",
        orientation="h",
        text="importe_txt",
        color="importe_num",
        color_continuous_scale="Teal",
    )
    fig_org.update_traces(textposition="outside", hovertemplate="%{y}<br>%{text}<extra></extra>")
    fig_org.update_layout(
        xaxis_title="Importe (EUR)",
        yaxis_title="",
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False,
    )
    st.plotly_chart(fig_org, use_container_width=True)

st.subheader("Detalle de contratos filtrados")
detail_columns = {
    "id": "ID",
    "fecha_cpg": "Fecha CPG",
    "resolucion_fecha_difusion": "Fecha resolución",
    "organismo": "Organismo",
    "objeto": "Objeto",
    "resolucion_adjudicatario": "Adjudicatario",
    "resolucion_adjudicatario_nif": "NIF",
    "importe_eur": "Importe",
    "url_segura": "URL oficial",
}
detail_df = df.copy()
detail_df["importe_eur"] = detail_df["importe_num"].map(fmt_eur)
detail_df = detail_df[[col for col in detail_columns if col in detail_df.columns]].rename(
    columns=detail_columns
)

st.dataframe(
    detail_df,
    use_container_width=True,
    height=420,
    hide_index=True,
    column_config={
        "Importe": st.column_config.TextColumn(
            "Importe",
            help="Importe formalizado de la resolución en formato 1.234.567 EUR.",
        ),
        "URL oficial": st.column_config.LinkColumn(
            "URL oficial",
            help="Abre el expediente en la fuente oficial.",
            display_text="Abrir expediente",
        ),
    },
)

st.markdown("---")
st.markdown(
    "Aviso legal de descarga: esta app no sustituye a la fuente administrativa oficial. "
    "Cualquier uso jurídico o fiscalizador debe validarse con la publicación oficial de la Xunta de Galicia."
)
st.markdown(f"Fuente oficial: [Xunta de Galicia - Contratación Pública]({OFFICIAL_URL})")

csv_download = df.drop(columns=["fecha_difusion_dt", "fecha_cpg_dt"], errors="ignore").to_csv(
    index=False,
    encoding="utf-8-sig",
).encode("utf-8-sig")
st.sidebar.download_button(
    "Descargar datos filtrados (CSV)",
    data=csv_download,
    file_name="xunta_galicia_cpv_formalizado_filtrado.csv",
    mime="text/csv",
)
