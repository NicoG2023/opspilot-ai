# OpsPilot AI — guía visual del proyecto

> **Qué es:** una aplicación de investigación de incidentes que intenta convertir datos del incidente y documentación técnica en reportes estructurados y verificables.
>
> **Estado del análisis:** revisión del checkout local `main`, commit `51ac0cc` (2026-12-17). El acceso a GitHub falló por DNS en esta sesión, así que no pude confirmar el estado remoto en tiempo real.

## En un minuto

OpsPilot AI explora una pregunta concreta de **AI Engineering**: ¿añadir recuperación de documentación (RAG) hace que un modelo redacte mejores reportes de incidentes que el mismo modelo sin esa documentación?

El sistema ya incluye API, almacenamiento PostgreSQL, ingesta y búsqueda híbrida de conocimiento, generación de reportes baseline/RAG, una interfaz de demo y un harness de evaluación. La comparación congelada de 30 casos se ejecutó, pero **no demostró la mejora preregistrada**: RAG mejoró 3,33 puntos porcentuales frente a un umbral de 10 puntos. Además, el puntaje principal fue asistido por IA, no una revisión humana ciega confirmatoria.

```mermaid
flowchart LR
    A[Incidente] --> B[API OpsPilot]
    B --> C{Modo de reporte}
    C -->|Baseline| D[LLM + datos del incidente]
    C -->|RAG| E[Recuperar evidencia]
    E --> F[LLM + incidente + evidencia]
    D --> G[Reporte estructurado]
    F --> G
    G --> H[Citas verificadas y pasos sugeridos]
    H --> I[Evaluar contra baseline]
```

## Qué problema intenta resolver

Al investigar una caída, la evidencia suele estar repartida entre runbooks, documentos, logs y datos de despliegues. OpsPilot busca reunir esa información y producir un reporte que ayude a una persona a decidir qué investigar después.

El caso de demostración es un servicio de pagos con respuestas HTTP 503 tras un despliegue. El reporte contempla hipótesis, citas, información faltante y pasos de diagnóstico. Es apoyo al operador: no garantiza la causa raíz ni remedia producción.

## Arquitectura implementada

El diseño actual es un **monolito modular**: una API Python/FastAPI, interfaces de aplicación y adaptadores de infraestructura. PostgreSQL guarda incidentes y documentos; pgvector y búsqueda full-text participan en la recuperación. La UI React tiene un modo demo con datos sintéticos y un modo para conectar con la API local.

```mermaid
flowchart TB
    subgraph Cliente
      UI[Dashboard React + TypeScript\nDemo o API local]
    end
    subgraph Aplicación local
      API[FastAPI\nhealth, incidentes, reportes]
      APP[Contratos de aplicación\nIncidentRepository · ReportGenerator]
      GEN[Adaptador OpenAI\nmodelo fijado · salida Pydantic]
      RET[LocalRetriever]
      ING[DocumentIngestor]
      MCP[MCP demo local\nlogs y despliegues sintéticos]
    end
    subgraph Datos
      DB[(PostgreSQL\nincidentes, documentos y chunks)]
      VEC[(pgvector\nembeddings de chunks)]
      FTS[(PostgreSQL full-text\níndice lexical)]
    end
    subgraph Evaluación
      EV[Runner offline + protocolo congelado]
      CASES[Casos y rúbrica versionados]
    end
    UI -->|HTTP /api| API
    API --> APP
    APP --> DB
    APP --> GEN
    GEN -->|baseline: incidente| LLM[API del proveedor LLM]
    GEN -->|RAG: incidente + evidencia| LLM
    GEN --> RET
    RET --> VEC
    RET --> FTS
    ING -->|chunking + embeddings| VEC
    ING --> DB
    MCP -. proceso local separado; no integrado al flujo de reporte .-> API
    EV --> API
    CASES --> EV
```

> El servidor MCP de demostración y su cliente permiten consultar herramientas sintéticas acotadas. En el código revisado **no forman parte del flujo del generador de reportes**. El blueprint propone workflows agentivos y aprobaciones, pero eso no debe confundirse con la implementación actual.

### Piezas y responsabilidades

| Pieza | Para qué sirve | Estado observado |
|---|---|---|
| FastAPI | Crear/consultar incidentes y pedir reportes; health y readiness | Implementado; acceso por bearer token y scope fijo configurado localmente |
| PostgreSQL + SQLAlchemy + Alembic | Persistir incidentes, documentos y fragmentos | Implementado con migraciones |
| Ingesta | Validar documento, calcular hash, fragmentar y reutilizar embeddings | Implementado; pipeline local |
| Retrieval | Buscar dentro del scope mediante señales vectoriales y lexicales | Implementado en repositorio PostgreSQL; top-k y configuración registrados |
| Generación | Producir esquema de reporte por baseline o RAG | Implementado con proveedor/modelo fijados y validación de referencias |
| Dashboard | Demo sintética o conexión a API local | Implementado como UI de portafolio; no es la base de la evaluación |
| MCP demo | Exponer búsquedas sintéticas de logs y despliegues | Implementado como proceso separado; lectura acotada |
| Evaluación | Comparar pares baseline/RAG y resumir métricas | Runner y protocolo implementados; resultado del run #14 documentado |

