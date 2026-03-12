# ARCHITECTURE.md — Strategy Brain

## Visión General

Strategy Brain es una aplicación web local que sirve como centro de consulta
de KPIs estratégicos para la Mesa de Estrategia de Negocios de Walmart Chile.

```
┌─────────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Excel Fuentes     │────▶│  extract_kpis  │────▶│  kpi_data.json  │
│  (QBR, Dashboard)   │     │    (.py)       │     │  (datos seed)   │
└─────────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
┌─────────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Browser (UI)      │◀────│   Flask app    │────▶│  chat_engine    │
│  Tailwind + Charts  │     │  (app.py)      │     │  (keyword AI)   │
└─────────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## Estructura de Archivos

```
strategy_brain/
├── PUPPY.md                  # Contexto del proyecto para Code Puppy
├── PLAN.md                   # Roadmap paso a paso del desarrollo
├── ARCHITECTURE.md           # Este archivo: arquitectura técnica
├── .gitignore                # Exclusiones de git
├── Strategy_Brain.bat        # Lanzador Windows (doble click)
├── app.py                    # Servidor Flask + rutas + entry point
├── chat_engine.py            # Motor de chat simulado (keyword matching)
├── extract_kpis.py           # Extractor de datos desde Excel fuente
├── kpi_data.json             # Datos KPI extraídos (seed estático)
└── templates/
    └── index.html             # Dashboard principal (Tailwind + Chart.js)
```

---

## Descripción de Cada Archivo

### `app.py` — Servidor Flask (Entry Point)
**Propósito**: Punto de entrada de la aplicación. Levanta un servidor Flask
local en el puerto 5090 y abre el browser automáticamente.

**Responsabilidades**:
- Cargar datos KPI desde `kpi_data.json`
- Servir el dashboard HTML en la ruta raíz (`/`)
- Exponer el endpoint de chat (`POST /api/chat`)
- Exponer los datos crudos (`GET /api/kpis`)
- Pre-computar datos de Enero para las cards del dashboard
- Abrir el browser automáticamente al iniciar

**Rutas**:
| Ruta | Método | Descripción |
|------|--------|-------------|
| `/` | GET | Dashboard principal con KPIs, gráficos y tablas |
| `/api/chat` | POST | Recibe `{"query": "..."}`, devuelve `{"response": "..."}` |
| `/api/kpis` | GET | Devuelve el JSON completo de KPIs |

**Dependencias**: `flask`, `chat_engine.py`, `kpi_data.json`

---

### `chat_engine.py` — Motor de Chat Simulado
**Propósito**: Procesar preguntas en lenguaje natural y devolver respuestas
estructuradas en Markdown, sin necesidad de un LLM externo.

**Cómo funciona**:
1. El usuario escribe una pregunta (ej: "¿Cuánto dio el NPS en enero?")
2. `process_query()` analiza el texto buscando **palabras clave por tema**
3. Rutea la consulta al handler correspondiente
4. El handler busca los datos en `kpi_data.json` y formatea la respuesta

**Handlers disponibles**:
| Handler | Keywords que activan | Qué devuelve |
|---------|---------------------|---------------|
| `_handle_nps` | nps, jumbo, meli | Tabla NPS por período |
| `_handle_pl` | gmv, sales, margen, profit | P&L con vs LY |
| `_handle_ecomm` | ecomm, marketplace, digital | Scorecard eCommerce |
| `_handle_key_results` | kr, pilar, wios, price, food | Key Results filtrados |
| `_handle_resumen` | resumen, ejecutivo, overview | Resumen con alertas |
| `_handle_responsable` | quien, responsable, dueño | KPIs por persona |
| `_search_kpis` (fallback) | cualquier texto | Búsqueda por nombre de KPI |

**Funciones auxiliares**:
- `_fmt_pct(val)`: Formatea valores como porcentaje (detecta si es <1 para *100)
- `_fmt_money(val)`: Formatea valores monetarios (B/M/K)
- `_match_period(text)`: Detecta el mes mencionado en la pregunta
- `_search_kpis(text)`: Búsqueda fuzzy por nombre de KPI

**Lógica de alertas automáticas** (en resumen ejecutivo):
- OpInc negativo vs LY → alerta roja
- Brecha NPS vs MeLi > 10 pts → alerta roja
- NPS B&M bajo plan → alerta amarilla
- GMV/Sales crece >5% vs LY → highlight verde

---

### `extract_kpis.py` — Extractor de Datos
**Propósito**: Leer los archivos Excel fuente y generar `kpi_data.json`.
Se ejecuta una sola vez (o cuando los Excel se actualicen).

**Excel que procesa**:
1. **Copia de Datos QBR & Strategy Execution Meeting.xlsx**
   - Hoja `P&L`: datos financieros mensuales (GMV, Sales, SG&A, GP, OpInc)
   - Hoja `Marketing`: NPS por canal (B&M, eComm, gap vs Jumbo/MeLi)
   - Hoja `KPIs`: KPIs operacionales con responsables y targets
   - Hoja `Scorecard Ecomm`: métricas eCommerce con vs LY y vs Plan

2. **Dashboard Seguimiento KRs Onepager.xlsx**
   - Hoja `KRs`: Key Results por pilar estratégico (WIOS, etc.)

**Funciones clave**:
- `_clean(val)`: Limpia caracteres invisibles Unicode (\u200b, \xa0),
  convierte strings numéricos a float, maneja nulos
- `extract_qbr_kpis(path)`: Extrae P&L, Marketing, KPIs y Scorecard Ecomm
- `extract_krs(path)`: Extrae Key Results con pilar, objetivo y responsable

**Salida**: `kpi_data.json` con estructura:
```json
{
  "qbr": {
    "pl": [...],              // 12 filas: P&L mensual
    "marketing": [...],       // 14 filas: NPS por período
    "kpis": [...],            // 15 filas: KPIs operacionales
    "scorecard_ecomm": [...]  // 11 filas: Scorecard eCommerce
  },
  "key_results": [...]        // 77 filas: KRs por pilar
}
```

---

### `kpi_data.json` — Datos Seed
**Propósito**: Almacén estático de todos los KPIs extraídos.
Generado por `extract_kpis.py`, consumido por `app.py` y `chat_engine.py`.

**No se edita manualmente** — se regenera ejecutando `extract_kpis.py`.

---

### `templates/index.html` — Dashboard Principal
**Propósito**: Interfaz web completa con dashboard de KPIs y panel de chat.

**Tecnologías**:
- **Tailwind CSS** (CDN): Estilos responsivos con colores Walmart
- **Chart.js** (CDN): Gráficos interactivos
- **marked.js** (CDN): Renderizar Markdown del chat a HTML
- **Jinja2**: Templates del lado servidor (Flask)

**Secciones del Dashboard**:
1. **Header**: Branding Walmart, botón "Preguntar" que abre el chat
2. **KPI Cards**: 4 cards principales (GMV, Sales, OpInc, NPS) con semáforo
3. **Gráfico P&L**: Barras mensuales GMV vs Sales (Chart.js)
4. **Gráfico NPS**: Líneas NPS B&M vs eComm (Chart.js)
5. **Scorecard E-Commerce**: Tabla con vs LY / vs Plan coloreados
6. **Key Results**: Tabla por pilar estratégico con responsables
7. **KPIs Operacionales**: Tabla detallada con targets trimestrales
8. **Panel de Chat**: Lateral derecho, con quick actions y input libre

**Colores Walmart implementados**:
- `wm-blue-100` (#0053e2): Color primario, header, bordes
- `wm-spark-100` (#ffc220): Acento, badge "PROTOTIPO", gráficos
- `wm-green-100` (#2a8703): Indicadores positivos
- `wm-red-100` (#ea1100): Indicadores negativos
- `wm-gray-*`: Escala de grises para textos y fondos

**Accesibilidad (WCAG 2.2 AA)**:
- Labels en inputs de formulario
- `aria-label` en botones icon-only
- Contraste 4.5:1 en texto sobre fondos
- `aria-label` en secciones principales
- Navegación por teclado en el chat

**JavaScript del Chat**:
- `toggleChat()`: Abre/cierra panel lateral con animación
- `sendQuery(query)`: Envía POST a `/api/chat`, muestra typing, renderiza respuesta
- `sendQuick(q)`: Atajos de un click para consultas frecuentes
- `addMessage(html, isUser)`: Agrega burbuja al historial

---

### `Strategy_Brain.bat` — Lanzador Windows
**Propósito**: Ejecutable de doble click para usuarios no técnicos.
Navega al directorio del proyecto y ejecuta `app.py` con Python 3.13.

---

### `.gitignore`
Excluye: `venv/`, `__pycache__/`, archivos temporales, bases de datos,
Excel y CSV (pueden contener datos sensibles).

---

## Flujo de Datos

```
1. EXTRACCIÓN (one-time)
   Excel fuentes ──▶ extract_kpis.py ──▶ kpi_data.json

