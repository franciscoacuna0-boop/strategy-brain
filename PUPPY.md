# PUPPY.md — Strategy Brain

## Proyecto
**Strategy Brain** es un prototipo local para la Mesa de Estrategia de Negocios
de Walmart Chile. Permite consultar KPIs estratégicos de la compañía a través
de un dashboard interactivo y un chat simulado con IA (keyword matching).

## Contexto de Negocio
La Mesa de Estrategia reúne a los ejecutivos más senior de Walmart Chile
(~54.000 asociados). Hoy recopilan KPIs a mano vía correo electrónico:
alguien pregunta "¿cuánto dio el NPS en enero?", otro busca en Power BI,
otro en un Excel, y se arma un reporte artesanal con riesgo de error humano.

**Strategy Brain** automatiza ese flujo:
1. Extrae datos de los Excel fuente (QBR & Strategy, Dashboard KRs)
2. Los sirve en un dashboard visual con colores Walmart
3. Permite consultas en lenguaje natural vía chat simulado
4. Todo corre 100% local, sin dependencias de LLM ni servidores externos

## Estado Actual
- **Fase**: Prototipo local (MVP para vender el concepto)
- **Stack**: Python 3.13 + Flask + Tailwind CDN + Chart.js
- **IA**: Simulada con keyword matching (sin LLM)
- **Datos**: Extraídos de Excel → JSON estático

## Fase Futura (post-aprobación)
- Conectar a BigQuery para datos en tiempo real
- Integrar Element LLM Gateway para chat con IA real (Pydantic AI)
- Automatizar envío de reportes por correo/Teams
- Formulario para que responsables ingresen sus KPIs
- Alertas automáticas cuando un KPI sale de rango

## Convenciones
- **Python**: 3.13+, tipado estricto, docstrings en cada función
- **Estilo**: Walmart brand colors (blue.100 #0053e2, spark.100 #ffc220)
- **WCAG**: 2.2 Level AA para accesibilidad
- **Testing**: E2E con Playwright cuando escale
- **Venv**: uv con --index-url de Artifactory Walmart

## Estructura del Repo
Ver [ARCHITECTURE.md](ARCHITECTURE.md) para detalle completo.

## Cómo Ejecutar
```bash
# Opción 1: Doble click en Strategy_Brain.bat
# Opción 2: Desde terminal
cd strategy_brain
.venv\Scripts\activate
python app.py
```
El servidor arranca en http://127.0.0.1:5090 y abre el browser automáticamente.

## Owner
- **Responsable**: Francisco Acuña (f0a00je)
- **Área**: Estrategia Operativa, Walmart Chile
- **Workspace PBI**: PBI_WIC_PRD
