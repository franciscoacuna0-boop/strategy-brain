"""Strategy Brain — Servidor principal Flask.

Entry point de la aplicación. Levanta un servidor local en el puerto 5090,
serve el dashboard HTML y expone el endpoint de chat. Abre el browser
automáticamente al iniciar.

Uso:
    python app.py
    # → Abre http://127.0.0.1:5090 en el browser

Rutas:
    GET  /          → Dashboard principal con KPIs y gráficos
    POST /api/chat  → Chat simulado (recibe query, devuelve markdown)
    GET  /api/kpis  → JSON crudo con todos los KPIs
"""
import json
import webbrowser
import threading
from pathlib import Path

from flask import Flask, render_template, request, jsonify

from chat_engine import process_query

# --------------------------------------------------------------------------- #
# Configuración
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).parent
PORT = 5090

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _load_kpi_data() -> dict:
    """Carga los datos KPI desde el JSON estático.

    En futuras versiones esto consultará BigQuery con cache en SQLite.
    Por ahora lee el archivo generado por extract_kpis.py.
    """
    return json.loads((BASE_DIR / "kpi_data.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# Rutas
# --------------------------------------------------------------------------- #
@app.route("/")
def index():
    """Dashboard principal.

    Pre-computa los datos de Enero para las KPI cards del header,
    evitando lógica compleja en el template Jinja2.
    """
    data = _load_kpi_data()

    # Buscar datos de Enero en P&L y Marketing para las cards superiores
    ene_pl = next(
        (r for r in data["qbr"]["pl"] if r["periodo"] == "Enero"), {}
    )
    ene_mkt = next(
        (r for r in data["qbr"]["marketing"] if "Enero" in (r.get("periodo") or "")),
        {},
    )

    return render_template("index.html", data=data, ene=ene_pl, mkt_ene=ene_mkt)


@app.route("/api/chat", methods=["POST"])
def chat():
    """Endpoint de chat simulado.

    Recibe: {"query": "texto de la pregunta"}
    Devuelve: {"response": "respuesta en markdown"}

    El procesamiento lo hace chat_engine.process_query() usando
    keyword matching contra los datos de kpi_data.json.
    """
    body = request.get_json(silent=True) or {}
    query = body.get("query", "").strip()
    response = process_query(query)
    return jsonify({"response": response})


@app.route("/api/kpis")
def api_kpis():
    """Devuelve el JSON completo de KPIs.

    Útil para debugging o para que un frontend externo
    consuma los datos directamente.
    """
    return jsonify(_load_kpi_data())


# --------------------------------------------------------------------------- #
# Arranque
# --------------------------------------------------------------------------- #
def _open_browser():
    """Abre el browser después de un breve delay para que Flask arranque."""
    import time
    time.sleep(1.2)
    webbrowser.open(f"http://127.0.0.1:{PORT}")


def main():
    """Entry point. Imprime banner, abre browser, arranca Flask."""
    print("\n" + "=" * 55)
    print("  STRATEGY BRAIN  -  Prototipo Local")
    print("  Walmart Chile - Mesa de Estrategia de Negocios")
    print("=" * 55)
    print(f"\n  Abriendo en http://127.0.0.1:{PORT} ...\n")

    # Abrir browser en un thread aparte para no bloquear Flask
    threading.Thread(target=_open_browser, daemon=True).start()

    # Flask corre en el thread principal (blocking)
    app.run(host="127.0.0.1", port=PORT, debug=False)


if __name__ == "__main__":
    main()
