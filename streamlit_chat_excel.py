import os
import re
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st
import plotly.express as px
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

ROOT_DIR = Path(__file__).resolve().parent
CSV_FILE = Path(os.getenv("CSV_FILE_PATH")) if os.getenv("CSV_FILE_PATH") else ROOT_DIR / "excel_output" / "MARTIN_30_Jun_2026_dataframe.csv"
ANALYTICS_FILE = ROOT_DIR / "analytics_usage.csv"

METRIC_GLOSSARY = {
    "EQ": "Eating Quality index: EQ estima la diferencia genética entre animales en relación con un sistema de producción que equilibra grandes mejoras en la calidad de la carne con modestos aumentos en el rendimiento de la carne magra.",
    "EQ Acc": "Precisión del índice EQ.",
    "LEQ": "Lambing Eating Quality index: LEQ estima la diferencia genética entre animales en un sistema de producción que equilibra grandes mejoras en la calidad de la carne con modestos aumentos en el rendimiento de carne magra, e incluye énfasis en el recuento de huevos de parásitos intestinales.",
    "LEQ Acc": "Precisión del índice LEQ.",
    "TCP": "Terminal Carcass Production: TCP estima la diferencia genética entre animales en comparación con un sistema de producción que equilibra un mayor rendimiento de carne magra con mejoras modestas en la calidad de consumo.",
    "TCP Acc": "Precisión del índice TCP.",
    "MCP": "Maternal Carcass Production index: MCP estima que la diferencia genética entre los animales frente a un sistema de producción que equilibra el mantenimiento del tamaño adulto con mejoras significativas en el crecimiento temprano y la reproducción, y la lana no es importante.",
    "MCP Acc": "Precisión del índice MCP.",
    "BWT": "Birth Weight: peso al nacer, se expresa en kilogramos (kg).",
    "BWT Acc": "Precisión del peso al nacer. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "PWT": "Post-weaning Weight: peso post-destete, se expresa en kilogramos (kg).",
    "PWT Acc": "Precisión del peso post-destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "WWT": "Weaning Weight: peso al destete, se expresa en kilogramos (kg).",
    "WWT Acc": "Precisión del peso al destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "PEMD": "Post-weaning Eye Muscle Depth: profundidad ojo de bife medida después del destete. Más alto indica mayor desarrollo muscular, se expresa en milímetros (mm).",
    "PEMD Acc": "Precisión de la profundidad ojo de bife post-destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "PFAT": "Post-weaning Fat Depth: grosor de grasa dorsal después del destete. Se usa para evaluar la composición de la canal, se expresa en milímetros (mm).",
    "PFAT Acc": "Precisión del grosor de grasa dorsal post-destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "IMF": "Intramuscular Fat: nivel de grasa intramuscular, relacionado con la calidad de la carne y la terneza, se expresa en porcentaje (%).",
    "IMF Acc": "Precisión del contenido de grasa intramuscular. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "SHEARF5":"Shear Force 5: medición de la fuerza de corte de la carne a 5 días. Valores más bajos indican carne más tierna, se expresa en newtons-metros (mN).",
    "SHEARF5 Acc": "Precisión de la fuerza de corte a 5 días. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "YSC": "Yearling Scrotal Circumference: circunferencia escrotal al año. Indica fertilidad potencial en machos, se expresa en centímetros (cm).",
    "YSC Acc": "Precisión de la circunferencia escrotal al año. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "PSC": "Post-weaning Scrotal Circumference: circunferencia escrotal post-destete. Relacionada con desarrollo reproductivo, se expresa en centímetros (cm).",
    "PSC Acc": "Precisión de la circunferencia escrotal post-destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "YWEC": "Yearling worm egg count: El recuento de huevos de parásitos en animales jóvenes describe la diferencia genética entre animales en cuanto al recuento de huevos de parásitos medido a la edad de un año. El YWEC se expresa como un porcentaje (%).",
    "YWEC Acc": "Precisión del valor del rasgo.",
    "PWEC": "Post weaning worm egg count: El recuento de huevos de parásitos después del destete, se expresa como un porcentaje (%).",
    "PWEC Acc": "Precisión del valor del rasgo.",
    "WWEC": "Weaning worm egg count: El recuento de huevos de parásitos al destete (WWEC, por sus siglas en inglés) describe la diferencia genética entre animales en cuanto al recuento de huevos de parásitos medido a la edad del destete. El WWEC se expresa como un porcentaje (%).",
    "WWEC Acc": "Precisión del valor del rasgo.",
    "YWT": "Yearling Weight: peso al año. Refleja crecimiento a largo plazo, se expresa en kilogramos (kg).",
    "YWT Acc": "Precisión del peso al año. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "WEMD": "Weaning Eye Muscle Depth: profundidad ojo de bife al destete. Indica desarrollo muscular temprano, se expresa en milímetros (mm).",
    "WEMD Acc": "Precisión de la profundidad muscular al destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "WFAT": "Weaning Fat Depth: espesor de grasa al destete. Refleja la cantidad de grasa temprana, se expresa en milímetros (mm).",
    "WFAT Acc": "Precisión del espesor de grasa al destete. Valores más altos indican mayor confianza en la estimación del rasgo.",
    "LMY": "Lean Meat Yield: rendimiento de carne magra. Valores más altos significan mayor proporción de carne magra, se expresa en porcentaje (%).",
    "LMY Acc": "Precisión del rendimiento de carne magra. Valores más altos indican mayor confianza en la estimación del rasgo.",
}