2. SERVICIO (runtime)
   Browser ──▶ GET / ──▶ Flask (app.py) ──▶ Jinja2 render ──▶ HTML + Charts
                                  │
                                  └──▶ kpi_data.json (datos)

3. CHAT (runtime)
   Browser ──▶ POST /api/chat ──▶ chat_engine.py ──▶ keyword match
            {query: "..."}              │                    │
                                        └─ kpi_data.json    │
                                                             ▼
   Browser ◀──────────────────────────────── {response: "markdown..."}
            marked.js render
```

---

## Dependencias

| Paquete | Versión | Propósito |
|---------|---------|----------|
| Python | 3.13+ | Runtime |
| Flask | 3.x | Servidor web local |
| openpyxl | 3.x | Lectura de Excel (solo para extract_kpis.py) |
| Tailwind CSS | CDN | Estilos responsivos |
| Chart.js | 4.x CDN | Gráficos interactivos |
| marked.js | CDN | Markdown → HTML en el chat |

---

## Decisiones de Diseño

### ¿Por qué keyword matching en vez de LLM?
El prototipo debe funcionar **sin dependencias externas** para poder
demostrarlo en cualquier contexto sin necesidad de API keys ni aprobaciones
políticas. El keyword matching es determinista, instantáneo y predecible.

### ¿Por qué Flask en vez de FastAPI?
Flask es más simple para un MVP rápido. En FASE 6 se migrará a FastAPI
para features como async, validación Pydantic nativa, y OpenAPI docs.

### ¿Por qué JSON estático en vez de base de datos?
No hay estado mutable aún. Los datos se extraen una vez del Excel y se
sirven read-only. Cuando se agreguen formularios de ingreso (FASE 4),
se migrará a SQLite.

### ¿Por qué CDN en vez de assets locales?
Simplicidad. Para un prototipo que corre en red Walmart (VPN/Eagle),
los CDN funcionan sin problemas. Para producción se bundlearán.
