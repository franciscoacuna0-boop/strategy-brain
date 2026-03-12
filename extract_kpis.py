"""Extractor de KPIs desde archivos Excel fuente.

Lee los Excel de la Mesa de Estrategia y genera kpi_data.json,
que es el almac\u00e9n est\u00e1tico que consume la aplicaci\u00f3n.

Archivos que procesa:
    1. 'Copia de Datos QBR & Strategy Execution Meeting.xlsx'
       - Hoja P&L: datos financieros mensuales (GMV, Sales, SG&A, GP, OpInc)
       - Hoja Marketing: NPS por canal (B&M, eComm, gap vs Jumbo/MeLi)
       - Hoja KPIs: indicadores operacionales con responsables
       - Hoja Scorecard Ecomm: m\u00e9tricas eCommerce con vs LY y vs Plan

    2. 'Dashboard Seguimiento KRs Onepager.xlsx'
       - Hoja KRs: Key Results por pilar estrat\u00e9gico

Uso:
    python extract_kpis.py
    # Genera kpi_data.json en el mismo directorio

Nota: Los Excel fuente NO se incluyen en el repo (contienen datos
confidenciales de la compa\u00f1\u00eda). Se leen desde OneDrive o una copia local.
"""
import json
import openpyxl
from pathlib import Path

# --------------------------------------------------------------------------- #
# Configuraci\u00f3n
# --------------------------------------------------------------------------- #
# Directorio donde est\u00e1n los Excel fuente
# Cambiar esta ruta si los Excel est\u00e1n en otra ubicaci\u00f3n
SOURCE_DIR = Path(r"C:\Users\f0a00je\Documents\puppy_workspace")

# Archivo de salida: kpi_data.json junto a este script
OUTPUT = Path(__file__).parent / "kpi_data.json"

# Meses v\u00e1lidos para filtrar filas del P&L
_MONTHS = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


# --------------------------------------------------------------------------- #
# Funciones de limpieza
# --------------------------------------------------------------------------- #
def _clean(val):
    """Limpia y normaliza un valor le\u00eddo de una celda Excel.

    Operaciones:
    1. Elimina caracteres Unicode invisibles (\\u200b = zero-width space,
       \\xa0 = non-breaking space) que Excel suele insertar
    2. Convierte strings vac\u00edos y '-' a None
    3. Intenta convertir strings num\u00e9ricos a float
       (maneja comas como separador decimal: '0,053' -> 0.053)
    4. Detecta y convierte porcentajes: '5.3%' -> 5.3

    Args:
        val: Valor crudo de la celda (str, int, float, None)

    Returns:
        Valor limpio (float, str o None)
    """
    if val is None:
        return None
    if isinstance(val, str):
        # Paso 1: Limpiar caracteres invisibles
        val = val.replace("\u200b", "").replace("\xa0", "").strip()
        # Paso 2: Valores vac\u00edos
        if val == "" or val == "-":
            return None
        # Paso 3: Intentar conversi\u00f3n num\u00e9rica
        try:
            cleaned = val.replace(",", ".").replace("%", "")
            return float(cleaned)
        except (ValueError, AttributeError):
            return val
    return val