st.set_page_config(
    page_title="Chat IA de Productores",
    page_icon="🐑",
    layout="wide",
)


def load_data(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        st.error(f"No se encontró el archivo CSV: {csv_path}")
        st.stop()
    def normalize_and_number_columns(cols):
        # Remove trailing _0 suffixes and then ensure unique names
        cleaned = [re.sub(r"_0$", "", str(c)) for c in cols]
        seen = {}
        new_cols = []
        for col in cleaned:
            base = col
            if base not in seen:
                seen[base] = 0
                new_cols.append(base)
            else:
                # start numbering at 1 (user requested numbering from 1)
                seen[base] += 1
                new_name = f"{base}_{seen[base]}"
                while new_name in seen:
                    seen[base] += 1
                    new_name = f"{base}_{seen[base]}"
                seen[new_name] = 0
                new_cols.append(new_name)
        return new_cols

    df = pd.read_csv(csv_path)
    # Normalize column suffixes and make unique (Numbering starts at 1)
    df.columns = normalize_and_number_columns(df.columns)
    return df


def get_numeric_columns(df: pd.DataFrame) -> list[str]:
    return [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]


def top_n_by_metric(df: pd.DataFrame, metric: str, n: int) -> pd.DataFrame:
    if metric not in df.columns:
        return pd.DataFrame()
    return df.sort_values(by=metric, ascending=False).head(n)


def parse_simple_question(df: pd.DataFrame, query: str) -> str:
    query_lower = query.lower()
    numeric_cols = get_numeric_columns(df)
    # find metric candidates by fuzzy matching column names in query
    metric_matches = [col for col in numeric_cols if re.search(re.escape(col.lower()), query_lower)]
    # fallback: match ignoring non-alphanum characters and accents
    if not metric_matches:
        simplified = re.sub(r"[^a-z0-9]", "", query_lower)
        for col in numeric_cols:
            key = re.sub(r"[^a-z0-9]", "", col.lower())
            if key and key in simplified:
                metric_matches.append(col)

    # detect 'top N' pattern (flexible)
    m_top = re.search(r"top\s*-?\s*(\d+)", query_lower)
    if m_top:
        n = int(m_top.group(1))
        metric = metric_matches[0] if metric_matches else (numeric_cols[0] if numeric_cols else None)
        if metric is None:
            return "No pude identificar una métrica numérica para generar el TOP."
        top_df = top_n_by_metric(df, metric, n)
        animals = top_df[["Name", metric]].to_dict(orient="records")
        return f"TOP {n} por {metric}: {animals}"

    if "top 10" in query_lower or "top10" in query_lower:
        metric = metric_matches[0] if metric_matches else numeric_cols[0] if numeric_cols else None
        if metric is None:
            return "No pude identificar una métrica numérica para generar el TOP 10."
        top_df = top_n_by_metric(df, metric, 10)
        animals = top_df[["Name", metric]].to_dict(orient="records")
        return f"TOP 10 por {metric}: {animals}"

    if any(k in query_lower for k in ["mejor", "más alto", "mayor", "highest", "max"]):
        metric = metric_matches[0] if metric_matches else (numeric_cols[0] if numeric_cols else None)
        if metric is None:
            return "No pude identificar una métrica para calcular el mejor valor."
        best_row = df.loc[df[metric].idxmax()]
        return f"El mejor animal en {metric} es {best_row.get('Name', 'N/A')} con {metric}={best_row[metric]}."

    if any(k in query_lower for k in ["peor", "más bajo", "menor", "lowest", "min"]):
        metric = metric_matches[0] if metric_matches else (numeric_cols[0] if numeric_cols else None)
        if metric is None:
            return "No pude identificar una métrica para calcular el peor valor."
        worst_row = df.loc[df[metric].idxmin()]
        return f"El peor animal en {metric} es {worst_row.get('Name', 'N/A')} con {metric}={worst_row[metric]}."

    # threshold queries: e.g., 'EQ > 150' or 'EQ mayor que 150'
    thresh = re.search(r"([A-Za-z0-9 _]+)\s*(?:>|>=|mayor que|>=)\s*([-+]?[0-9]+\.?[0-9]*)", query_lower)
    if thresh:
        metric_text = thresh.group(1).strip()
        value = float(thresh.group(2))
        # find best matching metric
        cand = None
        for col in numeric_cols:
            if col.lower() in metric_text:
                cand = col
                break
        if not cand and metric_matches:
            cand = metric_matches[0]
        if not cand:
            return "No pude identificar la métrica para el filtro numérico."
        filtered = df[df[cand] > value]
        records = filtered[["Name", cand]].to_dict(orient="records")
        return f"Encontrados {len(records)} animales con {cand} > {value}: {records[:20]}"

    return (
        "No pude entender la pregunta con certeza. Prueba algo como: ´Qué animales están en el TOP 5 de EQ?´ "
        "o ´Qué animal tiene el mejor índice en TCP?´"
    )


def apply_filters_from_query(df: pd.DataFrame, query: str) -> tuple[pd.DataFrame, str]:
    """Detecta filtros en la consulta (productor, rango de fechas, filtros numéricos) y devuelve df filtrado y descripción."""
    q = query.lower()
    desc = []
    out = df

    # Filter by Name / productor
    m_name = re.search(r"(productor|productora|productores|name)[:\s]*([\w\-]+)", q)
    if m_name:
        name_val = m_name.group(2)
        out = out[out["Name"].astype(str).str.contains(name_val, case=False, na=False)]
        desc.append(f"Name contains '{name_val}'")

    # Date range detection: look for patterns YYYY-MM-DD or DD/MM/YYYY
    date_cols = [c for c in out.columns if "date" in c.lower()]
    date_col = None
    if date_cols:
        date_col = date_cols[0]
        try:
            out[date_col] = pd.to_datetime(out[date_col], dayfirst=True, errors="coerce")
        except Exception:
            pass

    m_range = re.search(r"(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\s*(?:a|-|to)\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})", query)
    if m_range and date_col is not None:
        def parse_dt(s):
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
                try:
                    return pd.to_datetime(s, format=fmt, dayfirst=True)
                except Exception:
                    continue
            return pd.to_datetime(s, dayfirst=True, errors="coerce")

        d1 = parse_dt(m_range.group(1))
        d2 = parse_dt(m_range.group(2))
        if pd.notna(d1) and pd.notna(d2):
            start, end = min(d1, d2), max(d1, d2)
            out = out[(out[date_col] >= start) & (out[date_col] <= end)]
            desc.append(f"{date_col} between {start.date()} and {end.date()}")

    # Combine basic numeric filters like 'EQ > 150' or 'TCP >= 100'
    num_filter = re.findall(r"([A-Za-z0-9 _]+?)\s*(>=|<=|>|<|=)\s*([-+]?[0-9]+\.?[0-9]*)", query)
    for col_text, op, val in num_filter:
        col_text = col_text.strip()
        # find best matching numeric column
        cand = None
        for col in get_numeric_columns(out):
            if col_text.lower() in col.lower():
                cand = col
                break
        if not cand:
            # try exact
            if col_text in out.columns:
                cand = col_text
        if cand:
            v = float(val)
            if op == ">":
                out = out[out[cand] > v]
            elif op == ">=":
                out = out[out[cand] >= v]
            elif op == "<":
                out = out[out[cand] < v]
            elif op == "<=":
                out = out[out[cand] <= v]
            else:
                out = out[out[cand] == v]
            desc.append(f"{cand} {op} {v}")

    if desc:
        return out, "; ".join(desc)
    return out, ""


def get_openai_api_key() -> str | None:
    if hasattr(st, "secrets"):
        try:
            secret_key = st.secrets.get("OPENAI_API_KEY") or st.secrets.get("OPEN_AI_KEY")
            if secret_key:
                return secret_key
        except Exception:
            pass
    return os.getenv("OPENAI_API_KEY") or os.getenv("OPEN_AI_KEY")


def ask_openai(prompt: str) -> str:
    openai_api_key = get_openai_api_key()
    if not OPENAI_AVAILABLE or not openai_api_key:
        return (
            "OpenAI no está disponible. Instala la librería `openai` y define la clave "
            "OPENAI_API_KEY o OPEN_AI_KEY en el entorno o en los secretos de Streamlit."
        )

    try:
        if hasattr(openai, "ChatCompletion") and hasattr(openai.ChatCompletion, "create"):
            openai.api_key = openai_api_key
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Eres un asistente que responde preguntas sobre un DataFrame usado en un entorno agrícola."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
            )
        else:
            client = openai.OpenAI(api_key=openai_api_key)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Eres un asistente que responde preguntas sobre un DataFrame usado en un entorno agrícola."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
            )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        return f"Error en OpenAI: {exc}"


