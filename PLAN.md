# PLAN.md — Strategy Brain

## Roadmap de Desarrollo

### FASE 1: Prototipo Local (MVP) ✅ COMPLETADA
> Objetivo: Demostrar el concepto a la Mesa de Estrategia sin dependencias externas.

- [x] **1.1** Analizar Excel fuente (QBR & Strategy, Dashboard KRs)
- [x] **1.2** Crear extractor de datos (`extract_kpis.py`)
- [x] **1.3** Diseñar motor de chat simulado con keyword matching (`chat_engine.py`)
- [x] **1.4** Construir servidor Flask local (`app.py`)
- [x] **1.5** Crear dashboard HTML con Tailwind + Chart.js (`templates/index.html`)
- [x] **1.6** Implementar cards de KPIs principales (GMV, Sales, OpInc, NPS)
- [x] **1.7** Gráficos: P&L mensual (barras) y NPS transaccional (líneas)
- [x] **1.8** Tabla Scorecard E-Commerce con semáforos
- [x] **1.9** Tabla Key Results por pilar estratégico
- [x] **1.10** Panel de chat lateral con quick actions
- [x] **1.11** Script .bat para ejecución con doble click
- [x] **1.12** Documentación: PUPPY.md, PLAN.md, ARCHITECTURE.md
- [x] **1.13** Inicializar repo git con .gitignore apropiado

---

### FASE 2: Datos en Tiempo Real 📦 PENDIENTE
> Objetivo: Reemplazar JSON estático con consultas directas a BigQuery.

- [ ] **2.1** Identificar tablas BQ correspondientes a cada KPI del Excel
  - NPS → `ft_customer_experience_nps`
  - CSAT → `ft_customer_experience_csat`
  - Ventas/GMV → `Venta`, `Venta_agg_local_fecha`
  - Market Share → `Market Share`, `MOMS`
  - Total Loss → `Total Loss`
- [ ] **2.2** Crear capa de acceso a datos (`data/bq_client.py`)
- [ ] **2.3** Implementar cache local con SQLite para resiliencia
- [ ] **2.4** Crear queries SQL parametrizadas por período
- [ ] **2.5** Migrar `kpi_data.json` a queries en vivo
- [ ] **2.6** Mantener fallback a JSON si BQ no está disponible

---

### FASE 3: IA Real con Element LLM Gateway 🤖 PENDIENTE
> Objetivo: Reemplazar keyword matching con LLM real vía Pydantic AI.

- [ ] **3.1** Obtener API key de Element LLM Gateway (#element-genai-support)
- [ ] **3.2** Instalar Pydantic AI y configurar agente
- [ ] **3.3** Crear system prompt con contexto de KPIs
- [ ] **3.4** Implementar tools para que el LLM consulte datos
- [ ] **3.5** Agregar generación automática de resumen ejecutivo
- [ ] **3.6** Implementar detección de anomalías
- [ ] **3.7** Mantener fallback a keyword matching si LLM falla

---

### FASE 4: Formulario de Ingreso de KPIs 📝 PENDIENTE
> Objetivo: Que cada responsable ingrese sus KPIs directamente.

- [ ] **4.1** Crear modelo de datos para KPIs manuales (SQLite)
- [ ] **4.2** Crear formulario web por responsable
- [ ] **4.3** Implementar validación de rangos esperados
- [ ] **4.4** Sistema de recordatorios (email/Teams) cuando falta data
- [ ] **4.5** Historial de cambios (quién ingresó qué, cuándo)

---

### FASE 5: Automatización de Reportes 📨 PENDIENTE
> Objetivo: Generar y distribuir reportes automáticamente.

- [ ] **5.1** Generación automática de Scorecard en formato PPT/PDF
- [ ] **5.2** Envío programado por email (integrar con MS Graph)
- [ ] **5.3** Publicación en canal de Teams de la Mesa de Estrategia
- [ ] **5.4** Alertas en tiempo real cuando un KPI cruza umbral crítico

---

### FASE 6: Productivización 🚀 PENDIENTE
> Objetivo: Desplegar como servicio estable para la organización.

- [ ] **6.1** Migrar a FastAPI + HTMX (production-ready)
- [ ] **6.2** Contenedorización con Docker
- [ ] **6.3** Despliegue en infraestructura Walmart (GKE/Cloud Run)
- [ ] **6.4** Autenticación con PingFed SSO
- [ ] **6.5** Tests E2E con Playwright
- [ ] **6.6** Monitoreo y logging

---

## Decisión Clave de Diseño

| Decisión | Elegido | Alternativa | Razón |
|----------|---------|-------------|-------|
| IA Prototipo | Keyword matching | LLM real | Sin política de API key aún |
| Datos | JSON estático | BigQuery | Sin acceso BQ aprobado aún |
| UI | Tailwind CDN | CSS custom | Velocidad de desarrollo |
| Charts | Chart.js CDN | Plotly | Liviano, sin backend |
| Server | Flask | FastAPI | Simplicidad para MVP |
| Storage | JSON file | SQLite | Sin estado mutable aún |
| Ejecución | .bat local | Exe PyInstaller | Simplicidad |
