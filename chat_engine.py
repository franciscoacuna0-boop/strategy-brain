"""Simulated AI chat engine using keyword matching against KPI data.

No LLM dependency — pure pattern matching with smart responses.
"""
import json
import re
from pathlib import Path

_DATA: dict | None = None


def _load_data() -> dict:
    global _DATA
    if _DATA is None:
        path = Path(__file__).parent / "kpi_data.json"
        _DATA = json.loads(path.read_text(encoding="utf-8"))
    return _DATA


def _fmt_pct(val) -> str:
    if val is None:
        return "Sin dato"
    if isinstance(val, (int, float)):
        if abs(val) < 1:
            return f"{val * 100:.1f}%"
        return f"{val:.1f}%"
    return str(val)


def _fmt_money(val) -> str:
    if val is None:
        return "Sin dato"
    if isinstance(val, (int, float)):
        if val > 1_000_000_000:
            return f"USD {val / 1_000_000_000:.2f}B"
        if val > 1_000_000:
            return f"USD {val / 1_000_000:.1f}M"
        return f"USD {val:,.0f}"
    return str(val)


def _match_period(text: str) -> str | None:
    """Detect month or period mentioned in the query."""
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
    """Find KPIs matching the query text."""
    data = _load_data()
    text_lower = text.lower()
    results = []

    # Search in KPIs
    for kpi in data["qbr"]["kpis"]:
        if kpi["kpi"] and kpi["kpi"].lower() in text_lower:
            results.append({"source": "KPI", **kpi})
        elif any(word in text_lower for word in (kpi.get("kpi") or "").lower().split() if len(word) > 3):
            results.append({"source": "KPI", **kpi})

    # Search in Key Results
    for kr in data["key_results"]:
        kr_name = (kr.get("key_result") or "").lower()
        if any(word in text_lower for word in kr_name.split() if len(word) > 3):
            results.append({"source": "KR", **kr})

    return results


def _handle_nps(text: str) -> str:
    data = _load_data()
    period = _match_period(text)
    mkt = data["qbr"]["marketing"]

    if period:
        for row in mkt:
            if period.lower() in (row.get("periodo") or "").lower():
                lines = [
                    f"📊 **NPS — {row['periodo']}**",
                    "",
                    f"| Indicador | Valor |",
                    f"|-----------|-------|",
                    f"| NPS Gap vs Jumbo (Líder) | {row.get('NPS_Gap_Jumbo', 'N/A')} pts |",
                    f"| NPS Gap vs MeLi (CATEX) | {row.get('NPS_Gap_Meli', 'N/A')} pts |",
                    f"| NPS Trans. B&M | {row.get('NPS_Trans_BM', 'N/A')} |",
                    f"| vs Plan B&M | {row.get('vs_Plan_BM', 'N/A')} |",
                    f"| NPS Trans. eComm | {row.get('NPS_Trans_Ecomm', 'N/A')} |",
                    f"| vs Plan eComm | {row.get('vs_Plan_Ecomm', 'N/A')} |",
                ]
                return "\n".join(lines)

    # Show all available NPS data
    lines = ["📊 **NPS — Resumen disponible**", "", "| Período | Gap Jumbo | Gap MeLi | Trans B&M | Trans eComm |"]
    lines.append("|---------|-----------|----------|-----------|-------------|")
    for row in mkt:
        p = row.get("periodo", "")
        lines.append(f"| {p} | {row.get('NPS_Gap_Jumbo', '')} | {row.get('NPS_Gap_Meli', '')} | {row.get('NPS_Trans_BM', '')} | {row.get('NPS_Trans_Ecomm', '')} |")
    return "\n".join(lines)


def _handle_pl(text: str) -> str:
    data = _load_data()
    period = _match_period(text)
    pl = data["qbr"]["pl"]

    if period:
        for row in pl:
            if period.lower() in (row.get("periodo") or "").lower():
                lines = [
                    f"💰 **P&L — {row['periodo']}**",
                    "",
                    f"| Métrica | Valor | vs LY |",
                    f"|---------|-------|-------|",
                    f"| Total GMV | {_fmt_money(row.get('Total_GMV'))} | {_fmt_pct(row.get('vsLY_GMV'))} |",
                    f"| Sales | {_fmt_money(row.get('Sales'))} | {_fmt_pct(row.get('vsLY_Sales'))} |",
                    f"| SG&A | {_fmt_pct(row.get('SGA_pct'))} | {row.get('vsLY_SGA', 'N/A')} bps |",
                    f"| Gross Profit | {_fmt_pct(row.get('GP_pct'))} | {row.get('vsLY_GP', 'N/A')} bps |",
                    f"| Op. Income | {_fmt_pct(row.get('OpInc_pct'))} | {_fmt_pct(row.get('vsLY_OpInc'))} |",
                ]
                return "\n".join(lines)

    # Trend table
    lines = ["💰 **P&L — Tendencia Mensual**", "", "| Mes | GMV | Sales | GP% | OpInc% |"]
    lines.append("|-----|-----|-------|-----|--------|")
    for row in pl:
        lines.append(f"| {row['periodo']} | {_fmt_money(row.get('Total_GMV'))} | {_fmt_money(row.get('Sales'))} | {_fmt_pct(row.get('GP_pct'))} | {_fmt_pct(row.get('OpInc_pct'))} |")
    return "\n".join(lines)