def build_prompt(df: pd.DataFrame, query: str) -> str:
    sample = df.head(5).to_dict(orient="records")
    columns = ", ".join(df.columns.tolist())
    glossary = "\n".join([f"{k}: {v}" for k, v in METRIC_GLOSSARY.items()])
    return (
        f"Datos disponibles: columnas = [{columns}].\n"
        f"Primeras filas de ejemplo: {sample}.\n"
        f"Definiciones de métricas: {glossary}\n"
        f"Pregunta: {query}\n"
        "Responde de forma clara y directa, usando el nombre de las columnas y valores del DataFrame. Si la pregunta es sobre el significado de un índice, usa las definiciones entregadas."
    )


def explain_metric(metric: str) -> str:
    if metric in METRIC_GLOSSARY:
        return METRIC_GLOSSARY[metric]
    simplified = metric.upper().replace("_ACC", "").strip()
    if simplified in METRIC_GLOSSARY:
        return METRIC_GLOSSARY[simplified]
    return "No tengo una explicación específica para esa métrica, pero puedo buscarla si tienes otra duda."


def log_event(event_type: str, event_data: dict) -> None:
    """Registra eventos de uso en el archivo de analítica."""
    try:
        event_data["timestamp"] = datetime.now().isoformat()
        event_data["event_type"] = event_type
        
        # Leer eventos existentes o crear nuevo archivo
        if ANALYTICS_FILE.exists():
            df_events = pd.read_csv(ANALYTICS_FILE)
            df_events = pd.concat([df_events, pd.DataFrame([event_data])], ignore_index=True)
        else:
            df_events = pd.DataFrame([event_data])
        
        df_events.to_csv(ANALYTICS_FILE, index=False)
    except Exception as e:
        st.warning(f"Error registrando evento: {e}")


