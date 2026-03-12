"""Strategy Brain — Local prototype for Walmart Chile Strategy Desk.

Runs a local Flask server and opens the browser automatically.
No external dependencies, no LLM, no cloud — pure local.
"""
import json
import sys
import webbrowser
import threading
from pathlib import Path

from flask import Flask, render_template, request, jsonify

from chat_engine import process_query

BASE_DIR = Path(__file__).parent
app = Flask(__name__, template_folder=str(BASE_DIR / "templates"),
            static_folder=str(BASE_DIR / "static"))


def _load_kpi_data() -> dict:
    return json.loads((BASE_DIR / "kpi_data.json").read_text(encoding="utf-8"))


@app.route("/")
def index():
    data = _load_kpi_data()
    # Pre-compute Enero data for the template
    ene_pl = next((r for r in data["qbr"]["pl"] if r["periodo"] == "Enero"), {})
    ene_mkt = next((r for r in data["qbr"]["marketing"] if "Enero" in (r.get("periodo") or "")), {})
    return render_template("index.html", data=data, ene=ene_pl, mkt_ene=ene_mkt)


@app.route("/api/chat", methods=["POST"])
def chat():
    body = request.get_json(silent=True) or {}
    query = body.get("query", "").strip()
    response = process_query(query)
    return jsonify({"response": response})


@app.route("/api/kpis")
def api_kpis():
    return jsonify(_load_kpi_data())


def _open_browser():
    """Open browser after a short delay to let Flask start."""
    import time
    time.sleep(1.2)
    webbrowser.open("http://127.0.0.1:5090")


def main():
    print("\n" + "=" * 55)
    print("  STRATEGY BRAIN  -  Prototipo Local")
    print("  Walmart Chile - Mesa de Estrategia de Negocios")
    print("=" * 55)
    print("\n  Abriendo en http://127.0.0.1:5090 ...\n")

    threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5090, debug=False)


if __name__ == "__main__":
    main()