## El recorrido de un reporte

```mermaid
sequenceDiagram
    actor Operador
    participant UI as Dashboard
    participant API as FastAPI
    participant Repo as PostgreSQL
    participant R as Retriever
    participant E as Embeddings
    participant L as Modelo LLM

    Operador->>UI: Describe incidente y selecciona baseline o RAG
    UI->>API: POST incidentes/{id}/reports
    API->>Repo: Lee incidente dentro del scope
    alt Baseline
        API->>L: Incidente + esquema/instrucciones
    else RAG
        API->>R: Consulta derivada del incidente
        R->>E: Vectorizar consulta
        R->>Repo: Buscar por similitud y texto, scope acotado
        Repo-->>R: Fragmentos con source/version/locator
        R-->>API: Evidencia recuperada
        API->>L: Incidente + evidencia + esquema/instrucciones
    end
    L-->>API: Reporte estructurado
    API->>API: Rechaza referencias que no estén en evidencia disponible
    API-->>UI: Reporte y metadatos de generación
    UI-->>Operador: Hipótesis, citas y pasos sugeridos
```

## Conceptos de AI Engineering que aparecen aquí

### RAG: recuperación aumentada por generación

RAG agrega evidencia externa al contexto del modelo justo antes de generar una respuesta. En OpsPilot el camino de conocimiento es:

```mermaid
flowchart LR
    D[Documento autorizado] --> H[Hash / versión]
    H --> C[Chunking por secciones]
    C --> EM[Embedding de cada fragmento]
    EM --> S[(PostgreSQL + pgvector + búsqueda textual)]
    Q[Consulta del incidente] --> QE[Embedding de consulta]
    QE --> SR[Recuperación híbrida y ranking]
    S --> SR
    SR --> K[Top-k fragmentos con localizador]
    K --> P[Contexto del prompt]
    P --> M[LLM]
    M --> O[Reporte con citas]
```

La ingesta usa hash del contenido para identificar versiones y reutilizar embeddings de fragmentos equivalentes. La consulta respeta `scope_id`, combina búsqueda semántica y lexical con fusión de rankings y limita el contexto recuperado. Una cita debe corresponder a una identidad de evidencia disponible (`source_id`, versión y localizador); la API falla si se inventa una referencia.

**Qué resuelve y qué no:** RAG puede hacer accesible conocimiento específico y facilitar trazabilidad. No garantiza que la evidencia recuperada sea pertinente, que el modelo razone correctamente ni que una cita respalde de verdad la afirmación. Por eso el retrieval y la corrección del reporte se evalúan por separado.

### Baseline y experimento controlado

El baseline responde con los datos del incidente, sin documentos recuperados. RAG recibe los mismos campos y añade evidencia. El protocolo intenta aislar el tratamiento: misma configuración de generación, modelo, instrucciones, esquema y caso; la diferencia experimental es el contexto recuperado.

```mermaid
flowchart LR
    X[El mismo caso] --> B[Baseline\nincidente → LLM]
    X --> R[RAG\nincidente → retrieval → LLM]
    B --> SB[Puntaje baseline]
    R --> SR[Puntaje RAG]
    SB --> P[Comparación pareada]
    SR --> P
    P --> CI[Intervalo de incertidumbre\n+ umbral preregistrado]
```

La comparación pareada importa porque cada reporte baseline se contrasta con el reporte RAG del mismo caso. El protocolo también mide Recall@5, validez de citas, abstención, tokens, latencia y fallos. Un reporte faltante cuenta como fallo técnico, no como abstención.

### Abstención y calibración

En diagnóstico, decir “no hay evidencia suficiente” puede ser más seguro que completar los vacíos con una causa convincente. OpsPilot mide precisión y recall de abstención y define una puerta: RAG no debe empeorar ambas frente al baseline. El resultado actual también muestra el costo de una política conservadora: sobrerrechazo en casos que sí tenían respuesta.

### Evaluaciones reproducibles / LLMOps

El repo versiona casos, corpus, rúbrica y `protocol.json`. También registra proveedor, modelo, parámetros, prompt/hash, chunking, retrieval, costos estimados y procedimiento de revisión. Esto permite rastrear qué configuración produjo un resultado y evita cambiar el umbral después de ver los puntajes.

Las llamadas reales al proveedor tienen una barrera de costo; el runner incluye una modalidad de estimación offline. Los tests usan proveedor falso. La evaluación no es lo mismo que pruebas unitarias: las pruebas verifican contratos y límites deterministas; la evaluación mide calidad del comportamiento del modelo en un conjunto de casos.

### Citas y salida estructurada

El modelo devuelve un contrato tipado (`IncidentReport`). El esquema ayuda a que la API y la UI reciban campos previsibles. La validación de citas comprueba que cada referencia emitida exista entre las evidencias disponibles. Eso valida **identidad y pertenencia**, no el soporte semántico de cada afirmación: esa calidad necesita una evaluación adicional.

