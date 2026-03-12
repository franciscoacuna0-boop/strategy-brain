"""Motor de chat simulado con keyword matching.

Reemplaza un LLM real con pattern matching determinista contra los datos
de kpi_data.json. Cada "handler" sabe responder sobre un tema específico
(NPS, P&L, eCommerce, Key Results, etc.) y devuelve Markdown formateado.

Arquitectura:
    process_query(text)
        └── Analiza keywords en el texto
        └── Rutea al handler correspondiente
        └── El handler busca en kpi_data.json
        └── Devuelve respuesta en Markdown

En FASE 3 del PLAN.md, este módulo se reemplazará por Pydantic AI + LLM
vía Element LLM Gateway, manteniendo la misma interfaz process_query().
"""
import json
from pathlib import Path

# --------------------------------------------------------------------------- #
# Cache global de datos (se carga una sola vez, lazy)
# --------------------------------------------------------------------------- #
_DATA: dict | None = None


def _load_data() -> dict:
    """Carga kpi_data.json en memoria (singleton lazy).

    Usa una variable global para evitar leer el archivo en cada consulta.
    En producción esto sería un cache con TTL contra BigQuery.
    """
    global _DATA
    if _DATA is None:
        path = Path(__file__).parent / "kpi_data.json"
        _DATA = json.loads(path.read_text(encoding="utf-8"))
    return _DATA


# --------------------------------------------------------------------------- #
# Formateadores
# --------------------------------------------------------------------------- #
def _fmt_pct(val) -> str:
    """Formatea un valor como porcentaje.

    - Si el valor es < 1, asume que es decimal (0.07 → 7.0%)
    - Si el valor es >= 1, asume que ya es porcentaje (21.6 → 21.6%)
    - Si es None, devuelve 'Sin dato'
    """
    if val is None:
        return "Sin dato"
    if isinstance(val, (int, float)):
        if abs(val) < 1:
            return f"{val * 100:.1f}%"
        return f"{val:.1f}%"
    return str(val)


def _fmt_money(val) -> str:
    """Formatea valores monetarios en USD con sufijo B/M/K.

    - > 1B → 'USD 8.57B'
    - > 1M → 'USD 611.3M'
    - Menor → 'USD 1,234'
    """
    if val is None:
        return "Sin dato"
    if isinstance(val, (int, float)):
        if val > 1_000_000_000:
            return f"USD {val / 1_000_000_000:.2f}B"
        if val > 1_000_000:
            return f"USD {val / 1_000_000:.1f}M"
        return f"USD {val:,.0f}"
    return str(val)


# --------------------------------------------------------------------------- #
# Detectores de contexto
# --------------------------------------------------------------------------- #
def _match_period(text: str) -> str | None:
    """Detecta qué mes o período fiscal se menciona en la pregunta.

    Busca nombres de meses en español y códigos de año fiscal.
    Devuelve el nombre canónico (con mayúscula) o None si no encuentra.
    """
    text_lower = text.lower()
    months = {
        "enero": "Enero", "febrero": "Febrero", "marzo": "Marzo",
        "abril": "Abril", "mayo": "Mayo", "junio": "Junio",
        "julio": "Julio", "agosto": "Agosto", "septiembre": "Septiembre",
        "octubre": "Octubre", "noviembre": "Noviembre", "diciembre": "Diciembre",
        "fy27": "FY27", "fy26": "FY26",
    }
    for key, val in months.items():
        if key in text_lower:
            return val
    return None


def _search_kpis(text: str) -> list[dict]:
    """Búsqueda fuzzy de KPIs por nombre.

    Busca coincidencias parciales en los nombres de KPIs y Key Results.
    Solo compara palabras de más de 3 caracteres para evitar falsos positivos.
    """
    data = _load_data()
    text_lower = text.lower()
    results = []

    # Buscar en KPIs operacionales
    for kpi in data["qbr"]["kpis"]:
        if kpi["kpi"] and kpi["kpi"].lower() in text_lower:
            results.append({"source": "KPI", **kpi})
        elif any(
            word in text_lower
            for word in (kpi.get("kpi") or "").lower().split()
            if len(word) > 3
        ):
            results.append({"source": "KPI", **kpi})

    # Buscar en Key Results
    for kr in data["key_results"]:
        kr_name = (kr.get("key_result") or "").lower()
        if any(word in text_lower for word in kr_name.split() if len(word) > 3):
            results.append({"source": "KR", **kr})

    return results