# --------------------------------------------------------------------------- #
# Extractores por hoja
# --------------------------------------------------------------------------- #
def extract_qbr_kpis(path: Path) -> dict:
    """Extrae KPIs del archivo QBR & Strategy Execution Meeting.

    Args:
        path: Ruta al archivo Excel

    Returns:
        Dict con keys: pl, marketing, kpis, scorecard_ecomm
    """
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    data = {"pl": [], "marketing": [], "kpis": [], "scorecard_ecomm": []}

    # --- P&L (Estado de Resultados) ---
    # Columnas: Periodo, Total_GMV, vsLY_GMV, Sales, vsLY_Sales,
    #           SGA_pct, vsLY_SGA, GP_pct, vsLY_GP, OpInc_pct, vsLY_OpInc
    ws = wb["P&L"]
    rows = list(ws.iter_rows(values_only=True))
    pl_headers = [
        "Periodo", "Total_GMV", "vsLY_GMV", "Sales", "vsLY_Sales",
        "SGA_pct", "vsLY_SGA", "GP_pct", "vsLY_GP", "OpInc_pct", "vsLY_OpInc",
    ]
    for row in rows[5:18]:  # Filas 6-18: datos mensuales + FY27 total
        period = _clean(row[0])
        if period and period in _MONTHS + ["FY27"]:
            entry = {"periodo": period}
            for i, header in enumerate(pl_headers[1:], 1):
                entry[header] = _clean(row[i])
            data["pl"].append(entry)

    # --- Marketing (NPS por canal) ---
    # Columnas: Periodo, NPS_Gap_Jumbo, NPS_Gap_Meli, NPS_Trans_BM,
    #           vs_Plan_BM, NPS_Trans_Ecomm, vs_Plan_Ecomm
    ws = wb["Marketing"]
    rows = list(ws.iter_rows(values_only=True))
    for row in rows[3:18]:  # Filas 4-18: FY26, FY27, Enero-Diciembre
        period = _clean(row[1])
        if period:
            data["marketing"].append({
                "periodo": period,
                "NPS_Gap_Jumbo": _clean(row[2]),    # Gap pts vs Jumbo (L\u00edder)
                "NPS_Gap_Meli": _clean(row[3]),     # Gap pts vs MeLi (CATEX)
                "NPS_Trans_BM": _clean(row[4]),     # NPS Transaccional B&M
                "vs_Plan_BM": _clean(row[5]),       # Diferencia vs Plan B&M
                "NPS_Trans_Ecomm": _clean(row[6]),  # NPS Transaccional eComm
                "vs_Plan_Ecomm": _clean(row[7]),    # Diferencia vs Plan eComm
            })

    # --- KPIs Operacionales ---
    # Estructura: Responsable | KPI | FY26 Exit | Ene | ... | FY27 Target
    ws = wb["KPIs"]
    rows = list(ws.iter_rows(values_only=True))
    for row in rows[3:20]:  # Filas 4-20: KPIs agrupados por pilar
        kpi_name = _clean(row[1])
        if kpi_name:
            data["kpis"].append({
                "responsable": _clean(row[0]),       # Nombre del responsable
                "kpi": kpi_name,                     # Nombre del indicador
                "FY26_Exit": _clean(row[2]),          # Cierre FY26
                "Enero": _clean(row[3]),              # Real Enero FY27
                "Febrero": _clean(row[6]),            # Real Febrero FY27
                "Q1_Target": _clean(row[12]),         # Target Q1 FY27
                "FY27_Target": _clean(row[39]) if len(row) > 39 else None,
            })

    # --- Scorecard E-Commerce ---
    # Seguimiento mensual de KPIs de canal digital
    ws = wb["Scorecard Ecomm"]
    rows = list(ws.iter_rows(values_only=True))
    for row in rows[3:14]:  # Filas 4-14: KPIs eCommerce
        kpi = _clean(row[0])
        if kpi:
            data["scorecard_ecomm"].append({
                "kpi": kpi,
                "Enero": _clean(row[1]),     # Valor real Enero
                "vs_LY": _clean(row[2]),     # Variaci\u00f3n vs a\u00f1o anterior
                "vs_Plan": _clean(row[3]),   # Variaci\u00f3n vs plan/target
            })

    wb.close()
    return data


def extract_krs(path: Path) -> list:
    """Extrae Key Results del Dashboard de Seguimiento.

    Los KRs est\u00e1n organizados por pilar estrat\u00e9gico (WIOS, etc.)
    con objetivos, responsables y valores mensuales.

    Args:
        path: Ruta al archivo Excel

    Returns:
        Lista de dicts con la info de cada Key Result
    """
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb["KRs"]
    rows = list(ws.iter_rows(values_only=True))
    krs = []

    for row in rows[3:80]:  # Filas 4-80: todos los KRs
        kr_name = _clean(row[5])
        if kr_name:  # Solo filas con nombre de KR
            krs.append({
                "pilar": _clean(row[1]),           # Pilar estrat\u00e9gico (WIOS, etc.)
                "objetivo": _clean(row[2]),         # Objetivo del pilar
                "status": _clean(row[3]),           # Estado (agendado, etc.)
                "responsable": _clean(row[4]),      # Persona responsable
                "key_result": kr_name,              # Nombre del Key Result
                "unidad": _clean(row[6]),           # Unidad de medida (%, MM CLP)
                "FY26_Real": _clean(row[7]),        # Valor real FY26
                "Enero_FY27": _clean(row[21]),      # Valor real Enero FY27
                "Febrero_FY27": _clean(row[22]) if len(row) > 22 else None,
            })

    wb.close()
    return krs


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main():
    """Ejecuta la extracci\u00f3n completa y genera kpi_data.json."""
    qbr_path = SOURCE_DIR / "Copia de Datos QBR & Strategy Execution Meeting.xlsx"
    krs_path = SOURCE_DIR / "Dashboard Seguimiento KRs Onepager.xlsx"

    # Verificar que los archivos existan
    for p in [qbr_path, krs_path]:
        if not p.exists():
            print(f"ERROR: No se encontr\u00f3 {p}")
            print("Asegurate de copiar los Excel al directorio SOURCE_DIR.")
            return

    # Extraer datos
    result = {
        "qbr": extract_qbr_kpis(qbr_path),
        "key_results": extract_krs(krs_path),
    }

    # Guardar JSON
    OUTPUT.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )

    # Resumen
    print(f"Extracted {len(result['qbr']['pl'])} P&L rows")
    print(f"Extracted {len(result['qbr']['marketing'])} Marketing rows")
    print(f"Extracted {len(result['qbr']['kpis'])} KPI rows")
    print(f"Extracted {len(result['qbr']['scorecard_ecomm'])} Ecomm Scorecard rows")
    print(f"Extracted {len(result['key_results'])} Key Results")
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