### Límites de herramientas y confianza

El servidor MCP de demo expone únicamente búsquedas sintéticas de logs y despliegues, con argumentos validados y límites. El cliente aplica allowlist, timeout y validación de respuesta. El texto de un modelo, un documento recuperado o una herramienta se trata como entrada no confiable. En el estado revisado no hay workflow agentivo que ejecute remediaciones o escrituras: las aprobaciones humanas y acciones de producción son parte de límites y propuestas futuras.

## Qué dijo la evaluación congelada

El resultado está documentado en [DR-0006](kb/decisions/DR-0006-ai-assisted-scoring-for-issue14.md); el contrato original está en [DR-0005](kb/decisions/DR-0005-rag-evaluation-contracts.md).

| Resultado en 30 casos de prueba sintéticos | Baseline | RAG |
|---|---:|---:|
| Correctitud reportada | 18/30 (60,0 %) | 19/30 (63,3 %) |
| Abstención: precisión | 66,7 % | 69,0 % |
| Abstención: recall | 100 % | 100 % |
| Casos respondibles con abstención excesiva | 10/10 | 9/10 |
| Recall@5 / citas válidas de RAG | — | 100 % / 100 % |

**Diferencia pareada:** +3,33 puntos porcentuales; intervalo bootstrap del 95 %: −6,67 a +13,33 puntos. **Umbral previo:** +10 puntos. No se alcanzó. El scoring fue asistido por IA y no completamente ciego; el resultado es exploratorio, no confirmación mediante evaluador humano independiente. No prueba generalización a incidentes reales ni valor empresarial.

## Qué está hecho y qué sigue abierto

### Implementado en el checkout revisado

- API local para crear y leer incidentes y solicitar reportes.
- Persistencia PostgreSQL, migraciones, scoping y checks de readiness.
- Ingesta Markdown/texto, chunking determinista, embeddings fijados y búsqueda híbrida.
- Estrategias baseline y RAG con reporte tipado, metadatos de ejecución y validación de citas.
- Dataset sintético, conjunto de evaluación, protocolo y runner pareado.
- Dashboard React en modo demo y modo API local.
- Herramientas MCP locales de solo lectura sobre datos sintéticos.
- Tests offline y de integración PostgreSQL en el repositorio.

### No afirmar como terminado

- El objetivo principal —demostrar una mejora mínima de RAG— sigue abierto.
- La puntuación del run #14 no fue la revisión humana ciega preregistrada.
- No hay workflow de investigación agentivo integrado con checkpoints y aprobación de acciones.
- No hay remediación de producción, despliegue AWS operativo ni prueba de adopción empresarial.
- El dashboard no ofrece todas las capacidades del blueprint (por ejemplo, listado persistido, gráficos de evaluación o flujo de aprobación).
- GitHub no se pudo consultar durante esta revisión; la fecha del remoto no queda verificada.

El siguiente paso registrado en `kb/ACTIVE.md` es revisar el experimento de sobrerabstención, ajustar solo con el split de desarrollo y preregistrar una nueva prueba held-out con evaluador humano independiente.

## Mapa rápido del código

| Ruta | Qué buscar |
|---|---|
| `src/opspilot/api.py` | Rutas HTTP, auth, scopes, correlación y contrato de reporte |
| `src/opspilot/application/` | Entidades y contratos independientes de proveedores |
| `src/opspilot/infrastructure/knowledge/` | Chunking, embeddings, ingesta y retrieval |
| `src/opspilot/infrastructure/llm.py` | Adaptador de generación baseline/RAG |
| `src/opspilot/infrastructure/persistence/` | Modelos y repositorios SQLAlchemy |
| `src/opspilot/infrastructure/mcp_demo/` | Cliente, servidor y catálogo MCP sintético |
| `evaluations/` | Protocolo y runner de evaluación |
| `datasets/evaluation/` | Casos, manifiesto y rúbrica |
| `frontend/src/` | Dashboard React |
| `kb/ACTIVE.md` | Objetivo actual, siguientes gates y backlog |
| `docs/PROJECT_BLUEPRINT.md` | Diseño propuesto y roadmap; no prueba de implementación |

## Lecturas útiles

1. [README del repositorio](README.md) — instalación y ejecución local.
2. [Misión y límites](kb/mission/CHALLENGE.md) — qué busca demostrar el proyecto.
3. [Contrato de evaluación RAG, DR-0005](kb/decisions/DR-0005-rag-evaluation-contracts.md) — comparación y umbral.
4. [Resultado del experimento, DR-0006](kb/decisions/DR-0006-ai-assisted-scoring-for-issue14.md) — datos y limitaciones.
5. [Blueprint](docs/PROJECT_BLUEPRINT.md) — propuestas y roadmap de mayor alcance.

---

**Idea central:** OpsPilot ya es una base técnica funcional para experimentar con reportes de incidentes fundamentados en evidencia. La pregunta de investigación sigue abierta: con el experimento disponible, RAG todavía no ha demostrado la mejora exigida.
