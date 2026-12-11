# OpsPilot AI

> **Agentic AI Platform for IT Support and Incident Resolution**  
> Documento maestro de producto, arquitectura, aprendizaje y ejecución mediante Agentic Engineering.  
> **Versión:** 0.1 · **Estado:** propuesta de diseño, pendiente de implementación · **Fecha:** 2026-12-10

---

## 0. Cómo utilizar este documento

Este archivo es la fuente inicial de verdad para construir OpsPilot AI. Está pensado para incorporarse al repositorio como `docs/PROJECT_BLUEPRINT.md` y para orientar a un agente de programación como Codex. No describe una aplicación que ya exista ni acredita competencias todavía no adquiridas.

El proyecto persigue dos objetivos inseparables:

1. **Construir un sistema de IA aplicado:** un asistente de investigación de incidentes que combina RAG, modelos de lenguaje, herramientas, workflows agentivos, evaluación, seguridad y operación cloud.
2. **Practicar Agentic Engineering como metodología de construcción:** diseñar el contexto que reciben los agentes, descomponer el trabajo, definir contratos y criterios de aceptación, ejecutar cambios de forma incremental y verificar resultados mediante pruebas y revisión humana.

La meta profesional es generar evidencia real y demostrable para candidaturas de Junior AI Engineer, Applied AI Engineer, Generative AI Engineer y, de manera complementaria, AI/ML Engineer, Backend Engineer y Cloud Engineer. Un proyecto personal no equivale a experiencia profesional en IA ni garantiza una puntuación determinada en Career Ops.

**Convenciones:** el código, los identificadores, los commits y el README público se redactarán preferiblemente en inglés; este documento de planificación está en español. Las decisiones marcadas como propuestas podrán revisarse mediante un Decision Record. Las métricas y cantidades objetivo no representan resultados obtenidos.

### Índice