def get_analytics_summary() -> dict:
    """Obtiene un resumen de analítica de uso."""
    if not ANALYTICS_FILE.exists():
        return {
            "total_queries": 0,
            "top_metrics": [],
            "visualization_usage": {},
            "popular_questions": []
        }
    
    try:
        df_analytics = pd.read_csv(ANALYTICS_FILE)
        
        # Total de consultas
        total_queries = len(df_analytics[df_analytics["event_type"] == "query"])
        
        # Métricas más consultadas
        metric_events = df_analytics[df_analytics["event_type"] == "metric_view"]
        if not metric_events.empty:
            top_metrics = metric_events["metric"].value_counts().head(5).to_dict()
        else:
            top_metrics = {}
        
        # Visualizaciones más usadas
        viz_events = df_analytics[df_analytics["event_type"] == "visualization"]
        if not viz_events.empty:
            viz_usage = viz_events["chart_type"].value_counts().to_dict()
        else:
            viz_usage = {}
        
        # Preguntas populares (palabras clave)
        query_events = df_analytics[df_analytics["event_type"] == "query"]
        popular_questions = query_events["query"].value_counts().head(5).to_dict() if not query_events.empty else {}
        
        return {
            "total_queries": total_queries,
            "top_metrics": top_metrics,
            "visualization_usage": viz_usage,
            "popular_questions": popular_questions
        }
    except Exception as e:
        st.warning(f"Error leyendo analítica: {e}")
        return {
            "total_queries": 0,
            "top_metrics": [],
            "visualization_usage": {},
            "popular_questions": []
        }


