# Resumen de insights — Análisis socioeconómico complementario al modelo de deserción

Este documento resume los hallazgos de los 3 notebooks exploratorios en `graficas/`, pensados para complementar el modelo de forecast (`entrenamiento_csv/model.ipynb`) con contexto socioeconómico que el modelo **no tiene como feature** a nivel de IES. El objetivo es que esta información se pueda llevar al tablero/app como narrativa de apoyo, no como input directo del modelo.

---

## Metodología común a los 3 análisis

Todos los CSV de origen (`sex_ing_nopersonas.csv`, `sex_programa.csv`, `icetex.csv`) vienen en formato ancho del SNIES/MEN (una columna por período `1998-1`...`2024-2`, con una fila `TIPO` = `DESERTORES` y otra `TIPO` = `MATRICULADOS`). El procesamiento en cada notebook sigue el mismo patrón:

1. Carga y exploración de categorías (incluyendo conteo de valores "Sin información").
2. Conversión de ancho a largo (`melt`).
3. Pivot para obtener `DESERTORES` y `MATRICULADOS` por combinación de categorías + período.
4. **Cálculo de `tasa = (DESERTORES / MATRICULADOS) × 100`, acotada a [0, 100]** — mismo criterio de corrección de artefactos que se usa en el dataset del modelo (`dataset.ipynb`).
5. **Agregación ponderada antes de graficar:** las tasas de los pasos anteriores quedan a un grano muy fino (p. ej. sexo × estrato × ingreso × periodo), con celdas de tamaños muy distintos. Graficar el promedio simple de esas tasas (lo que hace `seaborn.barplot` por defecto) le da el mismo peso a una celda con 2 matriculados que a una con 10,000, sesgando el resultado hacia el ruido de los grupos chicos. La corrección — aplicada en los 3 notebooks vía la función `tasa_ponderada()` — es sumar `DESERTORES` y `MATRICULADOS` primero y calcular la tasa sobre esos totales (`sum/sum`), no promediar tasas ya calculadas.

**Nota de calidad de dato:** en todos los datasets, la categoría "Sin información" tiene un peso relevante (no se eliminó, se dejó marcada como categoría visible) — es en sí misma un hallazgo: una parte importante de los registros de deserción no tiene contexto socioeconómico/financiero reportado, lo cual condiciona qué tan generalizables son las demás conclusiones.

---

## 1. Género, estrato e ingreso familiar (`genero_estrato.ipynb`)

**Fuente:** `sex_ing_nopersonas.csv` — sexo, ingreso familiar, número de personas en el hogar, estrato.

- **Estrato e ingreso SÍ muestran relación con la tasa de deserción, en la dirección esperada** (con la tasa ponderada `sum(DESERTORES)/sum(MATRICULADOS)`, no el promedio simple de tasas por celda — ver nota metodológica arriba). Estrato 1 ≈ 12.3% vs. Estrato 6 ≈ 7.5%: hay un gradiente descendente moderado al subir de estrato.
- Ingreso familiar muestra el mismo patrón esperado (no contraintuitivo): "15 o más salarios mínimos" ≈ 9.2%, más bajo que "menos de un salario mínimo" ≈ 12.8%.
- **Sexo:** Hombres con tasa ponderada mayor que mujeres (~12.8% vs ~10.8%) — la dirección se mantiene igual que con el cálculo sin ponderar, solo cambia la magnitud.
- **Conclusión para el tablero:** estrato e ingreso sí aportan señal (a menor estrato/ingreso, mayor riesgo), aunque la magnitud del gradiente es moderada (4-5 puntos porcentuales entre extremos) — bastante menor que el efecto de ICETEX o nivel de formación. Vale la pena mostrarlos como contexto secundario, pero el cálculo debe hacerse siempre con tasa ponderada por matriculados, nunca promediando tasas de celdas pequeñas.

> **Corrección (revisión posterior):** la versión original de este análisis concluía que estrato e ingreso "no correlacionan" e incluso que el patrón era "contraintuitivo" (mayor ingreso → igual o mayor deserción). Esa conclusión era un artefacto del método de cálculo (promedio simple de tasas por celda, sin ponderar por tamaño de cada grupo). Al recalcular ponderando por matriculados, el patrón se invierte y coincide con la intuición de negocio: a menor estrato/ingreso, mayor riesgo de deserción.

## 2. Sexo, núcleo académico y nivel de formación (`sex_programa.ipynb`)

**Fuente:** `sex_programa.csv` — sexo, núcleo (área de conocimiento, 57 categorías), nivel de formación.

