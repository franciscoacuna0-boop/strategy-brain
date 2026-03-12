"""Extract KPI data from Excel files and build the seed database."""
import json
import openpyxl
from pathlib import Path

SOURCE_DIR = Path(r"C:\Users\f0a00je\Documents\puppy_workspace")
OUTPUT = Path(__file__).parent / "kpi_data.json"


def _clean(val):
    """Strip invisible chars and normalize values."""
    if val is None:
        return None
    if isinstance(val, str):
        val = val.replace("\u200b", "").replace("\xa0", "").strip()
        if val == "" or val == "-":
            return None
        # Try numeric conversion
        try:
            return float(val.replace(",", ".").replace("%", "")) if "%" in val else float(val.replace(",", "."))
        except (ValueError, AttributeError):
            return val
    return val


def extract_qbr_kpis(path: Path) -> dict:
    """Extract KPIs from QBR & Strategy Excel."""
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    data = {"pl": [], "marketing": [], "kpis": [], "scorecard_ecomm": []}

    # --- P&L ---
    ws = wb["P&L"]
    rows = list(ws.iter_rows(values_only=True))
    months = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
              "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    pl_headers = ["Periodo", "Total_GMV", "vsLY_GMV", "Sales", "vsLY_Sales",
                  "SGA_pct", "vsLY_SGA", "GP_pct", "vsLY_GP", "OpInc_pct", "vsLY_OpInc"]
    for row in rows[5:18]:  # Monthly rows
        period = _clean(row[0])
        if period and period in months + ["FY27"]:
            entry = {"periodo": period}
            for i, h in enumerate(pl_headers[1:], 1):
                entry[h] = _clean(row[i])
            data["pl"].append(entry)

    # --- Marketing (NPS) ---
    ws = wb["Marketing"]
    rows = list(ws.iter_rows(values_only=True))
    for row in rows[3:18]:
        period = _clean(row[1])
        if period:
            entry = {
                "periodo": period,
                "NPS_Gap_Jumbo": _clean(row[2]),
                "NPS_Gap_Meli": _clean(row[3]),
                "NPS_Trans_BM": _clean(row[4]),
                "vs_Plan_BM": _clean(row[5]),
                "NPS_Trans_Ecomm": _clean(row[6]),
                "vs_Plan_Ecomm": _clean(row[7]),
            }
            data["marketing"].append(entry)

    # --- KPIs ---
    ws = wb["KPIs"]
    rows = list(ws.iter_rows(values_only=True))
    for row in rows[3:20]:
        resp = _clean(row[0])
        kpi_name = _clean(row[1])
        if kpi_name:
            entry = {
                "responsable": resp,
                "kpi": kpi_name,
                "FY26_Exit": _clean(row[2]),
                "Enero": _clean(row[3]),
                "Febrero": _clean(row[6]),
                "Q1_Target": _clean(row[12]),
                "FY27_Target": _clean(row[39]) if len(row) > 39 else None,
            }
            data["kpis"].append(entry)

    # --- Scorecard Ecomm ---
    ws = wb["Scorecard Ecomm"]
    rows = list(ws.iter_rows(values_only=True))
    for row in rows[3:14]:
        kpi = _clean(row[0])
        if kpi:
            entry = {
                "kpi": kpi,
                "Enero": _clean(row[1]),
                "vs_LY": _clean(row[2]),
                "vs_Plan": _clean(row[3]),
            }
            data["scorecard_ecomm"].append(entry)

    wb.close()
    return data


def extract_krs(path: Path) -> list:
    """Extract Key Results from Dashboard KRs Excel."""
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb["KRs"]
    rows = list(ws.iter_rows(values_only=True))
    krs = []
    for row in rows[3:80]:
        pilar = _clean(row[1])
        objetivo = _clean(row[2])
        status = _clean(row[3])
        responsable = _clean(row[4])
        kr_name = _clean(row[5])
        unidad = _clean(row[6])
        fy26_real = _clean(row[7])
        fy27_ene = _clean(row[21])
        fy27_feb = _clean(row[22]) if len(row) > 22 else None
        if kr_name:
            krs.append({
                "pilar": pilar,
                "objetivo": objetivo,
                "status": status,
                "responsable": responsable,
                "key_result": kr_name,
                "unidad": unidad,
                "FY26_Real": fy26_real,
                "Enero_FY27": fy27_ene,
                "Febrero_FY27": fy27_feb,
            })
    wb.close()
    return krs


def main():
    qbr_path = SOURCE_DIR / "Copia de Datos QBR & Strategy Execution Meeting.xlsx"
    krs_path = SOURCE_DIR / "Dashboard Seguimiento KRs Onepager.xlsx"

    result = {"qbr": extract_qbr_kpis(qbr_path), "key_results": extract_krs(krs_path)}

    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"Extracted {len(result['qbr']['pl'])} P&L rows")
    print(f"Extracted {len(result['qbr']['marketing'])} Marketing rows")
    print(f"Extracted {len(result['qbr']['kpis'])} KPI rows")
    print(f"Extracted {len(result['qbr']['scorecard_ecomm'])} Ecomm Scorecard rows")
    print(f"Extracted {len(result['key_results'])} Key Results")
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