def get_response(df: pd.DataFrame, query: str) -> str:
    # First, try to extract filters from the query and operate on filtered df
    filtered_df, filter_desc = apply_filters_from_query(df, query)

    # check if the user asked for metric definition
    metric_match = re.search(r"\b(explica|qué es|qué significa|significa|definición)\b.*?(EQ|LEQ|TCP|MCP|BWT|PWT|WWT|PEMD|PFAT|IMF|SHEARF5|YSC|PSC|YWEC|PWEC|WWEC|YWT|WEMD|WFAT|LMY|\w+_acc)\b", query, re.IGNORECASE)
    if metric_match:
        metric_key = metric_match.group(2).upper()
        return explain_metric(metric_key)

    # If OpenAI is available and a key is configured, use it with context including filters
    if OPENAI_AVAILABLE and get_openai_api_key():
        prompt = build_prompt(filtered_df, query) + (f"\nFiltros aplicados: {filter_desc}" if filter_desc else "")
        return ask_openai(prompt)

    # Fallback to local parser operating on filtered dataframe
    answer = parse_simple_question(filtered_df, query)
    if filter_desc:
        answer = f"(Filtros: {filter_desc})\n" + answer
    return answer


def format_chat_history(history: list[tuple[str, str]]) -> None:
    for role, text in history:
        if role == "user":
            st.markdown(f"**Productor:** {text}")
        else:
            st.markdown(f"**IA:** {text}")