def _handle_ecomm(text: str) -> str:
    data = _load_data()
    ecomm = data["qbr"]["scorecard_ecomm"]
    lines = ["🛒 **Scorecard E-Commerce — Enero FY27**", "", "| KPI | Valor | vs LY | vs Plan |"]
    lines.append("|-----|-------|-------|---------|")
    for row in ecomm:
        lines.append(f"| {row['kpi']} | {_fmt_pct(row.get('Enero'))} | {row.get('vs_LY', 'N/A')} | {row.get('vs_Plan', 'N/A')} |")
    return "\n".join(lines)


def _handle_key_results(text: str) -> str:
    data = _load_data()
    text_lower = text.lower()
    krs = data["key_results"]

    # Filter by pilar if mentioned
    pilar_filter = None
    for pilar_key in ["wios", "win in omni", "omni", "price", "food", "ecomm", "e-comm"]:
        if pilar_key in text_lower:
            pilar_filter = pilar_key
            break

    filtered = krs
    if pilar_filter:
        filtered = [kr for kr in krs if pilar_filter in (kr.get("pilar") or "").lower()
                    or pilar_filter in (kr.get("objetivo") or "").lower()
                    or pilar_filter in (kr.get("key_result") or "").lower()]

    if not filtered:
        filtered = krs[:15]  # Show first 15 if no match

    lines = ["🎯 **Key Results**", "", "| Pilar | KR | FY26 | Ene FY27 | Feb FY27 |"]
    lines.append("|-------|-----|------|----------|----------|")
    for kr in filtered[:20]:
        pilar = kr.get("pilar") or ""
        name = kr.get("key_result") or ""
        fy26 = kr.get("FY26_Real") or ""
        ene = kr.get("Enero_FY27") or ""
        feb = kr.get("Febrero_FY27") or ""
        lines.append(f"| {pilar} | {name[:35]} | {fy26} | {ene} | {feb} |")
    return "\n".join(lines)


def _handle_resumen(_text: str) -> str:
    data = _load_data()
    pl_ene = next((r for r in data["qbr"]["pl"] if r["periodo"] == "Enero"), {})
    pl_feb = next((r for r in data["qbr"]["pl"] if r["periodo"] == "Febrero"), {})
    mkt_ene = next((r for r in data["qbr"]["marketing"] if "Enero" in (r.get("periodo") or "")), {})

    lines = [
        "📋 **Resumen Ejecutivo — Strategy Execution FY27**",
        "",
        "### Financiero",
        f"- **GMV Enero**: {_fmt_money(pl_ene.get('Total_GMV'))} (vs LY: {_fmt_pct(pl_ene.get('vsLY_GMV'))})",
        f"- **GMV Febrero**: {_fmt_money(pl_feb.get('Total_GMV'))} (vs LY: {_fmt_pct(pl_feb.get('vsLY_GMV'))})",
        f"- **Op. Income Enero**: {_fmt_pct(pl_ene.get('OpInc_pct'))}",
        f"- **Gross Profit Enero**: {_fmt_pct(pl_ene.get('GP_pct'))}",
        "",
        "### Experiencia del Cliente",
        f"- **NPS Gap vs Jumbo**: {mkt_ene.get('NPS_Gap_Jumbo', 'N/A')} pts",
        f"- **NPS Gap vs MeLi**: {mkt_ene.get('NPS_Gap_Meli', 'N/A')} pts",
        f"- **NPS Trans. B&M**: {mkt_ene.get('NPS_Trans_BM', 'N/A')}",
        "",
        "### ⚠️ Alertas",
    ]

    # Auto-detect alerts
    if pl_ene.get("vsLY_OpInc") and pl_ene["vsLY_OpInc"] < 0:
        lines.append(f"- 🔴 Op. Income Enero bajo vs LY ({_fmt_pct(pl_ene['vsLY_OpInc'])})")
    if mkt_ene.get("NPS_Gap_Meli") and isinstance(mkt_ene["NPS_Gap_Meli"], (int, float)) and mkt_ene["NPS_Gap_Meli"] < -10:
        lines.append(f"- 🔴 Brecha NPS vs MeLi significativa: {mkt_ene['NPS_Gap_Meli']} pts")
    if mkt_ene.get("vs_Plan_BM") and isinstance(mkt_ene["vs_Plan_BM"], (int, float)) and mkt_ene["vs_Plan_BM"] < 0:
        lines.append(f"- 🟡 NPS B&M bajo plan: {mkt_ene['vs_Plan_BM']} pts")

    lines.append("")
    lines.append("### ✅ Highlights")
    if pl_ene.get("vsLY_GMV") and pl_ene["vsLY_GMV"] > 0.05:
        lines.append(f"- 🟢 GMV crece {_fmt_pct(pl_ene['vsLY_GMV'])} vs LY")
    if pl_ene.get("vsLY_Sales") and pl_ene["vsLY_Sales"] > 0.05:
        lines.append(f"- 🟢 Sales crece {_fmt_pct(pl_ene['vsLY_Sales'])} vs LY")

    return "\n".join(lines)