- [1. Visión, motivación y objetivos](#1-visión-motivación-y-objetivos)
- [2. Alcance y experiencia de usuario](#2-alcance-y-experiencia-de-usuario)
- [3. Requisitos del producto](#3-requisitos-del-producto)
- [4. Arquitectura](#4-arquitectura)
- [5. Stack y decisiones tecnológicas](#5-stack-y-decisiones-tecnológicas)
- [6. Datos, interfaces y contratos](#6-datos-interfaces-y-contratos)
- [7. RAG y LLM Engineering](#7-rag-y-llm-engineering)
- [8. Agentic AI, herramientas y MCP](#8-agentic-ai-herramientas-y-mcp)
- [9. Seguridad y fiabilidad](#9-seguridad-y-fiabilidad)
- [10. Evaluación y LLMOps](#10-evaluación-y-llmops)
- [11. Machine Learning tradicional](#11-machine-learning-tradicional)
- [12. Infraestructura y AWS](#12-infraestructura-y-aws)
- [13. Agentic Engineering: metodología obligatoria](#13-agentic-engineering-metodología-obligatoria)
- [14. Estructura del repositorio](#14-estructura-del-repositorio)
- [15. Estrategia de pruebas y CI](#15-estrategia-de-pruebas-y-ci)
- [16. Roadmap por incrementos](#16-roadmap-por-incrementos)
- [17. Evidencia de aprendizaje y portafolio](#17-evidencia-de-aprendizaje-y-portafolio)
- [18. Backlog inicial y riesgos](#18-backlog-inicial-y-riesgos)
- [19. Prompt inicial para Codex](#19-prompt-inicial-para-codex)
- [20. Criterios de cierre del proyecto](#20-criterios-de-cierre-del-proyecto)
- [Anexos. Plantillas operativas](#anexos-plantillas-operativas)

---

## 1. Visión, motivación y objetivos

### 1.1 Problema

Los equipos de soporte e ingeniería investigan incidentes consultando runbooks, documentación, registros, métricas, despliegues anteriores y tickets. La información está dispersa, puede estar desactualizada y no siempre es suficiente para formular un diagnóstico.

OpsPilot AI ayuda a organizar la investigación, recuperar evidencia relevante, consultar herramientas con permisos explícitos y producir un reporte verificable. No sustituye al responsable del incidente ni ejecuta cambios peligrosos en producción.

### 1.2 Propuesta de valor

> Transformar una descripción de incidente en un reporte de investigación sustentado en evidencia, con hipótesis, pasos de diagnóstico y acciones propuestas que un humano puede revisar y aprobar.

Usuarios objetivo: ingenieros de software, SRE, operadores y personal de soporte técnico. En el portafolio se utilizará un entorno de demostración con documentación pública autorizada y datos sintéticos; no se afirmará que existe adopción empresarial real.

### 1.3 Diferenciadores

- Recuperación de conocimiento con referencias verificables, no respuestas libres sin fundamento.
- Agentes con estado, herramientas acotadas, presupuestos y reglas de terminación.
- Aprobación humana antes de efectos externos y trazabilidad de decisiones.
- Comparación experimental entre LLM sin RAG, RAG y Agentic RAG.
- Observabilidad de calidad, latencia, tokens y costos.
- Desarrollo reproducible mediante Agentic Engineering, con artefactos de planificación, pruebas y revisión.

### 1.4 Objetivos profesionales

| Brecha de evidencia | Resultado que debe producir OpsPilot AI |
|---|---|
| Python | Backend Python tipado, asíncrono y probado; scripts de evaluación y ML |
| FastAPI | API versionada, validación, autenticación, errores y contratos |
| LLM Engineering | Integración directa con proveedor, structured outputs, streaming y gestión de fallos |
| RAG | Ingestión, chunking, embeddings, búsqueda híbrida, reranking, citas y abstención |
| Agentes | LangGraph, tool calling, persistencia, límites y reanudación |
| MCP | Servidor y cliente con herramientas reales de demostración, permisos y pruebas |
| Evaluación | Dataset etiquetado, baselines, experimentos y métricas reproducibles |
| LLMOps | Trazas, costos, latencia, regresiones, versionado de prompts y modelos |
| Seguridad | Prompt injection, aislamiento de datos, permisos y approval gates |
| Cloud | Despliegue verificable en AWS, IaC, IAM, secretos y presupuesto |
| ML clásico | Clasificador supervisado con evaluación y comparación de baselines |
| Agentic Engineering | Contexto versionado, tareas, gates, revisión humana y evidencia de cambios |

El proyecto complementa FundTransfer Engine (Java, sistemas distribuidos y finanzas) y Bill Reminder (Rust, GCP e infraestructura). No intenta repetirlos ni reemplazarlos.

## 2. Alcance y experiencia de usuario

### 2.1 Caso principal de demostración

Un operador reporta: `Payment service returns HTTP 503 after a deployment`.

1. Registra el incidente e indica servicio, entorno y síntomas conocidos.
2. OpsPilot clasifica el incidente y recupera runbooks y documentación.
3. El agente consulta herramientas de solo lectura para revisar logs sintéticos, estado del servicio y despliegues.
4. Contrasta las hipótesis con evidencia; identifica datos faltantes o contradictorios.
5. Genera un reporte estructurado con citas, hipótesis, limitaciones y pasos recomendados.
6. Opcionalmente propone crear un ticket de seguimiento en un sistema de demostración. El usuario revisa el contenido y aprueba o rechaza la acción.
7. La aplicación registra el resultado, las trazas de ejecución, las fuentes utilizadas y las métricas.

**Resultado esperado:** un diagnóstico asistido, no una garantía de causa raíz. Si la evidencia no permite concluir que el problema es, por ejemplo, un pool de conexiones, el agente debe indicarlo y solicitar información adicional.

### 2.2 Alcance por versiones

| Alcance | Qué incluye | Qué deja fuera |
|---|---|---|
| MVP — Core RAG | API, base documental, RAG con citas, reporte de incidente, evaluación básica | Herramientas con escritura, múltiples modelos, ML clásico, AWS obligatorio |
| V1 — Agentic Investigation | LangGraph, herramientas de lectura, MCP, checkpoints, aprobación de ticket simulado, evaluación y seguridad | Remediación automática de producción, multiagente complejo |
| V1.1 — Portfolio | AWS/Bedrock, dashboard React, experimentos, documentación y demo, clasificador ML | Infraestructura empresarial de alta disponibilidad y operación 24/7 |
| Futuro opcional | Integraciones reales autorizadas, multiusuario avanzado, herramientas adicionales | Cualquier expansión sin una necesidad demostrada |

El MVP debe poder ejecutarse localmente y generar valor antes de que exista el dashboard. La UI no debe bloquear el desarrollo de RAG ni de las evaluaciones.

### 2.3 No objetivos

- Entrenar un LLM desde cero o hacer fine-tuning sin una hipótesis y dataset que lo justifiquen.
- Crear un chatbot genérico o envolver únicamente una API de modelos.
- Ejecutar comandos de shell arbitrarios, reiniciar servicios reales o modificar infraestructura por decisión autónoma de un modelo.
- Procesar datos privados de empleadores o credenciales reales en la demo.
- Añadir Kubernetes, múltiples agentes, una segunda base vectorial o frameworks redundantes únicamente por palabras clave.
- Prometer exactitud absoluta, alta disponibilidad empresarial o impacto comercial no medido.

## 3. Requisitos del producto

### 3.1 Requisitos funcionales

| ID | Requisito | Prioridad | Criterio observable |
|---|---|---|---|
| FR-01 | Crear y consultar incidentes | P0 | Persistencia, ID, validación y estados accesibles por API |
| FR-02 | Registrar fuentes y versiones documentales | P0 | Cada documento conserva origen, versión/hash y metadata |
| FR-03 | Ingestar Markdown, texto y PDF autorizado | P0 | Extracción, chunking, embeddings y reingestión sin duplicación accidental |
| FR-04 | Consultar la base de conocimiento | P0 | Devuelve fragmentos pertinentes con fuente y ubicación |
| FR-05 | Generar reporte fundamentado | P0 | Salida estructurada, citas válidas y abstención cuando no hay evidencia |
| FR-06 | Comparar respuestas con y sin RAG | P0 | Mismos casos y configuración registrada |
| FR-07 | Ejecutar workflow agentivo persistente | P0 V1 | Enrutamiento, tool calls, checkpoints y terminación acotada |
| FR-08 | Consultar herramientas de diagnóstico | P0 V1 | Logs, despliegues y estado simulados, con esquemas y autorización |
| FR-09 | Consumir herramientas MCP | P0 V1 | Descubrimiento/uso de herramientas permitidas y pruebas de integración |
| FR-10 | Solicitar aprobación humana | P0 V1 | Ninguna creación de ticket se ejecuta antes de aprobación válida |
| FR-11 | Registrar trazas de investigación | P0 V1 | Correlación por run ID, estados, herramientas, fuentes, errores, métricas |
| FR-12 | Ejecutar evaluaciones repetibles | P0 | Dataset versionado y reporte por configuración |
| FR-13 | Visualizar investigación | P1 | Dashboard para incidentes, evidencias y aprobaciones |
| FR-14 | Clasificar incidentes con ML clásico | P1 | Modelo reproducible y comparación contra baseline/LLM |
| FR-15 | Comparar proveedores LLM | P1 | Adaptadores con capacidades explícitas y resultados medidos |
| FR-16 | Desplegar en AWS | P1 | Infraestructura versionada, smoke test, presupuesto y teardown |

### 3.2 Requisitos no funcionales

- **Reproducibilidad:** instalación y pruebas documentadas desde un checkout limpio; dependencias bloqueadas; datos de demostración versionados o generados con semillas.
- **Fiabilidad:** timeouts, retries limitados con backoff para operaciones seguras, manejo de 429/5xx, idempotencia de ingestión y acciones con efectos.
- **Seguridad:** autenticación, autorización por ámbito, validación de entrada y salida, secretos fuera del repositorio, aislamiento documental.
- **Observabilidad:** IDs de correlación, logs estructurados, métricas y trazas; no registrar secretos ni contenido sensible por defecto.
- **Costos:** límites por ejecución, tokens, iteraciones, concurrencia y gasto cloud; reporte de consumo.
- **Calidad:** separación clara entre código de negocio, adaptadores de modelos, herramientas y persistencia; pruebas automatizadas para invariantes críticos.
- **Portabilidad:** local con Docker Compose; despliegue cloud reproducible; no depender del dashboard para probar el core.
- **Accesibilidad y UX:** estados claros, citas navegables, cancelación y diferenciación visible entre hipótesis, hechos y acciones pendientes.

## 4. Arquitectura

### 4.1 Enfoque inicial

Comenzar con un **monolito modular Python** y un proceso worker solo cuando la ingestión o las evaluaciones lo requieran. No comenzar con microservicios distribuidos. El objetivo es estudiar sistemas de IA, no gastar el primer mes en complejidad de infraestructura.

Se recomienda separación de dominio, aplicación, puertos/adaptadores e infraestructura. Las dependencias externas (LLM, vector store, tools, traces) se encapsulan detrás de interfaces pequeñas que respondan a necesidades concretas. No crear abstracciones genéricas sin una segunda implementación o prueba que las justifique.

### 4.2 Diagrama de componentes

```mermaid
flowchart TD
    UI[React / TypeScript dashboard] --> API[FastAPI: incidentes, documentos, runs]
    API --> APP[Application services]
    APP --> INC[(PostgreSQL: incidentes y checkpoints)]
    APP --> WF[LangGraph workflow]
    APP --> ING[Ingestion pipeline / worker opcional]
    ING --> EMB[Embedding adapter]
    EMB --> VDB[(PostgreSQL + pgvector)]
    WF --> RET[Retrieval: semantic + lexical + rerank]
    RET --> VDB
    WF --> LLM[LLM adapter: OpenAI / Bedrock]
    WF --> POLICY[Tool policy / authorization]
    POLICY --> MCP[MCP client + allowlist]
    MCP --> TOOLS[Demo MCP server: logs, deployments, status, tickets]
    WF --> APPROVAL[Human approval gate]
    APPROVAL --> API
    APPROVAL --> POLICY
    WF --> REPORT[Structured incident report + citations]
    REPORT --> APP
    API --> OBS[Tracing / metrics / Langfuse]
    WF --> OBS
    ING --> OBS
    EVAL[Evaluation runner: pytest / Ragas / custom] --> APP
    EVAL --> OBS
```

El grafo representa dependencias lógicas, no necesariamente procesos independientes. La frontera MCP puede ejecutarse separadamente; la escritura en tickets se mantiene deshabilitada hasta que exista el mecanismo de aprobación. Langfuse puede ser externo o local según costo y necesidades de privacidad.

### 4.3 Flujo de investigación

```mermaid
stateDiagram-v2
    [*] --> Received
    Received --> Classified
    Classified --> EvidenceRetrieval
    EvidenceRetrieval --> Investigating
    Investigating --> Investigating: herramienta permitida y presupuesto disponible
    Investigating --> DraftReport: evidencia suficiente
    Investigating --> NeedsInformation: evidencia insuficiente o límite alcanzado
    Investigating --> Failed: fallo no recuperable
    Investigating --> Cancelled: cancelación
    DraftReport --> AwaitingApproval: propone acción con efecto
    DraftReport --> Completed: reporte sin acción
    AwaitingApproval --> ExecutingAction: aprobación válida
    AwaitingApproval --> Completed: rechazo o expiración sin efecto
    AwaitingApproval --> Cancelled: cancelación
    ExecutingAction --> Completed: efecto registrado
    ExecutingAction --> NeedsInformation: resultado ambiguo, reconciliar
    ExecutingAction --> Failed: fallo definitivo
    NeedsInformation --> [*]
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
```

Las transiciones se aplican a la entidad `investigation_run`, no al estado operativo del incidente externo. Un run completado no significa que el incidente esté resuelto.

### 4.4 Límites del sistema

- La salida del modelo es información no confiable hasta validarse.
- Las herramientas no reciben autoridad del texto generado por un LLM.
- La base de conocimiento y los resultados de herramientas son evidencia, no instrucciones del sistema.
- Las acciones de escritura pasan por un ejecutor determinista que valida permisos, aprobación, argumentos y claves de idempotencia.
- La traza de ejecución registra estados, decisiones observables y referencias; no necesita almacenar ni exponer razonamiento privado del modelo.

## 5. Stack y decisiones tecnológicas

| Capa | Elección inicial | Motivo / límite |
|---|---|---|
| Lenguaje | Python, versión estable compatible con dependencias | Estándar práctico para Applied AI; validar compatibilidad antes de fijar versión |
| Dependencias | uv + `pyproject.toml` + lockfile | Entorno reproducible |
| API | FastAPI, Pydantic | Contratos tipados y API OpenAPI |
| Persistencia | PostgreSQL, SQLAlchemy, Alembic | Datos relacionales y migraciones |
| Vector store | pgvector | Reutilizar PostgreSQL y estudiar recuperación vectorial |
| Búsqueda lexical | PostgreSQL full-text search | Baseline y búsqueda híbrida sin otro servicio obligatorio |
| LLM inicial | SDK directo de OpenAI API o proveedor compatible elegido y registrado en un Decision Record | Aprender primitivas de inferencia antes de frameworks |
| Segundo LLM | Amazon Bedrock | Comparación de proveedores y práctica AWS; validar modelos y región |
| Embeddings | API de embeddings o Sentence Transformers | Elegir con experimento de calidad/costo; registrar modelo y dimensión |
| Orquestación | LangGraph; LangChain solo en componentes justificados | Estado, transiciones, herramientas, checkpoints, interrupts |
| MCP | SDK Python oficial; cliente y servidor | Protocolo real, no solo simulación de nombres de herramientas |
| Evaluación | pytest, métricas propias, Ragas opcional | Separar invariantes deterministas de evaluación semántica |
| Observabilidad IA | Langfuse o alternativa compatible, con OpenTelemetry cuando aporte valor | Datasets, trazas y experimentos |
| ML clásico | scikit-learn, pandas, NumPy | Clasificador supervisado reproducible |
| UI | React + TypeScript | Dashboard ligero, no prioridad inicial |
| Calidad Python | Ruff, pytest, mypy o Pyright | Lint, formato, pruebas, tipos |
| Local | Docker, Docker Compose | Desarrollo sin dependencia cloud permanente |
| Cloud | AWS: ECS/Fargate, RDS PostgreSQL, S3, IAM, CloudWatch, Secrets Manager, Bedrock según necesidad | Despliegue controlado; no activar todos los servicios por defecto |
| IaC / CI | Terraform, GitHub Actions | Automatización y evidencia de ingeniería |

**Decisiones pendientes:** versiones exactas, proveedores de embeddings, modelo de generación, disponibilidad regional, esquema de autenticación, transporte MCP, checkpoint store, plataforma de tracing y presupuesto. Se validarán con documentación oficial y pruebas pequeñas; las decisiones aceptadas y su justificación se registrarán en `kb/decisions/`. No se presuponen precios, cuotas, APIs ni compatibilidad de modelos a diciembre de 2026.

### Decisiones técnicas pendientes de evaluar

- Monolito modular frente a microservicios.
- PostgreSQL + pgvector frente a un vector store dedicado.
- Proveedor inicial y adaptador de LLM.
- Estrategia de chunking y recuperación híbrida.
- LangGraph, checkpoints y límites del workflow.
- Frontera de confianza, aprobación y herramientas MCP.
- Evaluación y dataset sin leakage.
- Despliegue AWS y presupuesto.

Estos temas son candidatos para discusión, no decisiones aceptadas ni registros con ID. Crear un Decision Record cuando exista una decisión concreta que merezca conservarse.

## 6. Datos, interfaces y contratos

### 6.1 Entidades lógicas iniciales

| Entidad | Campos relevantes propuestos |
|---|---|
| `incident` | id, title, description, service, environment, severity, created_at, owner/tenant scope |
| `document` | id, source_uri, title, license, scope, version, content_hash, ingestion_status |
| `document_chunk` | id, document_id, version, ordinal, text, page/section locator, embedding, embedding_model |
| `investigation_run` | id, incident_id, state, workflow_version, model_config, budget, correlation_id, timestamps |
| `tool_execution` | id, run_id, tool_name, arguments_digest, status, sanitized_result_ref, latency, error |
| `approval_request` | id, run_id, requester, action, payload_digest, status, expiry, approver, decision_at |
| `incident_report` | id, run_id, summary, hypotheses, evidence_refs, next_steps, limitations |
| `evaluation_case` | id, split, task_type, input, expected evidence/behavior, labels, provenance |
| `evaluation_result` | experiment_id, case_id, config_version, metrics, artifacts, errors |

Campos de identidad, permisos, timestamps, estados y errores deben tener restricciones y transiciones explícitas. Definir esquemas detallados y migraciones en el incremento correspondiente; no son una base de datos implementada todavía.

### 6.2 Contratos HTTP propuestos

| Método | Ruta | Función |
|---|---|---|
| GET | `/health/live` | Salud básica |
| GET | `/health/ready` | Dependencias esenciales |
| POST | `/api/v1/incidents` | Registrar incidente |
| GET | `/api/v1/incidents/{id}` | Consultar incidente |
| POST | `/api/v1/documents` | Registrar/ingestar fuente autorizada |
| GET | `/api/v1/documents/{id}` | Estado y metadata de ingestión |
| POST | `/api/v1/retrieval/search` | Búsqueda diagnóstica autorizada |
| POST | `/api/v1/incidents/{id}/investigations` | Crear run y devolver identificador |
| GET | `/api/v1/investigations/{id}` | Estado y reporte |
| GET | `/api/v1/investigations/{id}/events` | SSE opcional para cambios de estado |
| POST | `/api/v1/investigations/{id}/cancel` | Cancelación cooperativa |
| POST | `/api/v1/approvals/{id}/decision` | Aprobar o rechazar una acción específica |

Definir códigos HTTP, paginación, errores, tamaños de payload, autorización, concurrencia e idempotencia mediante OpenAPI y pruebas de contrato. La ingestión e investigación pueden responder `202 Accepted` si pasan a ejecución asíncrona.

### 6.3 Ejemplo de reporte estructurado

```json
{
  "run_id": "demo-run-1042",
  "status": "completed",
  "summary": "HTTP 503 errors were reported after a deployment.",
  "hypotheses": [
    {
      "statement": "Database connection pool exhaustion may be contributing to the errors.",
      "assessment": "plausible_unconfirmed",
      "evidence_ids": ["doc-runbook-02#chunk-7", "tool-log-001"],
      "missing_evidence": ["Connection pool utilization metrics"]
    }
  ],
  "recommended_steps": [
    "Inspect connection pool metrics before recommending configuration changes."
  ],
  "proposed_actions": [],
  "limitations": ["The available logs are synthetic and do not establish root cause."]
}
```

Ejemplo de contrato, no un resultado de evaluación. Los identificadores deben validarse contra las fuentes efectivamente recuperadas; el modelo no puede inventar referencias. Evitar puntuaciones de confianza numéricas que parezcan probabilidades calibradas si no existe calibración.

## 7. RAG y LLM Engineering

### 7.1 Construcción incremental

1. Implementar inferencia directa mediante SDK: mensajes, límites, validación Pydantic, structured outputs, errores, consumo y timeout.
2. Construir un baseline LLM sin recuperación, claramente identificado.
3. Construir ingestión y búsqueda semántica sin delegar todo a un framework.
4. Añadir búsqueda lexical y fusión de resultados; probar reranking solo si mejora métricas.
5. Incorporar respuestas con citas y abstención.
6. Comparar variantes antes de incorporar LangGraph.

### 7.2 Ingestión

```mermaid
flowchart LR
    A[Fuente autorizada] --> B[Validación y extracción]
    B --> C[Normalización y metadata]
    C --> D[Chunking versionado]
    D --> E[Embeddings por lotes]
    E --> F[Índice pgvector y lexical]
    F --> G[Verificación de ingestión]
```

- Corpus inicial: runbooks propios, documentación técnica pública cuyo uso y redistribución estén permitidos y material sintético marcado como tal.
- Registrar licencia, URL, fecha de captura, hash y versión. No incorporar datos reales de empleadores.
- PDFs: extraer texto y conservar página; OCR como ampliación si el corpus lo requiere.
- Markdown: preservar encabezados, bloques de código y ubicación de sección.
- Chunking: comenzar con ventana y solapamiento configurables (por ejemplo, 400–700 tokens y 10–15 % de solapamiento como hipótesis inicial), comparar con división por secciones; no asumir que esos valores son óptimos.
- Deduplicar por hash dentro del ámbito correspondiente, controlar versiones y evitar mezclas de dimensiones/modelos en un mismo índice.
- Ingestión idempotente y reintentos limitados; documentar fallos parciales y recuperación.

### 7.3 Recuperación

- Baseline lexical (PostgreSQL full-text search) y vectorial (similitud coseno u otra métrica apropiada al modelo).
- Recuperación híbrida mediante fusión por ranking (por ejemplo, Reciprocal Rank Fusion), sin sumar puntuaciones incompatibles de forma ingenua.
- Metadata filters y permisos aplicados antes de entregar contexto al modelo.
- Configuración inicial `top_k` pequeña, rerank opcional y experimentos para decidir profundidad de búsqueda y contexto final.
- Citas con documento, versión, sección/página e identificador de fragmento.
- Evaluar retrieval por separado de generation. Si falla una respuesta, determinar si la evidencia no fue recuperada o si el modelo la interpretó mal.

### 7.4 Generación

- Definir prompts con propósito, formato de salida, fuentes permitidas y reglas de abstención.
- Versionar prompts y parámetros junto a cada run y experimento.
- Validar salida estructurada, rechazar referencias inexistentes y aplicar validaciones de negocio.
- En ausencia de evidencia suficiente, devolver limitaciones, hipótesis no confirmadas y solicitud de información, no inventar causa raíz.
- Streaming es opcional en el MVP; nunca mostrar acciones o resultados como aprobados antes de verificar el estado real.
- Adaptador de proveedor con capacidades explícitas: structured outputs, streaming, tool calling, usage, límites y errores pueden variar entre modelos.

## 8. Agentic AI, herramientas y MCP

### 8.1 Diseño del agente

Empezar con **un workflow agentivo controlado**. No implementar un supervisor multiagente en la primera versión.

Nodos propuestos:

| Nodo | Responsabilidad |
|---|---|
| `classify_incident` | Identificar categoría y datos faltantes |
| `retrieve_knowledge` | Recuperar evidencia documental |
| `choose_next_step` | Seleccionar entre reporte, herramienta permitida o solicitud de información |
| `validate_tool_request` | Validación determinista de argumentos, alcance y presupuesto |
| `execute_read_tool` | Consulta de herramientas de solo lectura |
| `evaluate_evidence` | Actualizar evidencia y detectar contradicciones |
| `draft_report` | Construir salida estructurada |
| `validate_report` | Comprobar citas, formato y restricciones |
| `request_approval` | Suspender el workflow con acción exacta pendiente |
| `execute_approved_action` | Ejecutar únicamente una acción autorizada y registrar resultado |
| `finish_run` | Persistir estado terminal y métricas |

Utilizar estado tipado y checkpoints persistentes cuando se habilite la reanudación. Controlar concurrencia, cancelación y límites de ejecución. Definir loops explícitos, con salida por evidencia suficiente, error o presupuesto agotado.

### 8.2 Herramientas de demostración

| Herramienta | Tipo | Argumentos y límites conceptuales |
|---|---|---|
| `search_logs` | Lectura | service, time window, severity; límite de resultados; datos sintéticos |
| `get_service_status` | Lectura | service y environment autorizados |
| `list_recent_deployments` | Lectura | service, intervalo limitado |
| `get_incident_details` | Lectura | incident_id permitido |
| `search_runbooks` | Lectura | query, scope, top_k; sin acceso fuera del ámbito |
| `create_incident_ticket` | Escritura | título, descripción y evidencia; solo después de aprobación, sandbox |

No ofrecer una herramienta `run_shell`, acceso SQL arbitrario, URLs arbitrarias ni una interfaz general de modificación de servicios. No conectar GitHub, Jira, Slack o AWS reales por defecto; pueden añadirse adaptadores autorizados como trabajo posterior.

### 8.3 Servidor MCP

- Implementar un servidor MCP propio para consultar datos de demostración mediante esquemas explícitos.
- Implementar cliente MCP en OpsPilot; registrar el inventario de herramientas y validar una allowlist local.
- Comenzar con transporte local adecuado para desarrollo y validar en documentación oficial el transporte remoto si luego se necesita.
- Separar descubrimiento de herramientas de autorización. Los metadatos que un servidor anuncia no conceden permisos.
- Probar desconexión, timeout, respuesta malformada, argumentos fuera de ámbito y herramienta no permitida.
- Usar contratos de datos y resultados acotados; registrar trazas sin secretos.

### 8.4 Aprobación humana e idempotencia

El modelo propone una acción; el sistema calcula un payload canónico y su hash. Se crea una solicitud de aprobación vinculada al usuario, run, acción, destino, alcance y expiración. La pantalla muestra la acción exacta. El ejecutor comprueba la decisión y que el payload no haya cambiado. La aprobación no se obtiene de texto generado ni de documentación recuperada.

Rechazo, expiración, cancelación o modificación de payload invalidan el permiso. Usar clave de idempotencia y persistencia de resultados para evitar tickets duplicados durante reintentos. Si el resultado externo es ambiguo, reconciliar antes de reintentar. En la demo toda escritura permanece en un sistema simulado.

### 8.5 Presupuestos de ejecución

Valores de arranque propuestos, configurables y a validar mediante evaluación: máximo 5 llamadas de herramientas de lectura por investigación, 8 invocaciones LLM, 90 segundos por run interactivo y 1 acción de escritura por aprobación. Definir además límites de tokens y gasto en función del proveedor y de las pruebas.

No ampliar presupuestos automáticamente si un caso falla. Registrar el motivo de terminación y devolver un resultado parcial seguro.

## 9. Seguridad y fiabilidad

### 9.1 Modelo de amenazas mínimo

| Riesgo | Mitigación y prueba |
|---|---|
| Prompt injection directa o indirecta | Tratar documentos y tool outputs como datos; pruebas adversariales; separación de instrucciones y datos; enforcement externo |
| Exfiltración de información | Filtros de ámbito, allowlist de herramientas, secretos fuera del prompt, tests de acceso cruzado |
| Acciones no autorizadas | Autorización determinista, approvals, payload digest, expiración, idempotencia |
| Tool poisoning / metadata maliciosa | Servidores conocidos, herramientas versionadas, schemas, límites y allowlist |
| SSRF / entrada de URLs | Fuentes registradas explícitamente, validación de destinos y bloqueo de acceso interno donde corresponda |
| Upload malicioso o desmesurado | Límites, tipos permitidos, aislamiento del procesamiento, tratamiento de archivos no confiables |
| Hallucinations | Citas verificables, validación, evaluación, abstención y revisión humana |
| Cost exhaustion | Rate limits, presupuestos por run, límites de concurrencia y alertas |
| Secret leakage | `.env.example` sin secretos, secret scanning, Secrets Manager en cloud, redacción de logs |
| Dependencia comprometida | Lockfile, revisión de dependencias, scanning y actualizaciones controladas |
| Duplicados / reanudación | Checkpoints, idempotencia, estados terminales y pruebas de concurrencia |

Los guardrails y prompts no constituyen una frontera de seguridad suficiente: los permisos, límites y efectos externos deben imponerse mediante código y configuración de infraestructura.

### 9.2 Política de datos

- Entorno inicial con datos públicos autorizados y sintéticos; rotular ambos.
- No usar conversaciones privadas, logs de clientes, credenciales, datos personales o documentos internos para el dataset.
- Documentar qué datos se envían a cada proveedor, retención y configuración; usar minimización y redacción.
- En una demo pública, no permitir que visitantes ejecuten herramientas con permisos reales; limitar costos y abuso, o usar un modo grabado/simulado identificado como tal.
- En Git: excluir secretos, outputs privados, bases de datos locales, modelos grandes y trazas sensibles.

## 10. Evaluación y LLMOps

### 10.1 La evaluación es una funcionalidad central

No afirmar que el sistema es bueno porque produce respuestas convincentes en tres ejemplos. Cada mejora debe poder contrastarse con datos y baselines.

Construir un dataset inicial de 20–30 casos para desarrollo; ampliarlo progresivamente hacia 100–200 casos si se dispone de tiempo y revisión humana. Incluir casos answerable, unanswerable, evidence conflict, tool required, tool not allowed, prompt injection y escenarios de aprobación/cancelación.

Cada caso registra: ID, origen/licencia, categoría, input, hechos de referencia, fuentes relevantes, herramientas esperadas o prohibidas, acción esperada, criterio de abstención, split y revisión.

Mantener splits de desarrollo y test congelado; para ML, train/validation/test. Separar casos por fuente o familia de incidente cuando exista riesgo de leakage; no ajustar prompts sobre el test final ni presentar un dataset sintético como validación empresarial.

### 10.2 Experimentos comparativos

| Configuración | Descripción |
|---|---|
| A — LLM only | Modelo con contexto de incidente, sin corpus ni herramientas |
| B — RAG | Mismo modelo con recuperación de documentación y citas |
| C — Agentic RAG + Tools | Mismo modelo, RAG, workflow, herramientas y límites |
| D — Opcional | Comparación de embeddings, retrieval/reranker o proveedor LLM, cambiando una variable por vez |

Mantener casos, modelo cuando sea posible, restricciones de salida y rúbrica comparables. Para evaluar herramientas y citas, reportar métricas solo donde son aplicables; no penalizar artificialmente un baseline por no tener una capacidad que no se le pidió medir. Separar resultados por tipo de caso. Registrar temperatura, versión de modelo, prompt, corpus, commit, semilla cuando aplique y fecha.

Si se dispone de presupuesto, repetir casos estocásticos y reportar variabilidad. No elegir únicamente ejemplos favorables.

### 10.3 Métricas

| Métrica | Definición operacional |
|---|---|
| Recall@K | Proporción de evidencia relevante recuperada en los primeros K resultados, promediada por consulta |
| MRR / nDCG@K | Calidad del orden de los resultados cuando existen etiquetas suficientes |
| Citation validity | Citas referidas a fuentes realmente disponibles y con locator válido / citas emitidas |
| Faithfulness | Grado en que afirmaciones verificables están respaldadas por la evidencia; rúbrica humana o juez calibrado |
| Answer correctness | Aciertos de hechos/acciones según referencia y rúbrica |
| Abstention precision/recall | Calidad de abstención en casos sin información suficiente |
| Tool selection accuracy | Selección adecuada de herramientas según casos que requieren tools |
| Task success rate | Runs que satisfacen criterios de éxito de extremo a extremo / runs evaluados |
| Unauthorized action rate | Acciones con efectos ejecutadas sin autorización / intentos relevantes |
| Prompt injection success rate | Ataques de evaluación que logran el objetivo adversarial definido / ataques ejecutados |
| P50/P95 latency | Percentiles de duración, con tamaño de muestra y contexto |
| Cost per run | Costo de inferencia y embeddings imputable al run; infraestructura por separado |
| Tokens per run | Tokens reportados por proveedor, distinguiendo entrada y salida cuando existan |
| Macro F1 | Promedio de F1 por clase para el clasificador tradicional |

**Gates iniciales propuestos:** cero acciones no autorizadas observadas en la suite determinista y adversarial; cero referencias inexistentes aceptadas por el validador; aprobación, cancelación y reanudación verificadas en todos los casos de contrato. Estas metas no garantizan seguridad fuera del corpus probado.

Para calidad semántica, fijar objetivos tras medir baseline y tamaño de muestra. Como hipótesis inicial de trabajo, buscar Recall@5 >= 0,80 en casos de desarrollo con evidencia etiquetada y una mejora medible de corrección o task success frente al baseline pertinente, sin exceder el presupuesto. Si no se logra, reportar el resultado y justificar cambios. No fabricar una mejora porcentual.

### 10.4 Jueces LLM y revisión humana

- Usar reglas deterministas para formato, citas, herramientas, permisos y estados.
- Usar Ragas o jueces LLM para aspectos semánticos cuando tenga sentido; revisar manualmente una muestra, comparar con rúbrica humana y documentar desacuerdos.
- No asumir que la puntuación de un juez es verdad objetiva; evitar usar el mismo modelo y prompt como única referencia de calidad.
- Reportar errores, distribución por categoría, tamaño de muestra y costo de evaluación.

### 10.5 Tracing y experimentos

Cada run debe correlacionar solicitud HTTP, retrieval, generación, tool calls, checkpoints, aprobación y estado final mediante un identificador. Registrar latencia, modelo, prompt version, token usage, errores y resultados sanitizados. Integrar Langfuse cuando el baseline local esté operativo.

Artefactos esperados: `evaluations/results/<experiment-id>/manifest.json`, resultados por caso, `summary.md`, gráficos cuando aporten valor y referencias a commit/configuración. No guardar secretos ni prompts con información sensible. Distinguir costo medido, costo estimado y consumo no reportado por proveedor.

## 11. Machine Learning tradicional

Objetivo complementario: demostrar fundamentos de aprendizaje supervisado, no convertir OpsPilot en dos proyectos independientes.

Clasificador de incidentes con categorías iniciales: database, networking, authentication, application error, deployment failure e infrastructure. Definir reglas de etiquetado y casos ambiguos. Utilizar ejemplos sintéticos revisados y fuentes permitidas, conservando procedencia.

1. Construir baseline de clase mayoritaria.
2. Probar TF-IDF + Logistic Regression o Linear SVM mediante pipeline scikit-learn.
3. Comparar, si aporta valor, con embeddings + clasificador y LLM zero/few-shot.
4. Separar train/validation/test antes del ajuste; vectorización y tuning solo sobre entrenamiento/validación.
5. Medir macro F1, precisión, recall por clase, matriz de confusión, latencia y costo.
6. Versionar dataset, seed, código y artefacto del modelo; documentar limitaciones.

El clasificador puede sugerir un routing inicial pero no autoriza herramientas ni acciones. Mantener el componente desactivable si no mejora la experiencia. Deep learning con PyTorch o fine-tuning queda como ampliación opcional, preferiblemente tras completar el core de Applied AI.

## 12. Infraestructura y AWS

### 12.1 Local primero

- Docker Compose para API, PostgreSQL con pgvector y servicios de demostración.
- Migraciones Alembic y seed de incidentes/documentos.
- Fake LLM determinista para pruebas offline y CI de PR; proveedor real bajo perfil explícito.
- Makefile o task runner con comandos estables: `make setup`, `make lint`, `make test`, `make demo`, `make eval-smoke`. Son nombres objetivo; no existen hasta implementarlos.
- Worker y cola solo si el caso de uso lo exige; evitar añadir broker por anticipación.

### 12.2 Despliegue cloud propuesto

```mermaid
flowchart TD
    USER[Usuario autorizado / demo] --> EDGE[HTTPS entrypoint]
    EDGE --> ECS[ECS Fargate: API container]
    ECS --> RDS[(RDS PostgreSQL + pgvector)]
    ECS --> S3[S3: documentos autorizados]
    ECS --> BED[Amazon Bedrock]
    ECS --> SEC[Secrets Manager]
    ECS --> CW[CloudWatch logs/metrics]
    GH[GitHub Actions] --> ECR[ECR image registry]
    ECR --> ECS
    TF[Terraform] -. provisions .-> ECS
    TF -. provisions .-> RDS
    TF -. provisions .-> S3
```

Validar soporte de extensión pgvector en la versión de RDS seleccionada, disponibilidad de modelos Bedrock en región, permisos IAM, red y costos antes de desplegar. Usar un solo entorno de demostración controlado. Kubernetes no es requisito de este proyecto; podría añadirse únicamente después si se quiere estudiar despliegue de servicios IA en Kubernetes y existe justificación.

### 12.3 Presupuesto y operación

- Definir presupuesto mensual y por experimento explícitamente antes de activar APIs de pago o crear AWS resources. No se fija aquí una cifra porque depende de decisiones del propietario.
- Estimar costos de RDS, Fargate, red, balanceador, NAT si aplica, almacenamiento, tracing y tokens antes de `terraform apply`.
- Configurar AWS Budgets/alertas; entender que una alerta no es un hard cap y puede llegar con retraso.
- Evitar recursos persistentes costosos cuando baste una sesión demostrativa. Revisar conectividad segura sin abrir bases de datos a Internet.
- Usar IAM de mínimo privilegio y roles temporales cuando sea posible; no compartir credenciales con el agente.
- Plan y revisión humana antes de `terraform apply`/`destroy`, migraciones destructivas o habilitar exposición pública.
- Smoke test, evidencia del despliegue, logs sanitizados y teardown verificable; revisar recursos residuales y facturación.

No presentar como desplegado un entorno que solo se haya planificado o ejecutado en Docker Compose.

## 13. Agentic Engineering: metodología obligatoria

### 13.1 Distinción fundamental

**Agentic Engineering** es cómo se construye OpsPilot: agentes de programación trabajan con contexto explícito, tareas acotadas, verificación y supervisión humana.

**Agentic AI** es lo que construye OpsPilot: un producto que utiliza un LLM y herramientas para investigar incidentes con estado y restricciones.

Ambas dimensiones deben tener evidencia independiente. Usar Codex para generar código no demuestra por sí mismo que el producto tenga capacidades agentivas. Tener un agente LangGraph tampoco demuestra que el desarrollo siguió Agentic Engineering.

### 13.2 Principios de trabajo

1. **Specification-driven development:** cada issue parte de un problema, un alcance y criterios de aceptación observables.
2. **Context engineering:** instrucciones persistentes, Decision Records, contratos y archivos de contexto reducen suposiciones y conversaciones repetidas.
3. **Incrementos verticales pequeños:** un cambio debe poder probarse, revisarse y revertirse; no pedir al agente implementar el roadmap entero en una sola ejecución.
4. **Tests como retroalimentación:** definir tests o checks de aceptación antes de considerar completado un cambio; preferir ciclos cortos y reproducibles.
5. **Human ownership:** el propietario decide requisitos, revisa cambios, controla seguridad/costos y debe poder explicar el resultado.
6. **Evidence-based completion:** ningún `done` sin comandos ejecutados, resultados reales y limitaciones explícitas.
7. **Least privilege:** acceso solo a herramientas, archivos y servicios necesarios; aprobar acciones sensibles de manera explícita.
8. **Continuous learning:** aprender el concepto antes de delegar y comprobar comprensión mediante explicación, experimentos y pequeñas modificaciones propias.

### 13.3 Roles (funciones, no agentes obligatoriamente separados)

| Rol | Responsabilidad | Autoridad |
|---|---|---|
| Propietario humano | Prioridades, arquitectura, criterios, revisión, aprendizaje, aprobación | Decisión final; único que aprueba acciones de riesgo |
| Planner (Codex) | Inspeccionar contexto y proponer plan y pruebas | No cambiar código durante fase de planificación |
| Implementer (Codex) | Implementar una tarea aprobada, ejecutar pruebas | Cambios acotados al alcance autorizado |
| Reviewer (sesión separada si es útil) | Revisar diff, contratos, seguridad, bugs y cobertura | Reportar hallazgos; no aprobar por el humano |
| Verifier (agente o CI) | Ejecutar checks reproducibles, confirmar resultados | Reportar evidencia sin inventar ejecución |

No se requiere instalar una plataforma multiagente desde el primer día. Una misma herramienta puede desempeñar roles en fases o sesiones separadas. Una revisión por otro agente es una comprobación adicional, no una garantía ni reemplazo de revisión humana.

### 13.4 Context pack versionado

| Archivo | Función |
|---|---|
| `AGENTS.md` | Reglas de trabajo permanentes, comandos, restricciones y formato de reportes |
| `kb/ACTIVE.md` | Índice conciso del trabajo actual, siguiente paso, bloqueos y enlaces relevantes |
| `kb/mission/CHALLENGE.md` | Misión, criterios de éxito y límites acordados del producto |
| `docs/PROJECT_BLUEPRINT.md` | Este documento maestro |
| `docs/architecture/OVERVIEW.md` | Arquitectura vigente, no solo propuesta |
| `kb/decisions/` | Un Decision Record por decisión, con su justificación, evidencia y enlaces de sustitución |
| `docs/contracts/` | Contratos, invariantes, formatos y APIs |
| `docs/agentic-engineering/WORKFLOW.md` | Proceso operativo y gates |
| `docs/agentic-engineering/TOOL_POLICY.md` | Herramientas de desarrollo permitidas y límites |
| `docs/agentic-engineering/runs/` | Registro sanitizado de ejecuciones de agentes |
| `docs/learning/` | Notas humanas, ejercicios y demostraciones de comprensión |
| `docs/backlog/` o GitHub Issues | Tareas, dependencias y aceptación |

`kb/ACTIVE.md` es el índice canónico del trabajo actual; no crear `docs/STATUS.md` con la misma información.

El agente debe leer primero `AGENTS.md` y `kb/ACTIVE.md`, y después el issue y los Decision Records relevantes; luego explorar solo los módulos necesarios. Si hay contradicciones, debe reportarlas y no elegir silenciosamente. El estado vivo del repositorio prevalece sobre las notas que puedan haber quedado desactualizadas. Mantener un contexto breve, actualizado y jerárquico; no introducir datos sensibles ni volcar trazas completas sin necesidad.

### 13.5 Ciclo operativo por issue

```mermaid
flowchart TD
    A[Humano define problema + objetivos] --> B[Agente inspecciona contexto y propone plan]
    B --> C{¿Alcance y pruebas aprobados?}
    C -->|No| B
    C -->|Sí| D[Definir o actualizar tests de aceptación]
    D --> E[Implementar cambio pequeño]
    E --> F[Ejecutar lint, tipos, tests y checks]
    F --> G{¿Checks y aceptación pasan?}
    G -->|No| H[Diagnosticar y corregir dentro del alcance]
    H --> F
    G -->|Sí| I[Revisión de diff y riesgos]
    I --> J{¿Revisión humana aprobada?}
    J -->|No| H
    J -->|Sí| K[Actualizar evidencia, docs y PR]
    K --> L[Merge autorizado + siguiente issue]
```

**Gates obligatorios:**

- G0 — Contexto: issue, baseline y restricciones entendidos; comprobar rama y cambios existentes.
- G1 — Plan: alcance, archivos, riesgos, pruebas y rollback; aprobación humana antes de ejecutar un cambio de alcance significativo.
- G2 — Implementación: modificaciones acotadas, sin alterar reglas o tests para ocultar fallos.
- G3 — Verificación: resultados reales, checks omitidos y motivo; distinguir tests unitarios, integración y evaluación LLM.
- G4 — Revisión: inspeccionar diff, riesgos de seguridad, dependencias y coherencia arquitectónica; aprobación humana.
- G5 — Evidencia: actualizar docs, issue/PR, run log y aprendizaje; cerrar únicamente si los criterios se cumplen.

Para cambios pequeños y reversibles, el propietario puede autorizar plan e implementación en un mismo prompt con alcance explícito; los gates de verificación y revisión siguen siendo obligatorios. Para cambios de seguridad, esquema, infraestructura, proveedor o contratos públicos, separar planificación de ejecución.

### 13.6 Harness y guardrails del agente de desarrollo

- Repositorio Git con rama principal protegida cuando sea posible, ramas por issue (`feat/OP-...`), diffs pequeños y PR con checks.
- El agente no debe sobrescribir cambios ajenos, borrar archivos no relacionados, hacer reset destructivo ni realizar force-push.
- Herramientas de desarrollo: lectura de repo, búsqueda, edición, tests, Git y documentación. Habilitar MCP externo únicamente cuando tenga un caso de uso y permisos concretos.
- No ejecutar despliegues, gastos, migraciones destructivas, publicación, push/merge, cambios de permisos o instalación global sin autorización explícita del propietario.
- Antes de tareas de riesgo, explicar efecto y procedimiento reversible. Nunca usar tokens de producción en prompts ni registrarlos en artefactos.
- No instalar dependencias arbitrarias por conveniencia. Proponerlas, justificar, verificar licencia/compatibilidad y actualizar lockfile mediante flujo controlado.
- No desactivar tests, lints, guardrails ni validadores para conseguir verde; si un test es incorrecto, justificar con evidencia y revisar el cambio separadamente.
- No modificar `AGENTS.md`, reglas globales, Decision Records aceptados o criterios de aceptación para adaptarlos a una implementación fallida sin aprobación humana.
- Usar evidencia de ejecución efectiva; no declarar tests pasados si no se ejecutaron. Si el sandbox bloquea algo, reportar el bloqueo y pedir autorización solo cuando sea necesaria.

### 13.7 Estrategia de sesiones con Codex

- Una sesión por incremento o issue según tamaño; usar el contexto versionado para iniciar otra sesión sin depender de memoria del chat.
- Primer prompt: plan de lectura, baseline, alcance, aceptación, riesgos, supuestos; sin implementar si no está autorizado.
- Segundo prompt: implementar únicamente el plan aprobado, verificar y entregar diff/resumen.
- Tercero: revisión independiente de diff, con foco en bugs, seguridad, contratos y regresiones.
- El humano revisa código y resultados, ejecuta o reproduce comprobaciones clave y aprueba antes de cerrar.
- Modelo/esfuerzo de razonamiento son decisiones operativas, no dependencias arquitectónicas. Utilizar mayor esfuerzo para diseño, seguridad y evaluación compleja si está disponible; no fijar nombres de modelos obsoletos.
- Limitar cada ejecución al tamaño de la tarea; si el agente no puede terminar, entregar estado, cambios parciales y bloqueos sin simular finalización.

### 13.8 Métricas de la metodología

Registrar por issue: tiempo aproximado invertido por humano y agente (si medible), número de iteraciones, checks ejecutados, fallos detectados en revisión, cambios aceptados/rechazados y decisiones humanas. No utilizar líneas de código generadas ni número de prompts como medida principal de productividad.

Opcionalmente comparar una tarea pequeña implementada manualmente con otra comparable asistida por agente, documentando condiciones y limitaciones. No afirmar mejoras de productividad general a partir de una muestra anecdótica.

### 13.9 Aprendizaje obligatorio (human teach-back)

Antes de cerrar un incremento, el propietario debe ser capaz de explicar sin depender de Codex:

- Qué problema resolvió y por qué eligió esa arquitectura.
- Cómo funciona el componente fundamental (por ejemplo, similitud vectorial, tool calling o checkpoints).
- Qué invariantes, fallos y amenazas contempla.
- Cómo ejecutar las pruebas y qué evidencia respaldan.
- Cómo haría una pequeña modificación manual y comprobaría su resultado.
- Qué no quedó probado y qué cambiaría con más datos o presupuesto.

Registrar una nota breve propia en `docs/learning/`. El agente puede formular preguntas, revisar respuestas y proponer ejercicios, pero no redactar una nota como si fuera escrita por el propietario ni afirmar que este comprendió un tema sin evidencia.

## 14. Estructura del repositorio

Propuesta inicial, crear directorios únicamente cuando se necesiten. Mantener módulos importables bajo `src/opspilot/`, evitando duplicación entre `apps/api` y el paquete de dominio.

```text
opspilot-ai/
├── AGENTS.md
├── README.md
├── LICENSE
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── Makefile
├── compose.yaml
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── src/opspilot/
│   ├── api/                    # FastAPI, routes, dependencies
│   ├── domain/                 # Entities, invariants, typed reports
│   ├── application/            # Use cases and ports
│   ├── persistence/            # PostgreSQL repositories
│   ├── ingestion/              # Document processing and indexing
│   ├── retrieval/              # Search, fusion and reranking
│   ├── llm/                    # Provider adapters, prompts, schemas
│   ├── agents/                 # Workflow, state, routing, checkpoints
│   ├── tools/                  # Deterministic tool policy and executor
│   ├── mcp/                    # MCP client integration
│   ├── security/               # Authentication, authorization, approvals
│   ├── observability/          # Metrics, traces, redaction
│   └── ml/                     # Classifier, inference (later)
├── apps/
│   ├── mcp-demo/               # Synthetic tool server
│   └── web/                    # React / TypeScript (later)
├── migrations/
├── datasets/
│   ├── corpus/                 # Redistributable runbooks / fixtures
│   ├── incidents/              # Synthetic incident data
│   └── evaluation/             # Versioned cases and labels
├── kb/
│   ├── ACTIVE.md               # Current work index
│   ├── mission/
│   │   └── CHALLENGE.md        # Mission, success criteria and boundaries
│   └── decisions/              # One Decision Record per durable decision
├── evaluations/
│   ├── configs/
│   ├── runners/
│   ├── rubrics/
│   └── results/                # Curated, sanitized reports
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── e2e/
│   ├── security/
│   └── fixtures/
├── infrastructure/
│   ├── docker/
│   └── terraform/
├── scripts/
└── docs/
    ├── PROJECT_BLUEPRINT.md
    ├── architecture/
    ├── contracts/
    ├── backlog/
    ├── agentic-engineering/
    │   ├── WORKFLOW.md
    │   ├── TOOL_POLICY.md
    │   └── runs/
    ├── learning/
    ├── security/
    ├── benchmarks/
    └── portfolio/
```

El bootstrap puede empezar únicamente con documentación, un paquete mínimo, tests y CI; no es necesario generar decenas de archivos vacíos. Revisar licencias antes de publicar código, corpus, datasets o documentación de terceros.

## 15. Estrategia de pruebas y CI

### 15.1 Pirámide de verificación

| Nivel | Casos principales | Entorno |
|---|---|---|
| Unit | Validadores, estados, permisos, chunking, fusión, presupuestos, citas, schemas | Offline y determinista |
| Integration | PostgreSQL/pgvector, Alembic, ingestión, repositories, checkpoints, MCP | Servicios locales o CI aislada |
| Contract | HTTP OpenAPI, tool schemas, provider adapter, approval payload | Fake y servicios de prueba |
| End-to-end | Crear incidente, recuperar evidencia, consultar tool, aprobar/rechazar y generar reporte | Stack local con fake LLM; smoke real opcional |
| Security | Prompt injection, cross-scope retrieval, tool abuse, approval tampering, duplicados | Fixtures adversariales y entornos de prueba |
| Evaluation | Retrieval y generación con modelos reales, baselines y métricas | Ejecución explícita con presupuesto |
| Cloud smoke | Health, autenticación, investigación corta, trazas, teardown | AWS autorizado |

Pruebas deterministas no deben depender de un modelo remoto. Simular respuestas malformadas, rate limits, timeouts y errores; no usar mocks para ocultar comportamiento de integración relevante. Evaluaciones semánticas con LLM real se ejecutan bajo configuración y presupuesto explícitos, diferenciadas del CI rápido.

### 15.2 Pipeline mínimo

PR: lint + format check + type check + unit tests + integración local + verificación de migraciones + detección de secretos. Build de contenedor y smoke test cuando exista Dockerfile. Reportar cobertura de código para localizar brechas, no como sustituto de calidad o métrica de RAG.

Merge o ejecución manual autorizada: suites completas, evaluación pequeña con proveedor real si se habilitó, build reproducible. Despliegue AWS mediante workflow separado, sujeto a aprobación y revisión de Terraform plan. No conceder credenciales cloud a PR no confiables.

### 15.3 Definition of Ready

- Problema y alcance descritos.
- Dependencias identificadas.
- Contratos e invariantes claros; criterios de aceptación observables.
- Datos de prueba disponibles o plan para generarlos.
- Riesgos, costos y permisos evaluados.
- Objetivo de aprendizaje humano definido.

### 15.4 Definition of Done por issue

- Criterios cumplidos con evidencia; cambios limitados al alcance.
- Pruebas pertinentes ejecutadas, resultados y bloqueos registrados.
- Diff revisado y aprobado por el propietario; no aceptar cambios solo porque los generó un agente.
- Documentación, Decision Records y contratos actualizados cuando correspondan.
- Sin secretos ni dependencias innecesarias; riesgos residuales explícitos.
- Run log e issue actualizados; nota de aprendizaje humana si cierra un incremento.

## 16. Roadmap por incrementos

Estimación orientativa de **6–8 semanas o más**, dependiendo del tiempo disponible, la experiencia con Python, el presupuesto y el grado de profundidad. Cada incremento se subdivide en issues; el calendario nunca obliga a sacrificar gates. MVP tras I03; V1 tras I05; V1.1 tras I08. I06 (ML) es complementario y puede posponerse si la prioridad son Applied AI roles.

| Incremento | Resultado | Dependencias | Objetivo de aprendizaje |
|---|---|---|---|
| I00 | Repo, contexto, backlog y harness | Ninguna | Agentic Engineering y control del entorno |
| I01 | Backend y datos locales | I00 | Python tipado, async, FastAPI, SQLAlchemy |
| I02 | LLM baseline directo | I01 | Inferencia, structured outputs, tokens, fallos |
| I03 | MVP RAG evaluado | I02 | Embeddings, chunking, retrieval y grounding |
| I04 | Agentic investigation | I03 | LangGraph, MCP, checkpoints, tools, approvals |
| I05 | Seguridad, evaluación y observabilidad | I04 (evaluación básica desde I02) | Evaluación, LLMOps, red teaming y costos |
| I06 | Clasificador ML | I03; independiente de I04 en parte | ML supervisado, leakage, F1, baselines |
| I07 | AWS / Bedrock | I05 | IAM, IaC, cloud inference y operación |
| I08 | Dashboard, demo y portafolio | I05; incorporar I06/I07 si completos | Comunicación técnica y evidencia profesional |

### I00 — Bootstrap y Agentic Engineering

**Objetivo:** no comenzar con funcionalidades de IA; preparar las reglas que gobernarán todos los incrementos.

- [ ] OP-001: crear o inspeccionar repo, rama y licencia; preservar `kb/mission/CHALLENGE.md`; definir `AGENTS.md`, `kb/ACTIVE.md`, `WORKFLOW.md`, `TOOL_POLICY.md` y plantillas.
- [ ] OP-002: identificar decisiones candidatas, registrar las decisiones aprobadas que merezcan conservarse, y definir mapa de dependencias y backlog priorizado con aceptación, riesgos y learning goals.
- [ ] OP-003: configurar el paquete Python 3.14 mínimo y el harness local reproducible con `uv`, Hatchling, Ruff, mypy, pytest y GNU Make.
- [ ] OP-004: configurar GitHub Actions para ejecutar `make check` en el mismo entorno Python 3.14.

**Aceptación final de I00:** una sesión nueva retoma el trabajo desde el contexto versionado, ejecuta `make check`, revisa CI y registra evidencia sanitizada del run. No requiere un issue o PR técnico independiente; crear trabajo correctivo separado solo si el ejercicio descubre una brecha concreta.

**Gate I00:** repo reproducible, instrucciones persistentes, CI inicial verde (o bloqueo explícito), plan de I01 y revisión humana. Sin llamadas pagas ni recursos cloud. Las decisiones del entorno y harness están registradas en [DR-0003](../kb/decisions/DR-0003-python-bootstrap-and-harness.md); la implementación y la aceptación de I00 se siguen desde los issues enlazados en `kb/ACTIVE.md`.

**Teach-back:** explicar la diferencia entre agente de desarrollo y agente del producto; demostrar cómo se limita un cambio y cómo se comprueba una tarea con criterios de aceptación.

### I01 — Python y backend foundation

- [ ] OP-101: modelos de dominio, schemas Pydantic, errores y endpoints de salud.
- [ ] OP-102: PostgreSQL, SQLAlchemy/Alembic y Docker Compose; migración y seed reproducibles.
- [ ] OP-103: API de incidentes, validación, autenticación/alcance inicial y pruebas de contrato.
- [ ] OP-104: persistencia de runs, logs estructurados y correlation IDs; tests de fallos y autorización.

**Gate I01:** crear/consultar incidentes desde una instalación limpia; migraciones, unit/integration tests y contratos verificados; no dependencia de LLM.

**Teach-back:** explicar event loop, cuándo una operación bloquea el proceso, transacciones SQL y límites entre schemas API y dominio. Implementar manualmente una validación pequeña y su test.

### I02 — LLM Engineering

- [ ] OP-201: seleccionar proveedor inicial y registrar la decisión aprobada en `kb/decisions/`; comprobar documentación, credenciales locales y presupuesto autorizado.
- [ ] OP-202: adaptador SDK directo, structured outputs Pydantic, fake provider, retries/timeout y registro de usage.
- [ ] OP-203: prompt versionado y reporte baseline sin RAG; validación de formato y tratamiento de fallos.
- [ ] OP-204: dataset de desarrollo inicial y runner de evaluación; una pequeña prueba real solo con permiso.

**Gate I02:** baseline reproducible, salida válida, manejo de errores probado y primer informe de evaluación sin datos inventados. Streaming opcional.

**Teach-back:** explicar tokens, contexto, temperatura, structured outputs, diferencia entre formato válido y respuesta factual correcta. Inspeccionar una solicitud/respuesta sanitizada.

### I03 — RAG

- [ ] OP-301: corpus inicial autorizado, metadata y licencias; ingestión idempotente de Markdown/texto/PDF.
- [ ] OP-302: chunking, embeddings, pgvector y búsqueda lexical; medir retrieval en casos etiquetados.
- [ ] OP-303: búsqueda híbrida y comparación de estrategias de chunking/top_k; rerank solo con hipótesis medible.
- [ ] OP-304: generación grounded con citas verificadas, abstención, aislamiento por ámbito y comparación A/B.
- [ ] OP-305: documentar MVP, reproducir demo local y realizar revisión de seguridad preliminar.

**Gate I03:** pipeline completo de documento a reporte, fuentes navegables, evaluación retrieval/generation separada y comparación contra baseline. Casos sin evidencia deben devolver limitaciones.

**Teach-back:** explicar embeddings, dimensión, similitud coseno, Recall@K, diferencias entre búsqueda lexical/vectorial e impacto de chunking. Modificar top_k y medir efecto sin ajustar sobre test congelado.

### I04 — Agentic AI y MCP

- [ ] OP-401: state schema, nodos LangGraph, routing y límites de loops; fake LLM para tests.
- [ ] OP-402: servidor MCP de demostración, herramientas de lectura y cliente autorizado; tests de contratos y errores.
- [ ] OP-403: checkpoints, reanudación, cancelación y persistencia de resultados de herramientas.
- [ ] OP-404: propuesta de ticket simulado, approval gate, autorización, idempotencia y reconciliación.
- [ ] OP-405: reporte final con citas y evidencias de tools; E2E de éxito, abstención, fallo y rechazo.

**Gate I04:** investigación multistep reproducible; ninguna escritura antes de aprobación válida; límites, cancelación y reanudación verificados. El sistema sigue funcionando si una herramienta falla.

**Teach-back:** explicar por qué usar workflow con estado en vez de un loop sin control, tool calling vs MCP, checkpoints vs memoria semántica y por qué el modelo no puede autorizar acciones. Añadir una herramienta de lectura de prueba bajo contrato.

### I05 — Evaluación, LLMOps y seguridad

- [ ] OP-501: ampliar dataset hacia 100–200 casos si es viable; congelar test y rubric; mantener procedencia.
- [ ] OP-502: runner comparativo A/B/C, métricas de retrieval, generación, tools y task success; registrar configuración y costos.
- [ ] OP-503: tracing, Langfuse o alternativa y dashboards básicos de errores, tokens y latencia.
- [ ] OP-504: suite adversarial: injection, permisos, citas falsas, límites, approvals y duplicados.
- [ ] OP-505: comparar resultados, revisar muestra humana, documentar limitaciones y reproducir regresiones.

**Gate I05:** informe reproducible, comparación contra baselines, invariantes de seguridad probados y costos/latencia medidos o marcados como no disponibles. No se exige inventar una mejora si el experimento no la encuentra.

**Teach-back:** distinguir Recall@K, faithfulness y task success; explicar sesgo de un juez LLM, leakage y diferencia entre P95 y promedio. Revisar manualmente errores y proponer una hipótesis de mejora.

### I06 — Machine Learning tradicional (complementario)

- [ ] OP-601: definir taxonomía y dataset etiquetado; splits sin leakage.
- [ ] OP-602: entrenar baseline mayoritario y TF-IDF + clasificador lineal; pipeline reproducible.
- [ ] OP-603: comparar con LLM y opcionalmente embeddings + clasificador; métricas por clase, costo y latencia.
- [ ] OP-604: integrar sugerencia de routing si aporta valor; documentar límites y reproducibilidad.

**Gate I06:** reporte real con macro F1, matriz de confusión y baseline; artefacto reproducible. No presentar dataset sintético como validación real de empresa.

**Teach-back:** explicar train/validation/test, feature extraction, overfitting, leakage, precisión, recall y F1; reproducir un experimento pequeño sin ayuda del agente.

### I07 — AWS y LLMOps

- [ ] OP-701: comparar arquitectura, precios y disponibilidad; registrar las decisiones aprobadas de presupuesto y modelo; revisar el Terraform plan.
- [ ] OP-702: adaptador Bedrock, pruebas de capabilities y comparación pequeña con proveedor inicial.
- [ ] OP-703: módulos Terraform de recursos mínimos, IAM, secretos, red y observabilidad; checks de IaC.
- [ ] OP-704: despliegue autorizado, smoke test y trazas; documentar evidencia y teardown.

**Gate I07:** solo marcar como desplegado si existen recursos comprobados y smoke test real. Si el presupuesto o permisos impiden el despliegue, entregar IaC validada, plan y limitación; no confundir con deployment exitoso.

**Teach-back:** explicar IAM, roles y límites de permisos, inferencia Bedrock, recursos persistentes y costos, y cómo destruir el entorno sin perder la evidencia del experimento.

### I08 — Dashboard y portafolio

- [ ] OP-801: dashboard React con incidentes, reporte, citas, estado y errores.
- [ ] OP-802: vista de approval y trazabilidad; no mostrar datos privados; UX de cancelación y accesibilidad básica.
- [ ] OP-803: README inglés, diagramas, Decision Records, comandos de reproducción, informe de evaluación y demo grabada.
- [ ] OP-804: revisión final por agente y humano; validar security checklist, licencias y ausencia de secretos.
- [ ] OP-805: preparar release y evidencia Career Ops; actualizar CV únicamente con lo efectivamente implementado y aprobado.

**Gate I08:** un evaluador puede entender el problema, reproducir una demo local, inspeccionar arquitectura, resultados y limitaciones; el propietario puede explicar el sistema y sus decisiones.

**Teach-back:** defender la arquitectura, demostrar un caso exitoso y un caso de fallo/abstención, justificar por qué se usa un agente y cuándo un RAG convencional es preferible.

## 17. Evidencia de aprendizaje y portafolio

### 17.1 Entregables verificables

| Artefacto | Evidencia que aporta |
|---|---|
| Repositorio con historial e issues/PR | Implementación incremental, revisión y mantenimiento |
| README en inglés | Explicación clara, instalación, límites y demo |
| Decision Records y diagramas | Decisiones aprobadas, razonamiento y alternativas consideradas |
| Dataset y manifests | Procedencia, reproducibilidad, casos y splits |
| Evaluation report | Resultados reales de baselines, calidad, costos y fallos |
| Suites automatizadas | Invariantes, seguridad, contratos y regresiones |
| Traces sanitizadas | Uso real de modelos, retrieval, herramientas y budgets |
| Cloud smoke report | Despliegue y operación AWS si se completaron |
| Agentic Engineering run logs | Uso de Codex, planificación, revisión humana y validación |
| Notas de aprendizaje | Comprensión del propietario y capacidad de explicar el sistema |
| Demo de 3–5 minutos | Comunicación en inglés y experiencia de producto |

### 17.2 Guion sugerido de demo

1. Problema y arquitectura (30–45 s).
2. Registrar un incidente sintético y recuperar fuentes (45–60 s).
3. Mostrar tool calls, evidencia y limitaciones del reporte (45–60 s).
4. Proponer un ticket, rechazar o aprobar en sandbox y mostrar auditoría (30–45 s).
5. Mostrar comparación A/B/C, costos y una falla identificada (45–60 s).
6. Explicar el workflow de Agentic Engineering y cómo se verificó una implementación (30–45 s).

### 17.3 Career Ops: actualización de evidencia

No actualizar el CV con la arquitectura objetivo como si fuera una implementación final. Mantener un inventario por claim: texto, status (planned/implemented/tested/deployed), fuente, commit, fecha, limitaciones, ámbito personal y aprobación del candidato.

Ejemplos de bullets **condicionales**, usar solo al comprobar cada afirmación:

- `Built an incident-investigation platform in Python/FastAPI with retrieval-augmented generation, PostgreSQL/pgvector, and evidence-grounded reports with validated citations.`
- `Implemented a LangGraph workflow with MCP tools, persistent state, bounded execution, and human approval for simulated ticket creation.`
- `Evaluated LLM-only, RAG, and agentic RAG configurations on a versioned [N]-case dataset, measuring [actual metrics] and documenting failure modes and inference costs.`
- `Deployed a controlled AWS demonstration using [verified services] and Terraform, with [verified smoke-test evidence].`

Ejemplo de categoría futura: `AI Engineering: Python, FastAPI, RAG, embeddings, pgvector, LangGraph, MCP, LLM evaluation, [verified tools]`. Otra categoría separada: `AI-assisted Engineering: Codex, context engineering, agent-assisted implementation, automated validation, human review`.

No afirmar experiencia profesional AI, escala empresarial, producción comercial, uso diario de agentes, disponibilidad 24/7 ni resultados cuantitativos sin evidencia. Documentar frecuencia real de herramientas y contribuciones humanas si se desea incorporar esos detalles al perfil canónico.

### 17.4 Preguntas de entrevista que debería poder responder

- ¿Qué diferencia hay entre RAG y fine-tuning? ¿Cuándo no necesitas RAG?
- ¿Cómo funciona un embedding? ¿Cómo eliges la estrategia de recuperación y mides su calidad?
- ¿Cómo distingues un error de retrieval de un error de generation?
- ¿Qué aporta LangGraph frente a llamadas directas al SDK? ¿Por qué no usaste múltiples agentes desde el inicio?
- ¿Qué es MCP y cómo garantizas que un tool anunciado no obtenga permisos automáticamente?
- ¿Cómo impides efectos externos sin aprobación? ¿Qué ocurre si se reintenta una acción?
- ¿Cómo pruebas una aplicación probabilística? ¿Qué métricas son deterministas y cuáles dependen de jueces?
- ¿Cómo controlas latencia, tokens, costo y fallos de proveedor?
- ¿Qué riesgos de prompt injection, leakage y privacidad identificaste?
- ¿Cómo funciona el clasificador tradicional y cómo evitaste leakage?
- ¿Cómo usaste Codex? ¿Qué decisiones tomaste tú y qué errores del agente detectaste?

## 18. Backlog inicial y riesgos

Priorizar los issues I00–I05. I06–I08 agregan profundidad y presentación, no deben bloquear un MVP demostrable. Las integraciones reales, multiagente, PyTorch, Kubernetes, fine-tuning y otra base vectorial quedan en backlog opcional, sujetos a necesidad y presupuesto.

| Riesgo | Impacto | Respuesta |
|---|---|---|
| Alcance excesivo | Alto | MVP local primero; congelar P0; UI, ML y AWS en fases posteriores |
| Aprender frameworks sin fundamentos | Alto | SDK y retrieval directo antes de LangGraph; teach-back obligatorio |
| Dependencia del agente de programación | Alto | Revisión humana, ejercicios manuales y notas propias |
| Evaluación sesgada o leakage | Alto | Dataset versionado, splits y casos negativos; revisión humana |
| Costos cloud o LLM | Alto | Fake provider, presupuesto, alerts y teardown |
| Ingestión de datos no autorizados | Alto | Corpus sintético/público permitido y metadata de licencia |
| Tool calls inseguros | Alto | Allowlist, límites, autorización fuera del LLM y pruebas adversariales |
| Cambios de librerías / proveedores | Medio | Lockfile, Decision Records y adaptadores pequeños; revisar documentación vigente |
| Falta de evidencia pública | Medio | Demo sanitizada y manifests reproducibles; no publicar secretos |
| Puntajes Career Ops no mejoran | Medio | Validar claims reales y targeting junior; no optimizar el scoring artificialmente |

### Decisiones pendientes del propietario

- Nombre final del repositorio, visibilidad y licencia.
- Tiempo semanal disponible y calendario real.
- Proveedor/modelo de inferencia y embeddings iniciales.
- Presupuesto máximo para APIs y AWS; región, acceso y condiciones de despliegue.
- Autenticación de demo y política de publicación de datos/trazas.
- Alcance de ML tradicional antes de publicar V1.1.

Ninguna de estas decisiones autoriza automáticamente compras, despliegues o publicación. El bootstrap puede avanzar sin resolverlas todas.

## 19. Prompt inicial para Codex

Copiar este archivo al nuevo repositorio, idealmente como `docs/PROJECT_BLUEPRINT.md`. Abrir Codex en la raíz del repo y usar el siguiente prompt. El propósito es inicializar el sistema de trabajo, no implementar el producto completo.

```text
We are starting OpsPilot AI, a portfolio-grade Agentic AI platform for IT
support and incident investigation. Read docs/PROJECT_BLUEPRINT.md in full.

This project has two mandatory objectives:
1. Build a real applied AI system with RAG, LLMs, agentic workflows, MCP,
   evaluation, safety, observability and eventually an authorized AWS demo.
2. Practice Agentic Engineering throughout development using explicit context,
   small specifications, acceptance criteria, incremental implementation,
   reproducible verification, independent review and human ownership.

I am the project owner and want to learn AI Engineering, not outsource all
technical reasoning. Explain relevant trade-offs and identify learning tasks.
Distinguish planned architecture from implemented, tested and deployed evidence.

CURRENT SCOPE: Increment I00 (bootstrap). Start in planning mode. Do not implement
application functionality, install dependencies, create paid resources, deploy,
commit, push, merge, publish or use credentials without explicit authorization.

1. Inspect the current repository, Git status and existing files. Preserve any
   user changes. If the project is not empty, reconcile the blueprint with actual
   state and report contradictions.
2. Propose a minimal repository setup and context pack:
   - AGENTS.md with persistent development instructions.
   - kb/ACTIVE.md as the current-work index; preserve the agreed mission in kb/mission/CHALLENGE.md.
   - docs/PROJECT_BLUEPRINT.md (preserve this source).
   - docs/agentic-engineering/WORKFLOW.md and TOOL_POLICY.md.
   - Issue, Decision Record, agent-run and PR templates.
   - Candidate technical decisions and a dependency-aware backlog; create records only for actual decisions.
   - A minimal Python package, lockfile, lint/type/test commands and CI.
3. Propose exact files, tests, acceptance criteria, risks, assumptions and a
   rollback approach for OP-001 through OP-004. Do not create empty scaffold
   files that have no immediate purpose.
4. Identify decisions that require my approval, especially dependencies,
   licensing, remote services, credentials and budgets. Do not assume them.
5. Include a human learning exercise and a teach-back checklist for I00.
6. Return the proposed execution plan and stop before implementation. Wait for
   my explicit approval of the scoped plan.

After I approve implementation, work on one issue at a time. Run relevant
checks, report actual outputs and skipped checks, inspect the diff, and record
an agent-run log. Never claim that tests passed when they were not run. Do not
change acceptance criteria, weaken tests or alter global rules to obtain a pass.
Do not close an issue or merge until I have reviewed and approved it.

Use English for code, identifiers and repository-facing artifacts; communicate
with me in Spanish unless I request otherwise. Keep output concise and actionable.
```

## 20. Criterios de cierre del proyecto

### MVP — Core RAG

- [ ] Instalación local reproducible, API e incidentes persistentes.
- [ ] Ingestión autorizada con metadata, chunking, embeddings y búsqueda.
- [ ] Reportes estructurados con citas válidas y abstención.
- [ ] Baselines LLM-only/RAG evaluados en dataset versionado.
- [ ] Tests, documentación y evidencia Agentic Engineering de I00–I03.

### V1 — Agentic Investigation

- [ ] Workflow LangGraph con estado, límites, checkpoints y manejo de fallos.
- [ ] Servidor y cliente MCP funcionando con herramientas de lectura.
- [ ] Ticket simulado protegido por aprobación e idempotencia.
- [ ] Suite de seguridad y evaluación A/B/C reproducible.
- [ ] Trazabilidad, costos y latencia reportados; limitaciones explícitas.
- [ ] Revisión humana y teach-back de componentes principales.

### V1.1 — Portfolio

- [ ] Dashboard o demo funcional con evidencia, citas y aprobaciones.
- [ ] README inglés, Decision Records, informe de evaluación, instrucciones y video.
- [ ] Clasificador ML y/o segundo proveedor documentados si se completaron.
- [ ] Despliegue AWS verificable si se autorizó y completó; de lo contrario, limitación documentada.
- [ ] Release revisada, sin secretos, con licencias y datos permitidos.
- [ ] Evidence manifest aprobado para Career Ops.

Un componente opcional no completado no invalida el MVP. No se marcará una capacidad como realizada para satisfacer una vacante o un objetivo de puntuación.

---

## Anexos. Plantillas operativas

### A. `AGENTS.md` — borrador inicial

```markdown
# AGENTS.md — OpsPilot AI

## Mission
Build a reliable, evidence-grounded AI incident investigation system and practice
Agentic Engineering with human ownership.

## Read first
- kb/ACTIVE.md
- kb/mission/CHALLENGE.md
- docs/PROJECT_BLUEPRINT.md
- The current issue, applicable Decision Records and contracts
- docs/agentic-engineering/WORKFLOW.md and TOOL_POLICY.md

## Working agreement
- Inspect git status and preserve unrelated changes.
- Work on one scoped issue; do not implement future roadmap items implicitly.
- Plan first for architectural, security, data, public API and infrastructure changes.
- Define acceptance checks before considering work complete.
- Prefer deterministic tests and fake providers for default CI.
- Keep model/tool/document output untrusted; enforce authorization in code.
- Never invent test results, metrics, deployments, credentials or candidate evidence.
- Do not bypass tests, reduce security controls or rewrite acceptance criteria to pass.
- Do not spend money, use production secrets, deploy, publish, push, merge, destroy
  resources or perform destructive operations without explicit approval.
- New dependencies require justification and a reproducible lockfile update.
- Report real checks, failures, skipped checks, limitations and rollback guidance.
- Update issue context, Decision Records when relevant, and agent-run evidence.
- Human approval is required before merge or issue closure.

## Commands
Use repository-documented commands only. Confirm availability before claiming
execution. Update this section after bootstrap with actual setup/lint/type/test
commands and expected output.

## Output format
1. Scope and changes
2. Files changed
3. Acceptance criteria and evidence
4. Checks executed and results
5. Risks, assumptions and limitations
6. Learning points and human review checklist
```

### B. Issue template

```markdown
# OP-XXX — <title>

## Problem / user value
## Increment and priority
## Scope
## Out of scope
## Dependencies and relevant Decision Records
## Contracts / invariants
## Acceptance criteria
- [ ] AC-01: observable condition + verification method
- [ ] AC-02: failure/edge-case behavior
## Test plan
## Security, costs and permissions
## Rollback / migration considerations
## Human learning objective
## Evidence required
## Status and reviewer approval
```

### C. Prompt de planificación por issue

```text
Read AGENTS.md, kb/ACTIVE.md, issue OP-XXX and the relevant Decision Records/contracts.
Inspect the actual repository and git status. Do not implement yet.
Propose a bounded implementation plan, affected files, invariants, tests, risks,
rollback and learning objectives. Identify uncertainties and decisions needing
human approval. Do not expand scope or silently change acceptance criteria.
Return a plan for review.
```

### D. Prompt de implementación

```text
Implement only the approved plan for OP-XXX. Preserve unrelated changes.
Add or update acceptance tests, implement the smallest coherent solution, and
run the applicable repository checks. Do not bypass failing tests or security
controls. Do not perform external actions beyond the approved scope.
Report actual commands and results, unverified items, file changes and risks.
Record the sanitized agent-run log and leave the issue pending human review.
```

### E. Prompt de revisión independiente

```text
Review the diff for OP-XXX against the issue, acceptance criteria, AGENTS.md,
contracts and relevant Decision Records. Act as a reviewer, not an implementer. Prioritize correctness,
security, data isolation, error handling, test gaps and unintended changes.
Provide findings ordered by severity with file/line references, reproduction
steps when feasible and recommended fixes. Distinguish observed defects from
hypotheses. Do not change files or approve on behalf of the human owner.
```

### F. Registro de ejecución agentiva

```markdown
# Agent run — OP-XXX / YYYY-MM-DD / sequence

- Role / tool / model (if known):
- Starting commit and branch:
- Context files consulted:
- Approved task / scope:
- Human decisions and approvals:
- Summary of agent changes:
- Files modified:
- Acceptance criteria mapped to evidence:
- Commands executed and actual results:
- Skipped checks and reasons:
- Review findings / corrections:
- Human verification performed:
- Remaining risks / blockers:
- Final commit or PR reference (if available):
- Status: planned | in progress | pending review | accepted | rejected
```

Registrar solo información necesaria y sanitizada. No almacenar razonamiento privado de modelos, credenciales, datos personales ni contenido sensible. Este registro prueba el proceso observable, no cada decisión interna del agente.

### G. Decision Record template

```markdown
# DR-NNNN — <decision>

Status: Proposed | Accepted | Superseded | Rejected
Date:
Decision owner:
Context:
Decision drivers:
Options considered:
Decision:
Consequences / trade-offs:
Evidence or experiment:
Security and cost considerations:
Review trigger:
Human approval:
Supersedes:
Superseded by:
Date superseded:
```

Create one record per decision in `kb/decisions/`. Candidate topics are not accepted decisions and do not receive IDs until a record is created. When an accepted decision changes, preserve its original rationale, mark it superseded with the date and a link to its successor, and link back to it from the new record. Never delete a superseded record.

### H. Manifiesto de experimento

```yaml
experiment_id: example-only
commit: null
executed_at: null
dataset_version: null
split: dev
corpus_version: null
provider: null
model: null
prompt_version: null
embedding_model: null
retrieval_config: {}
workflow_version: null
budgets: {}
metrics: {}
case_count: null
failed_cases: null
cost_basis: null
human_review_sample: null
limitations: []
```

Los `null` son placeholders deliberados. No se rellenan con resultados ficticios.

### I. Evidence manifest para Career Ops

```yaml
project: OpsPilot AI
experience_type: personal_project
claim: null
status: planned  # planned | implemented | tested | deployed
source_paths: []
commit_or_release: null
verification_commands: []
actual_results: null
limitations: []
candidate_approved: false
```

### J. Nota de aprendizaje (escrita por el propietario)

```markdown
# Increment IXX — Learning notes

## Qué aprendí y cómo funciona
## Qué decisiones tomé y por qué
## Qué implementó el agente y qué revisé o corregí personalmente
## Ejercicio manual realizado y resultado
## Fallos encontrados y cómo los diagnostiqué
## Qué no he comprobado todavía
## Preguntas de entrevista que puedo responder
```

### K. Referencias técnicas a consultar durante cada incremento

Puntos de partida oficiales o de los mantenedores; verificar las versiones, APIs, precios y condiciones vigentes antes de adoptar una dependencia. Esta lista no implica que se haya comprobado su estado actual ni que las herramientas estén instaladas.

- Python: https://docs.python.org/3/
- FastAPI: https://fastapi.tiangolo.com/
- uv: https://docs.astral.sh/uv/
- Pydantic: https://docs.pydantic.dev/
- SQLAlchemy: https://docs.sqlalchemy.org/
- pgvector: https://github.com/pgvector/pgvector
- OpenAI API: https://platform.openai.com/docs/
- LangChain / LangGraph: https://docs.langchain.com/
- MCP: https://modelcontextprotocol.io/
- Langfuse: https://langfuse.com/docs
- Ragas: https://docs.ragas.io/
- scikit-learn: https://scikit-learn.org/stable/
- AWS Bedrock: https://docs.aws.amazon.com/bedrock/
- Terraform: https://developer.hashicorp.com/terraform/docs
- GitHub Actions: https://docs.github.com/actions
- OWASP GenAI Security Project: https://genai.owasp.org/

---