def main() -> None:
    # Encabezado con logo y título
    col1, col2, col3 = st.columns([1, 3, 1])
    
    with col1:
        st.markdown("""
        <div style='text-align: center; font-size: 40px;'>
        🐑
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        # Chat IA para Productores
        **Datos de [Sheep Genetics Australia](https://www.sheepgenetics.org.au)** 🇦🇺
        """)
    
    with col3:
        st.image("Logo.PNG", width='stretch')
    
    st.markdown("---")
    
    st.write(
        "Interfaz web para consultar datos de animales y métricas. Selecciona columnas, pide TOP 5/10, "
        "o pregunta qué animal tiene el mejor índice en una métrica específica."
    )

    df = load_data(CSV_FILE)
    numeric_columns = get_numeric_columns(df)
    if not numeric_columns:
        st.error("No se encontraron columnas numéricas en el CSV. Revisa el archivo y elige un conjunto de datos con métricas numéricas.")
        st.stop()
    # Ensure defaults exist in the loaded dataframe
    preferred_defaults = ["Name", "EQ", "TCP", "MCP", "BWT", "PWT"]
    available_defaults = [c for c in preferred_defaults if c in df.columns]
    if not available_defaults:
        available_defaults = list(df.columns[:6])

    selected_columns = st.sidebar.multiselect(
        "Columnas a mostrar",
        options=df.columns.tolist(),
        default=available_defaults,
    )
    selected_metric = st.sidebar.selectbox(
        "Métrica numérica para TOP y búsqueda",
        options=numeric_columns,
        index=numeric_columns.index("EQ") if "EQ" in numeric_columns else 0,
        help=METRIC_GLOSSARY.get(numeric_columns[numeric_columns.index("EQ") if "EQ" in numeric_columns else 0], "Selecciona una métrica para ver su definición cuando pases el mouse por el icono de ayuda.")
    )
    # Log metric selection
    log_event("metric_view", {"metric": selected_metric})
    top_k = st.sidebar.radio("Número de animales TOP", [5, 10], index=0)

    selected_metric_help = METRIC_GLOSSARY.get(selected_metric, "No hay definición disponible para esta métrica.")

    st.sidebar.markdown(f"**Definición de {selected_metric}:**")
    st.sidebar.info(selected_metric_help)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Preguntas de ejemplo")
    if st.sidebar.button(f"TOP 5 por {selected_metric}"):
        st.session_state.query = f"Qué animales están en el TOP 5 de {selected_metric}?"
    if st.sidebar.button(f"TOP 10 por {selected_metric}"):
        st.session_state.query = f"Qué animales están en el TOP 10 de {selected_metric}?"
    if st.sidebar.button(f"Mejor índice en {selected_metric}"):
        st.session_state.query = f"Qué animal tiene el mejor índice en {selected_metric}?"

    st.sidebar.markdown("---")
    st.sidebar.markdown("`OPENAI_API_KEY` activado: " + ("sí" if os.getenv("OPENAI_API_KEY") or os.getenv("OPEN_AI_KEY") else "no"))

    # Estadísticas de uso
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Estadísticas de Uso")
    analytics = get_analytics_summary()
    st.sidebar.metric("Total de consultas", analytics["total_queries"])
    
    if analytics["top_metrics"]:
        st.sidebar.markdown("**Métricas más consultadas:**")
        for metric, count in list(analytics["top_metrics"].items())[:3]:
            st.sidebar.write(f"• {metric}: {count}")
    
    if analytics["visualization_usage"]:
        st.sidebar.markdown("**Visualizaciones más usadas:**")
        for viz, count in analytics["visualization_usage"].items():
            st.sidebar.write(f"• {viz}: {count}")
    
    # Descargar datos de analítica
    if ANALYTICS_FILE.exists():
        df_analytics = pd.read_csv(ANALYTICS_FILE)
        csv_analytics = df_analytics.to_csv(index=False).encode("utf-8")
        st.sidebar.download_button(
            "📥 Descargar analítica de uso",
            data=csv_analytics,
            file_name="analytics_usage.csv",
            mime="text/csv"
        )

    st.subheader("Vista de datos")
    # Allow the user to choose how many rows to display (default 15)
    max_rows = min(1000, len(df))
    rows_to_show = st.sidebar.slider("Filas a mostrar", min_value=5, max_value=max_rows, value=15, step=5)
    st.write(f"Mostrando {rows_to_show} filas (archivo total: {len(df)}).")
    st.dataframe(df[selected_columns].head(rows_to_show))

    st.subheader("Resultados rápidos")
    filtered = df
    top_table = top_n_by_metric(filtered, selected_metric, top_k)
    st.write(f"TOP {top_k} por {selected_metric} (después de filtros)")
    # Build columns to show without duplicates and preserving order
    cols_to_show = ["Name", selected_metric] + [col for col in selected_columns if col in top_table.columns and col != selected_metric and col != "Name"]
    seen = set()
    unique_cols = []
    for c in cols_to_show:
        if c not in seen:
            unique_cols.append(c)
            seen.add(c)

    # ensure all requested cols exist in top_table
    unique_cols = [c for c in unique_cols if c in top_table.columns]
    st.dataframe(top_table[unique_cols].reset_index(drop=True))

    # Download filtered subset
    st.markdown("---")
    st.subheader("Descargar subset filtrado")
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Descargar CSV del subset", data=csv_bytes, file_name="subset_filtrado.csv", mime="text/csv")

    # Visualizaciones
    st.markdown("---")
    st.subheader("Visualizaciones")
    
    # Seleccionar tipo de gráfico
    chart_type = st.selectbox(
        "Tipo de gráfico",
        ["Histograma", "Gráfico Radar", "Scatter Plot"],
        help="Elige qué tipo de visualización deseas"
    )
    # Log visualization selection
    log_event("visualization", {"chart_type": chart_type})
    
    if chart_type == "Histograma":
        plot_metric = st.selectbox("Métrica para graficar", options=numeric_columns, index=numeric_columns.index(selected_metric) if selected_metric in numeric_columns else 0)
        st.write("Histograma de", plot_metric)
        try:
            import altair as alt
            chart = alt.Chart(filtered).mark_bar().encode(
                alt.X(plot_metric, bin=True),
                y='count()'
            ).interactive()
            st.altair_chart(chart, use_container_width=True)
        except Exception:
            # fallback to pandas plotting
            st.write(filtered[plot_metric].hist(bins=30))
    
    elif chart_type == "Gráfico Radar":
        st.write("**Gráfico Radar** - Compara múltiples métricas para uno o varios animales")
        
        # Seleccionar animales para el radar
        animal_names = filtered["Name"].unique().tolist()
        selected_animals = st.multiselect(
            "Selecciona animales para comparar",
            options=animal_names,
            default=animal_names[:3] if len(animal_names) > 0 else [],
            max_selections=5,
            help="Máximo 5 animales para mejor visualización"
        )
        
        if selected_animals:
            # Log radar animals selection
            log_event("radar_animals", {"animals_count": len(selected_animals)})
            
            # Seleccionar métricas numéricas para el radar
            radar_metrics = st.multiselect(
                "Selecciona métricas para el radar",
                options=numeric_columns,
                default=numeric_columns[:5] if len(numeric_columns) >= 5 else numeric_columns,
                help="Elige entre 3 y 8 métricas para mejor visualización"
            )
            
            if radar_metrics:
                # Preparar datos para el radar
                radar_df = filtered[filtered["Name"].isin(selected_animals)][["Name"] + radar_metrics].copy()
                
                # Normalizar datos al rango 0-100 para mejor visualización en el radar
                radar_df_normalized = radar_df.copy()
                for metric in radar_metrics:
                    min_val = filtered[metric].min()
                    max_val = filtered[metric].max()
                    if max_val > min_val:
                        radar_df_normalized[metric] = ((radar_df[metric] - min_val) / (max_val - min_val)) * 100
                    else:
                        radar_df_normalized[metric] = 50
                
                # Transformar para formato de plotly
                radar_data = []
                for animal in selected_animals:
                    animal_data = radar_df_normalized[radar_df_normalized["Name"] == animal].iloc[0]
                    for metric in radar_metrics:
                        radar_data.append({
                            "Animal": animal,
                            "Métrica": metric,
                            "Valor": animal_data[metric]
                        })
                
                radar_plot_df = pd.DataFrame(radar_data)
                
                # Crear gráfico radar con plotly
                fig = px.line_polar(
                    radar_plot_df,
                    r="Valor",
                    theta="Métrica",
                    color="Animal",
                    line_close=True,
                    title="Comparativa de Métricas (valores normalizados 0-100)",
                    markers=True
                )
                fig.update_layout(
                    polar=dict(
                        radialaxis=dict(
                            visible=True,
                            range=[0, 100],
                            tickfont=dict(size=10),
                        ),
                    ),
                    font=dict(size=10),
                    height=600
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Mostrar tabla con valores originales para referencia
                st.write("**Valores originales:**")
                st.dataframe(radar_df[["Name"] + radar_metrics])
            else:
                st.warning("Selecciona al menos una métrica para el radar")
        else:
            st.warning("Selecciona al menos un animal para el radar")
    
    elif chart_type == "Scatter Plot":
        col1, col2 = st.columns(2)
        with col1:
            x_metric = st.selectbox("Métrica X", options=numeric_columns, index=0)
        with col2:
            y_metric = st.selectbox("Métrica Y", options=numeric_columns, index=min(1, len(numeric_columns)-1))
        
        st.write(f"Scatter Plot: {x_metric} vs {y_metric}")
        try:
            import altair as alt
            chart = alt.Chart(filtered).mark_circle(size=60).encode(
                x=x_metric,
                y=y_metric,
                tooltip=["Name", x_metric, y_metric]
            ).interactive()
            st.altair_chart(chart, use_container_width=True)
        except Exception:
            fig = px.scatter(filtered, x=x_metric, y=y_metric, hover_name="Name", hover_data=[x_metric, y_metric])
            st.plotly_chart(fig, use_container_width=True)


    st.subheader("Chat interactivo con IA")
    if "history" not in st.session_state:
        st.session_state.history = []
    if "query" not in st.session_state:
        st.session_state.query = ""

    query = st.text_input("Escribe tu pregunta", value=st.session_state.query)
    if st.button("Enviar pregunta") and query.strip():
        response = get_response(df, query)
        st.session_state.history.append(("user", query))
        st.session_state.history.append(("assistant", response))
        # Log query
        log_event("query", {"query": query, "response_length": len(response)})
        st.session_state.query = ""

    format_chat_history(st.session_state.history)

    st.markdown("---")
    st.write("Puedes preguntar por TOPs, mejores índices o información de animales específicos.")


if __name__ == "__main__":
    main()
