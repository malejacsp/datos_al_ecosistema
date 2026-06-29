# Alerta Temprana de Deserción en Educación Superior — *Datos al Ecosistema 2026*

Sistema de **predicción y priorización de la tasa de deserción por Institución de
Educación Superior (IES)** en Colombia, construido sobre datos abiertos del
**SNIES / Ministerio de Educación**. Combina un modelo de Machine Learning
auditado (XGBoost, sin *data leakage*) con una aplicación web Django de producción
que lo sirve y lo hace accionable para la toma de decisiones de política pública.

> Concurso **MinTIC "Datos al Ecosistema 2026 / IA para Colombia"**, eje educación.
> Criterios del jurado: **impacto público, escalabilidad y uso estratégico/ético del dato.**

---

## 1. El problema

La deserción en educación superior es un problema estructural de Colombia:
**aproximadamente 1 de cada 3 estudiantes que ingresan no culmina** sus estudios, y
la deserción le cuesta al país **al menos $2,8 billones al año** (LEE–Javeriana).
Hoy la gestión es **reactiva**: se actúa cuando el estudiante ya abandonó.

**Nuestra propuesta:** pasar de una gestión reactiva a una **activa**, dando a las
secretarías de educación y a las IES **~1 año de antelación** para priorizar
intervenciones de retención donde más se necesitan.

## 2. Los datos

- Fuente: **SNIES** (Sistema Nacional de Información de la Educación Superior, MEN),
  publicado en datos.gov.co. Series históricas de matrícula y deserción por IES.
- Universo: **277 IES** aptas (series consecutivas de ≥ 20 períodos sin huecos).
- Variable objetivo: `tasa = (DESERTORES / MATRICULADOS) × 100`, acotada a `[0, 100]`.
- **Sin PII de personas naturales:** el dato es agregado por IES / programa / período
  (conteos), nunca individual.

> Los datos crudos pesados (CSV de matrícula, ~104 MB) **no se versionan** en este
> repositorio (se obtienen del portal del SNIES). Aquí sólo viven artefactos livianos:
> el modelo (`ml_models/model_xgb.json`), sus categorías (`ml_models/cat_categories.json`)
> y el consolidado por IES (`data/df_forecast_raw.csv`).

## 3. El modelo (auditado, sin *leakage*)

Modelo **XGBoost** con 9 *features* (4 *lags* de la tasa + semestre + carácter, origen,
departamento y municipio) que predice la tasa del semestre siguiente. Se auditó y se
corrigieron dos fugas de datos que invalidaban la métrica original:

- **C1 — Selección de hiperparámetros con *leakage*:** Optuna optimizaba sobre el
  conjunto de *test*. Corregido: la optimización ahora usa **validación**, y el *test*
  se mide una sola vez.
- **C2 — Horizonte t+2 sin forecast recursivo:** corregido con **forecast recursivo**
  (la predicción de t+1 se reinyecta como *lag* para t+2), sin usar la tasa real
  intermedia. La app implementa esta misma lógica en `PredictorService.predecir_horizonte`,
  de modo que el t+2 servido es honesto.

El modelo se sirve en **formato nativo XGBoost (JSON)**, no *pickle*: no ejecuta código
al cargarse (sin riesgo de deserialización) y es portable entre versiones
(`xgboost==3.3.0`, pineado).

## 4. Métricas honestas

Quitar el *leakage* **subió** el error agregado (de un 9.48 irreproducible a un 10.14
honesto), pero el valor real del modelo es la **priorización**, no el error promedio:

| Vista | Resultado | Lectura |
|-------|-----------|---------|
| Test agregado (honesto) | **RMSE 10.14 / MAE 4.31** | desempeño real, reproducible |
| Por horizonte | t+1: 11.16 · t+2: 10.49 | **gana** a la persistencia en ambos |
| Baseline persistencia | RMSE 10.07 | rival fuerte (el modelo aporta en ranking) |
| **Ranking / priorización** | **Spearman 0.872 · Precision@50 0.74** | **ordena muy bien** las IES |
| Riesgo (≥ p75) | Precision 0.94 / Recall 0.43 | si marca riesgo, acierta 94% |
| Backtesting (4 cortes) | modelo **7.52 ± 1.60** vs persist. 8.33 ± 1.94 | robusto (gana en 3 de 4) |

> **Honestidad metodológica.** Preferimos un 10.14 reproducible a un 9.48 inflado que
> se desmonta en una revisión. El modelo **prioriza** de forma confiable: ese es su valor.

### Uso responsable

El modelo es **muy confiable para universidades** (MAE ≈ 1.7 pp) y **menos confiable
para instituciones técnicas profesionales** (MAE ≈ 21.6 pp); en esas IES las
predicciones deben tomarse con cautela. Las predicciones **priorizan**; no sustituyen
el juicio de la secretaría de educación.

### Limitación conocida (declarada)

En el dato de origen existen tasas anómalas (denominador de matriculados ≈ 1 que dispara
la tasa). Hoy se acotan con un *clip* `[0, 100]`. El **saneamiento en origen** (excluir
denominadores muy pequeños antes de calcular la tasa) está planificado pero **pendiente**;
hasta entonces, esta limitación se documenta de forma transparente.

## 5. Demo — cómo correr

### Con Docker (recomendado)

```bash
cp .env.example .env       # editar: SECRET_KEY propia, credenciales de Postgres, DEBUG
make up                    # levanta Postgres + web (gunicorn)
make migrate               # aplica migraciones
# abrir http://localhost:8001
```

### Local (sin Docker)

```bash
python -m venv .venv && . .venv/Scripts/activate   # (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
# .env sin POSTGRES_* usa SQLite automaticamente (dev)
python manage.py migrate
python manage.py runserver
```

### Tests

```bash
make test            # con Docker
python manage.py test    # local (usa SQLite)
```

## 6. Arquitectura

```
Navegador  ──>  views (HTTP)  ──>  services (PredictorService)  ──>  providers (ModelProvider, singleton)  ──>  model_xgb.json
                                        │
                                        └──>  Postgres (historial de predicciones)
```

App Django por capas (vistas → servicios → proveedores → modelo), DTOs, *signals*
para logging desacoplado, persistencia en Postgres, Docker y frontend Bootstrap 5 +
Chart.js. El modelo de ML entra como artefacto versionado liviano.

## 7. Equipo

Proyecto desarrollado en equipo para el concurso **Datos al Ecosistema 2026**:

- **Jhonatan Piedrahíta** — modelado inicial y pipeline de datos (EDA, dataset, XGBoost).
- **Mar (malejacsp)** — aplicación web Django de producción (arquitectura por capas,
  Docker, frontend).
- **Fernando Vega** — auditoría técnica, corrección del *data leakage* (C1/C2),
  evaluación honesta (baselines, ranking, SHAP, conformal, backtesting) e integración
  de la fusión modelo ↔ aplicación.

## 8. Reproducibilidad

- Dependencias **pineadas** (`requirements.txt`); `xgboost==3.3.0` es la versión del
  artefacto del modelo.
- Semilla fija (`seed=42`) en el entrenamiento del modelo.
- El modelo servido es **el corregido sin leakage** (hiperparámetros de Optuna),
  persistido en formato nativo.

## Licencia

MIT — ver [LICENSE](LICENSE).