# --------------------------------------------------------------------------- #
# Handlers por tema
# --------------------------------------------------------------------------- #
def _handle_nps(text: str) -> str:
    """Responde consultas sobre NPS (Net Promoter Score).

    Si se especifica un período, devuelve el detalle de ese mes.
    Si no, devuelve la tabla completa de NPS disponible.
    """
    data = _load_data()
    period = _match_period(text)
    mkt = data["qbr"]["marketing"]

    if period:
        for row in mkt:
            if period.lower() in (row.get("periodo") or "").lower():
                return "\n".join([
                    f"\U0001f4ca **NPS \u2014 {row['periodo']}**", "",
                    "| Indicador | Valor |", "|-----------|-------|",
                    f"| NPS Gap vs Jumbo (L\u00edder) | {row.get('NPS_Gap_Jumbo', 'N/A')} pts |",
                    f"| NPS Gap vs MeLi (CATEX) | {row.get('NPS_Gap_Meli', 'N/A')} pts |",
                    f"| NPS Trans. B&M | {row.get('NPS_Trans_BM', 'N/A')} |",
                    f"| vs Plan B&M | {row.get('vs_Plan_BM', 'N/A')} |",
                    f"| NPS Trans. eComm | {row.get('NPS_Trans_Ecomm', 'N/A')} |",
                    f"| vs Plan eComm | {row.get('vs_Plan_Ecomm', 'N/A')} |",
                ])

    # Sin período específico: mostrar tabla resumen
    lines = [
        "\U0001f4ca **NPS \u2014 Resumen disponible**", "",
        "| Per\u00edodo | Gap Jumbo | Gap MeLi | Trans B&M | Trans eComm |",
        "|---------|-----------|----------|-----------|-------------|",
    ]
    for row in mkt:
        p = row.get("periodo", "")
        lines.append(
            f"| {p} | {row.get('NPS_Gap_Jumbo', '')} "
            f"| {row.get('NPS_Gap_Meli', '')} "
            f"| {row.get('NPS_Trans_BM', '')} "
            f"| {row.get('NPS_Trans_Ecomm', '')} |"
        )
    return "\n".join(lines)


def _handle_pl(text: str) -> str:
    """Responde consultas sobre P&L (estado de resultados).

    Muestra GMV, Sales, SG&A, Gross Profit y Operating Income.
    Si se especifica un mes, muestra el detalle de ese período.
    Si no, muestra la tendencia mensual completa.
    """
    data = _load_data()
    period = _match_period(text)
    pl = data["qbr"]["pl"]

    if period:
        for row in pl:
            if period.lower() in (row.get("periodo") or "").lower():
                return "\n".join([
                    f"\U0001f4b0 **P&L \u2014 {row['periodo']}**", "",
                    "| M\u00e9trica | Valor | vs LY |", "|---------|-------|-------|",
                    f"| Total GMV | {_fmt_money(row.get('Total_GMV'))} | {_fmt_pct(row.get('vsLY_GMV'))} |",
                    f"| Sales | {_fmt_money(row.get('Sales'))} | {_fmt_pct(row.get('vsLY_Sales'))} |",
                    f"| SG&A | {_fmt_pct(row.get('SGA_pct'))} | {row.get('vsLY_SGA', 'N/A')} bps |",
                    f"| Gross Profit | {_fmt_pct(row.get('GP_pct'))} | {row.get('vsLY_GP', 'N/A')} bps |",
                    f"| Op. Income | {_fmt_pct(row.get('OpInc_pct'))} | {_fmt_pct(row.get('vsLY_OpInc'))} |",
                ])

    # Tendencia completa
    lines = [
        "\U0001f4b0 **P&L \u2014 Tendencia Mensual**", "",
        "| Mes | GMV | Sales | GP% | OpInc% |",
        "|-----|-----|-------|-----|--------|",
    ]
    for row in pl:
        lines.append(
            f"| {row['periodo']} | {_fmt_money(row.get('Total_GMV'))} "
            f"| {_fmt_money(row.get('Sales'))} "
            f"| {_fmt_pct(row.get('GP_pct'))} "
            f"| {_fmt_pct(row.get('OpInc_pct'))} |"
        )
    return "\n".join(lines)


def _handle_ecomm(text: str) -> str:
    """Responde consultas sobre E-Commerce.

    Devuelve el scorecard eCommerce de Enero FY27 con vs LY y vs Plan.
    """
    data = _load_data()
    ecomm = data["qbr"]["scorecard_ecomm"]
    lines = [
        "\U0001f6d2 **Scorecard E-Commerce \u2014 Enero FY27**", "",
        "| KPI | Valor | vs LY | vs Plan |",
        "|-----|-------|-------|---------|"]
    for row in ecomm:
        lines.append(
            f"| {row['kpi']} | {_fmt_pct(row.get('Enero'))} "
            f"| {row.get('vs_LY', 'N/A')} | {row.get('vs_Plan', 'N/A')} |"
        )
    return "\n".join(lines)