def _handle_responsable(text: str) -> str:
    data = _load_data()
    text_lower = text.lower()
    results = []
    for kr in data["key_results"]:
        resp = (kr.get("responsable") or "").lower()
        if any(word in resp for word in text_lower.split() if len(word) > 3 and word not in {"quien", "responsable", "cargo", "quién"}):
            results.append(kr)
    for kpi in data["qbr"]["kpis"]:
        resp = (kpi.get("responsable") or "").lower()
        if any(word in resp for word in text_lower.split() if len(word) > 3 and word not in {"quien", "responsable", "cargo", "quién"}):
            results.append(kpi)

    if not results:
        return "🤷 No encontré KPIs asociados a esa persona. Prueba con: Camilo, Cristian, Jaime, Matias, Briggitte."

    lines = ["👤 **KPIs por responsable**", ""]
    for r in results[:10]:
        name = r.get("key_result") or r.get("kpi") or ""
        resp = r.get("responsable") or ""
        lines.append(f"- **{name}** → {resp}")
    return "\n".join(lines)


def process_query(text: str) -> str:
    """Route user query to the appropriate handler."""
    text_lower = text.lower().strip()

    if not text_lower:
        return "🐶 ¡Preguntame algo! Ejemplo: ¿Cuánto dio el NPS en enero?"

    # Route by topic
    if any(w in text_lower for w in ["nps", "jumbo", "meli", "promoter"]):
        return _handle_nps(text)
    if any(w in text_lower for w in ["p&l", "pl ", "gmv", "sales", "venta", "ingreso", "revenue", "margen", "gross", "sg&a", "opinc", "profit"]):
        return _handle_pl(text)
    if any(w in text_lower for w in ["ecomm", "e-comm", "marketplace", "digital", "online", "ogm"]):
        return _handle_ecomm(text)
    if any(w in text_lower for w in ["key result", "kr", "scorecard", "pilar", "wios", "price", "food"]):
        return _handle_key_results(text)
    if any(w in text_lower for w in ["resumen", "ejecutivo", "summary", "overview", "general", "todo", "dashboard"]):
        return _handle_resumen(text)
    if any(w in text_lower for w in ["quien", "quién", "responsable", "dueño", "owner"]):
        return _handle_responsable(text)

    # Fallback: try keyword search
    results = _search_kpis(text)
    if results:
        lines = [f"🔍 Encontré {len(results)} resultado(s):"]
        for r in results[:5]:
            name = r.get("key_result") or r.get("kpi") or "N/A"
            val_ene = r.get("Enero") or r.get("Enero_FY27") or "N/A"
            lines.append(f"- **{name}**: Enero = {val_ene}")
        return "\n".join(lines)

    return (
        "🤔 No entendí bien tu pregunta. Prueba con:\n"
        "- *¿Cuánto dio el NPS en enero?*\n"
        "- *Dame el P&L de febrero*\n"
        "- *¿Cómo va el ecommerce?*\n"
        "- *Resumen ejecutivo*\n"
        "- *Key results de price*\n"
        "- *¿Quién es responsable de OSA?*"
    )