- **El nivel de formación sí marca una diferencia fuerte (se mantiene con tasa ponderada):** `FORMACION TECNICA PROFESIONAL` (~25.8%) y `TECNOLOGICA` (~14.9%) tienen tasas notablemente más altas que `UNIVERSITARIA` (~9.8%).
- **Sexo:** Hombres ~12.8% vs Mujeres ~10.8% (ponderado) — mismo patrón que en el dataset anterior.
- **Núcleos con mayor deserción** (ponderado, filtrando a núcleos con ≥1000 matriculados acumulados para evitar ruido de muestras chicas): Ingeniería de Sistemas/Telemática (~16.2%), Filosofía/Teología (~15.6%), Matemáticas/Estadística (~15.2%), Agronomía (~15.2%), Publicidad (~15.0%).
- **Núcleos con menor deserción** (mismo filtro): Nutrición y Dietética (~4.6%), Medicina (~4.6%), Enfermería (~6.2%), formación militar/policial (~6.7%), Bacteriología (~7.2%).
- **Conclusión para el tablero:** el nivel de formación (técnica/tecnológica vs. universitaria) es un mejor candidato de segmentación que el estrato socioeconómico — esto se mantiene tras la corrección de ponderación.

> **Corrección (revisión posterior):** el ranking de núcleos académicos cambió de forma notable al pasar de promedio simple a tasa ponderada + filtro de tamaño mínimo de muestra. Varios núcleos del ranking original (p. ej. Ingeniería Administrativa como "el peor") eran producto de pocas observaciones con tasas extremas, no un patrón real. El filtro de ≥1000 matriculados acumulados es necesario antes de destacar cualquier núcleo específico en el tablero.

## 3. Financiación ICETEX (`icetex.ipynb`)

**Fuente:** `icetex.csv` — créditos académicos (`ACADE`), créditos financieros/subsistencia (`FINAN`), créditos de continuidad (`CI_RECI`).

- **Hallazgo más fuerte de los 3 análisis (se mantiene y se refuerza con tasa ponderada):** a más créditos académicos o financieros recibidos, **menor** tasa de deserción.
  - Sin ningún crédito ICETEX: tasa ponderada ~15.2%.
  - Con algún crédito ICETEX: tasa ponderada ~7.6%.
  - Por categoría de ACADE: "Ninguno" ~13.2% → "1 a 3" ~7.8% → "4 a 6" ~3.1% → "Más de 7" ~2.1% — caída sostenida y aún más marcada que con el cálculo sin ponderar.
- **`CI_RECI` (créditos de continuidad) muestra la relación inversa** (más créditos → más deserción, de 4.2% a 8.1%). La definición exacta de esta variable no está documentada en el repo (no hay diccionario de datos SNIES/ICETEX) — probablemente mide renovaciones otorgadas después de alguna interrupción, lo cual explicaría que correlacione con más riesgo en vez de menos. **Importante: no presentar este hallazgo sin esa aclaración**, porque a simple vista parece contradecir el de ACADE/FINAN.
- **Conclusión para el tablero:** el acceso a financiación ICETEX (créditos académicos/de subsistencia) es la variable con relación más clara y consistente con la deserción de las 3 fuentes exploradas — más fuerte que estrato, ingreso o género.

---

## Qué llevar al tablero (propuesta de prioridad)

1. **Gráfico ICETEX "con vs. sin crédito"** — el hallazgo más contundente y fácil de comunicar a una secretaría de educación (financiación reduce deserción a más de la mitad).
2. **Tasa por nivel de formación** (técnica/tecnológica vs. universitaria) — segunda variable más explicativa.
3. **Nota de transparencia de datos** — % de registros sin estrato/ingreso/sexo reportado, para que el tablero no sobrevenda conclusiones sobre datos incompletos.
4. Estrato, ingreso familiar y núcleo académico como gráficos secundarios — la relación con estrato/ingreso es real pero moderada (4-5 puntos porcentuales entre extremos), bastante menor que el efecto de ICETEX o nivel de formación, así que conviene presentarla como contexto, no como hallazgo principal.

## Pendiente / próximos pasos

- Confirmar con el equipo o la fuente SNIES/ICETEX la definición exacta de `CI_RECI`.
- Validar tamaño de muestra de los núcleos académicos con tasas extremas antes de destacarlos en el tablero (ya aplicado un filtro de ≥1000 matriculados acumulados en `sex_programa.ipynb`, pero conviene revisar si ese umbral es el adecuado).
- Evaluar si alguna de estas variables (en particular `ACADE`/`FINAN`) podría agregarse a nivel IES como feature del modelo de forecast (actualmente el modelo no tiene visibilidad de financiación estudiantil).
- **Toda gráfica o tabla agregada nueva en este proyecto debe usar tasa ponderada (`sum(DESERTORES)/sum(MATRICULADOS)`, vía la función `tasa_ponderada()` ya definida en los 3 notebooks), nunca el promedio simple de tasas por celda — este fue el error que invirtió la conclusión de estrato/ingreso en la primera versión de este análisis.