def _handle_key_results(text: str) -> str:
    """Responde consultas sobre Key Results.

    Filtra por pilar estratégico si se menciona en la pregunta
    (ej: 'KRs de price', 'KRs de food').
    """
    data = _load_data()
    text_lower = text.lower()
    krs = data["key_results"]

    # Detectar filtro por pilar estratégico
    pilar_filter = None
    for pilar_key in ["wios", "win in omni", "omni", "price", "food", "ecomm", "e-comm"]:
        if pilar_key in text_lower:
            pilar_filter = pilar_key
            break

    filtered = krs
    if pilar_filter:
        filtered = [
            kr for kr in krs
            if pilar_filter in (kr.get("pilar") or "").lower()
            or pilar_filter in (kr.get("objetivo") or "").lower()
            or pilar_filter in (kr.get("key_result") or "").lower()
        ]

    if not filtered:
        filtered = krs[:15]  # Fallback: primeros 15

    lines = [
        "\U0001f3af **Key Results**", "",
        "| Pilar | KR | FY26 | Ene FY27 | Feb FY27 |",
        "|-------|-----|------|----------|----------|",
    ]
    for kr in filtered[:20]:
        lines.append(
            f"| {kr.get('pilar', '')} | {(kr.get('key_result') or '')[:35]} "
            f"| {kr.get('FY26_Real', '')} "
            f"| {kr.get('Enero_FY27', '')} "
            f"| {kr.get('Febrero_FY27', '')} |"
        )
    return "\n".join(lines)


def _handle_resumen(_text: str) -> str:
    """Genera un resumen ejecutivo automático.

    Combina datos de P&L y Marketing para crear un overview con:
    - Métricas financieras clave
    - Indicadores de experiencia del cliente
    - Alertas automáticas (rojo/amarillo) basadas en umbrales
    - Highlights positivos (verde)
    """
    data = _load_data()
    pl_ene = next((r for r in data["qbr"]["pl"] if r["periodo"] == "Enero"), {})
    pl_feb = next((r for r in data["qbr"]["pl"] if r["periodo"] == "Febrero"), {})
    mkt_ene = next(
        (r for r in data["qbr"]["marketing"] if "Enero" in (r.get("periodo") or "")), {}
    )

    lines = [
        "\U0001f4cb **Resumen Ejecutivo \u2014 Strategy Execution FY27**", "",
        "### Financiero",
        f"- **GMV Enero**: {_fmt_money(pl_ene.get('Total_GMV'))} (vs LY: {_fmt_pct(pl_ene.get('vsLY_GMV'))})",
        f"- **GMV Febrero**: {_fmt_money(pl_feb.get('Total_GMV'))} (vs LY: {_fmt_pct(pl_feb.get('vsLY_GMV'))})",
        f"- **Op. Income Enero**: {_fmt_pct(pl_ene.get('OpInc_pct'))}",
        f"- **Gross Profit Enero**: {_fmt_pct(pl_ene.get('GP_pct'))}",
        "", "### Experiencia del Cliente",
        f"- **NPS Gap vs Jumbo**: {mkt_ene.get('NPS_Gap_Jumbo', 'N/A')} pts",
        f"- **NPS Gap vs MeLi**: {mkt_ene.get('NPS_Gap_Meli', 'N/A')} pts",
        f"- **NPS Trans. B&M**: {mkt_ene.get('NPS_Trans_BM', 'N/A')}",
        "", "### Alertas",
    ]

    # Alertas automáticas basadas en reglas de negocio
    if pl_ene.get("vsLY_OpInc") and pl_ene["vsLY_OpInc"] < 0:
        lines.append(f"- \U0001f534 Op. Income Enero bajo vs LY ({_fmt_pct(pl_ene['vsLY_OpInc'])})")
    if (
        mkt_ene.get("NPS_Gap_Meli")
        and isinstance(mkt_ene["NPS_Gap_Meli"], (int, float))
        and mkt_ene["NPS_Gap_Meli"] < -10
    ):
        lines.append(f"- \U0001f534 Brecha NPS vs MeLi significativa: {mkt_ene['NPS_Gap_Meli']} pts")
    if (
        mkt_ene.get("vs_Plan_BM")
        and isinstance(mkt_ene["vs_Plan_BM"], (int, float))
        and mkt_ene["vs_Plan_BM"] < 0
    ):
        lines.append(f"- \U0001f7e1 NPS B&M bajo plan: {mkt_ene['vs_Plan_BM']} pts")

    lines.append("")
    lines.append("### Highlights")
    if pl_ene.get("vsLY_GMV") and pl_ene["vsLY_GMV"] > 0.05:
        lines.append(f"- \U0001f7e2 GMV crece {_fmt_pct(pl_ene['vsLY_GMV'])} vs LY")
    if pl_ene.get("vsLY_Sales") and pl_ene["vsLY_Sales"] > 0.05:
        lines.append(f"- \U0001f7e2 Sales crece {_fmt_pct(pl_ene['vsLY_Sales'])} vs LY")

    return "\n".join(lines)


def _handle_responsable(text: str) -> str:
    """Busca KPIs por nombre de responsable.

    Busca en Key Results y KPIs operacionales por coincidencia
    parcial con el nombre de la persona.
    """
    data = _load_data()
    text_lower = text.lower()
    # Palabras a ignorar al buscar responsable
    stop_words = {"quien", "responsable", "cargo", "qui\u00e9n", "esta", "cual"}
    results = []

    for kr in data["key_results"]:
        resp = (kr.get("responsable") or "").lower()
        if any(
            word in resp
            for word in text_lower.split()
            if len(word) > 3 and word not in stop_words
        ):
            results.append(kr)

    for kpi in data["qbr"]["kpis"]:
        resp = (kpi.get("responsable") or "").lower()
        if any(
            word in resp
            for word in text_lower.split()
            if len(word) > 3 and word not in stop_words
        ):
            results.append(kpi)

    if not results:
        return (
            "\U0001f937 No encontr\u00e9 KPIs asociados a esa persona. "
            "Prueba con: Camilo, Cristian, Jaime, Matias, Briggitte."
        )

    lines = ["\U0001f464 **KPIs por responsable**", ""]
    for r in results[:10]:
        name = r.get("key_result") or r.get("kpi") or ""
        resp = r.get("responsable") or ""
        lines.append(f"- **{name}** \u2192 {resp}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Router principal
# --------------------------------------------------------------------------- #
# Mapeo de keywords a handlers. Se eval\u00faan en orden de prioridad.
_ROUTES: list[tuple[list[str], callable]] = [
    (["nps", "jumbo", "meli", "promoter"], _handle_nps),
    (["p&l", "pl ", "gmv", "sales", "venta", "ingreso", "revenue",
      "margen", "gross", "sg&a", "opinc", "profit"], _handle_pl),
    (["ecomm", "e-comm", "marketplace", "digital", "online", "ogm"], _handle_ecomm),
    (["key result", "kr", "scorecard", "pilar", "wios", "price", "food"], _handle_key_results),
    (["resumen", "ejecutivo", "summary", "overview", "general", "todo", "dashboard"], _handle_resumen),
    (["quien", "qui\u00e9n", "responsable", "due\u00f1o", "owner"], _handle_responsable),
]


def process_query(text: str) -> str:
    """Punto de entrada del chat. Rutea la pregunta al handler correcto.

    Flujo:
    1. Busca keywords en el texto para determinar el tema
    2. Si encuentra match, delega al handler espec\u00edfico
    3. Si no, intenta b\u00fasqueda fuzzy por nombre de KPI
    4. Si nada funciona, devuelve sugerencias de ejemplo

    Args:
        text: Pregunta del usuario en lenguaje natural.

    Returns:
        Respuesta formateada en Markdown.
    """
    text_lower = text.lower().strip()

    if not text_lower:
        return "\U0001f436 \u00a1Preguntame algo! Ejemplo: \u00bfCu\u00e1nto dio el NPS en enero?"

    # Evaluar cada ruta en orden de prioridad
    for keywords, handler in _ROUTES:
        if any(w in text_lower for w in keywords):
            return handler(text)

    # Fallback: b\u00fasqueda por nombre de KPI
    results = _search_kpis(text)
    if results:
        lines = [f"\U0001f50d Encontr\u00e9 {len(results)} resultado(s):"]
        for r in results[:5]:
            name = r.get("key_result") or r.get("kpi") or "N/A"
            val_ene = r.get("Enero") or r.get("Enero_FY27") or "N/A"
            lines.append(f"- **{name}**: Enero = {val_ene}")
        return "\n".join(lines)

    # Nada funcion\u00f3: mostrar ayuda
    return (
        "\U0001f914 No entend\u00ed bien tu pregunta. Prueba con:\n"
        "- *\u00bfCu\u00e1nto dio el NPS en enero?*\n"
        "- *Dame el P&L de febrero*\n"
        "- *\u00bfC\u00f3mo va el ecommerce?*\n"
        "- *Resumen ejecutivo*\n"
        "- *Key results de price*\n"
        "- *\u00bfQui\u00e9n es responsable de OSA?*"
    )
