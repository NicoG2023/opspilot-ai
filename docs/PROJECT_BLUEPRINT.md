# OpsPilot AI

> **Agentic AI Platform for IT Support and Incident Resolution**<br>
> Especificación de producto, arquitectura, requisitos técnicos y roadmap.<br>
> **Versión:** 0.2 · **Estado:** especificación objetivo; implementación incremental

---

## 0. Propósito y alcance de este documento

Este blueprint define el aplicativo OpsPilot AI: problema, capacidades, arquitectura objetivo, contratos, requisitos de calidad, evaluación y roadmap técnico. No constituye evidencia de que una capacidad esté implementada, probada o desplegada.

El objetivo es construir un asistente de investigación de incidentes que combine RAG, modelos de lenguaje, workflows agentivos y herramientas autorizadas para producir reportes verificables. El criterio principal de éxito es evaluar de forma reproducible si RAG mejora los reportes frente a un baseline sin recuperación, manteniendo comparables los casos y la configuración del modelo salvo la recuperación. El conjunto de evaluación y el umbral mínimo de mejora se acuerdan antes de la comparación; deben reportarse también los resultados negativos.

Las decisiones técnicas aceptadas y su justificación se mantienen en `kb/decisions/`; la misión acordada en `kb/mission/CHALLENGE.md`. El estado de ejecución se consulta en `kb/ACTIVE.md`, GitHub Issues, PR, CI y el repositorio. Las instrucciones de trabajo están en `AGENTS.md`, no en este blueprint. Las propuestas de este documento no sustituyen decisiones aprobadas ni autorizan costos, despliegues o cambios de permisos.

Los contratos, capacidades, versiones y métricas objetivo descritos aquí deben verificarse al implementar cada incremento. Código, identificadores y documentación pública preferiblemente en inglés.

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
- [13. Estructura del repositorio](#13-estructura-del-repositorio)
- [14. Estrategia de pruebas y CI](#14-estrategia-de-pruebas-y-ci)
- [15. Roadmap por incrementos](#15-roadmap-por-incrementos)
- [16. Documentación y demostración técnica](#16-documentación-y-demostración-técnica)
- [17. Backlog inicial y riesgos](#17-backlog-inicial-y-riesgos)
- [18. Criterios de cierre del proyecto](#18-criterios-de-cierre-del-proyecto)
- [Anexos técnicos](#anexos-técnicos)

---

## 1. Visión, motivación y objetivos

### 1.1 Problema

Los equipos de soporte e ingeniería investigan incidentes consultando runbooks, documentación, registros, métricas, despliegues anteriores y tickets. La información está dispersa, puede estar desactualizada y no siempre es suficiente para formular un diagnóstico.

OpsPilot AI ayuda a organizar la investigación, recuperar evidencia relevante, consultar herramientas con permisos explícitos y producir un reporte verificable. No sustituye al responsable del incidente ni ejecuta cambios peligrosos en producción.

### 1.2 Propuesta de valor

> Transformar una descripción de incidente en un reporte de investigación sustentado en evidencia, con hipótesis, pasos de diagnóstico y acciones propuestas que un humano puede revisar y aprobar.

Usuarios objetivo: ingenieros de software, SRE, operadores y personal de soporte técnico. La demostración utilizará documentación pública autorizada y datos sintéticos; no se afirmará que existe adopción empresarial real.

### 1.3 Diferenciadores

- Recuperación de conocimiento con referencias verificables, no respuestas libres sin fundamento.
- Agentes con estado, herramientas acotadas, presupuestos y reglas de terminación.
- Aprobación humana antes de efectos externos y trazabilidad de decisiones.
- Comparación experimental entre LLM sin RAG, RAG y Agentic RAG.
- Observabilidad de calidad, latencia, tokens y costos.
- Instalación, operación y evaluación reproducibles.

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
| V1.1 — Dashboard y demo | AWS/Bedrock, dashboard React, experimentos, documentación y demo, clasificador ML | Infraestructura empresarial de alta disponibilidad y operación 24/7 |
| Futuro opcional | Integraciones reales autorizadas, multiusuario avanzado, herramientas adicionales | Cualquier expansión sin una necesidad demostrada |

El MVP debe poder ejecutarse localmente y generar valor antes de que exista el dashboard. La UI no debe bloquear el desarrollo de RAG ni de las evaluaciones.

### 2.3 No objetivos

- Entrenar un LLM desde cero o hacer fine-tuning sin una hipótesis y dataset que lo justifiquen.
- Crear un chatbot genérico o envolver únicamente una API de modelos.
- Ejecutar comandos de shell arbitrarios, reiniciar servicios reales o modificar infraestructura por decisión autónoma de un modelo.
- Procesar datos privados de empleadores o credenciales reales en la demo.
- Añadir Kubernetes, múltiples agentes, una segunda base vectorial o frameworks redundantes sin una necesidad técnica demostrada.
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

Comenzar con un **monolito modular Python** y un proceso worker solo cuando la ingestión o las evaluaciones lo requieran. No comenzar con microservicios distribuidos. La arquitectura inicial reduce la complejidad operativa y favorece pruebas y evolución incrementales.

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
| Lenguaje | Python 3.14 (baseline del entorno, DR-0003); validar compatibilidad al añadir dependencias | Estándar práctico para Applied AI; validar compatibilidad antes de fijar versión |
| Dependencias | uv + `pyproject.toml` + lockfile | Entorno reproducible |
| API | FastAPI, Pydantic | Contratos tipados y API OpenAPI |
| Persistencia | PostgreSQL, SQLAlchemy, Alembic | Datos relacionales y migraciones |
| Vector store | pgvector | Reutilizar PostgreSQL para almacenamiento y recuperación vectorial |
| Búsqueda lexical | PostgreSQL full-text search | Baseline y búsqueda híbrida sin otro servicio obligatorio |
| LLM inicial | SDK directo de OpenAI API o proveedor compatible elegido y registrado en un Decision Record | Control explícito de inferencia, errores, consumo y contratos antes de incorporar orquestación |
| Segundo LLM | Amazon Bedrock | Comparación de proveedores e integración AWS; validar modelos y región |
| Embeddings | API de embeddings o Sentence Transformers | Elegir con experimento de calidad/costo; registrar modelo y dimensión |
| Orquestación | LangGraph; LangChain solo en componentes justificados | Estado, transiciones, herramientas, checkpoints, interrupts |
| MCP | SDK Python oficial; cliente y servidor | Protocolo real, no solo simulación de nombres de herramientas |
| Evaluación | pytest, métricas propias, Ragas opcional | Separar invariantes deterministas de evaluación semántica |
| Observabilidad IA | Langfuse o alternativa compatible, con OpenTelemetry cuando aporte valor | Datasets, trazas y experimentos |
| ML clásico | scikit-learn, pandas, NumPy | Clasificador supervisado reproducible |
| UI | React + TypeScript | Dashboard ligero, no prioridad inicial |
| Calidad Python | Ruff, pytest, mypy | Lint, formato, pruebas, tipos |
| Local | Docker, Docker Compose | Desarrollo sin dependencia cloud permanente |
| Cloud | AWS: ECS/Fargate, RDS PostgreSQL, S3, IAM, CloudWatch, Secrets Manager, Bedrock según necesidad | Despliegue controlado; no activar todos los servicios por defecto |
| IaC / CI | Terraform, GitHub Actions | Automatización y evidencia de ingeniería |

**Decisiones pendientes:** versiones de dependencias futuras, proveedores de embeddings, modelo de generación, disponibilidad regional, esquema de autenticación, transporte MCP, checkpoint store, plataforma de tracing y presupuesto. Se validarán con documentación oficial y pruebas pequeñas; las decisiones aceptadas y su justificación se registrarán en `kb/decisions/`. No se presuponen precios, cuotas, APIs ni compatibilidad de modelos sin verificación vigente.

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

Para calidad semántica, acordar el tamaño de muestra y los objetivos antes de ejecutar la comparación final, utilizando únicamente datos de desarrollo para fijarlos. Como hipótesis inicial de trabajo, buscar Recall@5 >= 0,80 en casos de desarrollo con evidencia etiquetada y una mejora medible de corrección o task success frente al baseline pertinente, sin exceder el presupuesto. Si no se logra, reportar el resultado y justificar cambios. No fabricar una mejora porcentual.

### 10.4 Jueces LLM y revisión humana

- Usar reglas deterministas para formato, citas, herramientas, permisos y estados.
- Usar Ragas o jueces LLM para aspectos semánticos cuando tenga sentido; revisar manualmente una muestra, comparar con rúbrica humana y documentar desacuerdos.
- No asumir que la puntuación de un juez es verdad objetiva; evitar usar el mismo modelo y prompt como única referencia de calidad.
- Reportar errores, distribución por categoría, tamaño de muestra y costo de evaluación.

### 10.5 Tracing y experimentos

Cada run debe correlacionar solicitud HTTP, retrieval, generación, tool calls, checkpoints, aprobación y estado final mediante un identificador. Registrar latencia, modelo, prompt version, token usage, errores y resultados sanitizados. Integrar Langfuse cuando el baseline local esté operativo.

Artefactos esperados: `evaluations/results/<experiment-id>/manifest.json`, resultados por caso, `summary.md`, gráficos cuando aporten valor y referencias a commit/configuración. No guardar secretos ni prompts con información sensible. Distinguir costo medido, costo estimado y consumo no reportado por proveedor.

## 11. Machine Learning tradicional

Objetivo complementario: sugerir una categoría y evaluar si mejora el routing inicial de incidentes.

Clasificador de incidentes con categorías iniciales: database, networking, authentication, application error, deployment failure e infrastructure. Definir reglas de etiquetado y casos ambiguos. Utilizar ejemplos sintéticos revisados y fuentes permitidas, conservando procedencia.

1. Construir baseline de clase mayoritaria.
2. Probar TF-IDF + Logistic Regression o Linear SVM mediante pipeline scikit-learn.
3. Comparar, si aporta valor, con embeddings + clasificador y LLM zero/few-shot.
4. Separar train/validation/test antes del ajuste; vectorización y tuning solo sobre entrenamiento/validación.
5. Medir macro F1, precisión, recall por clase, matriz de confusión, latencia y costo.
6. Versionar dataset, seed, código y artefacto del modelo; documentar limitaciones.

El clasificador puede sugerir un routing inicial pero no autoriza herramientas ni acciones. Mantener el componente desactivable si no mejora la experiencia. Deep learning con PyTorch o fine-tuning queda como ampliación opcional, preferiblemente tras completar el núcleo RAG y la investigación agentiva.

## 12. Infraestructura y AWS

### 12.1 Local primero

- Docker Compose para API, PostgreSQL con pgvector y servicios de demostración.
- Migraciones Alembic y seed de incidentes/documentos.
- Fake LLM determinista para pruebas offline y CI de PR; proveedor real bajo perfil explícito.
- Entorno con uv y lockfile, `make check` como gate local y de CI (DR-0003). Los comandos de demo, migración y evaluación se incorporarán cuando las capacidades correspondientes existan; consultar el README para comandos disponibles.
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

Validar soporte de extensión pgvector en la versión de RDS seleccionada, disponibilidad de modelos Bedrock en región, permisos IAM, red y costos antes de desplegar. Usar un solo entorno de demostración controlado. Kubernetes no es requisito; solo se considerará si existe una necesidad operativa demostrada.

### 12.3 Presupuesto y operación

- Definir presupuesto mensual y por experimento explícitamente antes de activar APIs de pago o crear AWS resources. No se fija aquí una cifra porque depende de decisiones del propietario.
- Estimar costos de RDS, Fargate, red, balanceador, NAT si aplica, almacenamiento, tracing y tokens antes de `terraform apply`.
- Configurar AWS Budgets/alertas; entender que una alerta no es un hard cap y puede llegar con retraso.
- Evitar recursos persistentes costosos cuando baste una sesión demostrativa. Revisar conectividad segura sin abrir bases de datos a Internet.
- Usar IAM de mínimo privilegio y roles temporales cuando sea posible; no compartir credenciales con el agente.
- Plan y revisión humana antes de `terraform apply`/`destroy`, migraciones destructivas o habilitar exposición pública.
- Smoke test, evidencia del despliegue, logs sanitizados y teardown verificable; revisar recursos residuales y facturación.

No presentar como desplegado un entorno que solo se haya planificado o ejecutado en Docker Compose.

## 13. Estructura del repositorio

Estructura objetivo orientativa, no inventario del repositorio ni requisito de crear todos los directorios. Crear módulos únicamente cuando sean necesarios. Mantener módulos importables bajo `src/opspilot/`, evitando duplicación entre `apps/api` y el paquete de dominio.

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
│   └── workflows/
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
    ├── security/
    ├── benchmarks/
    └── demo/
```

El bootstrap puede empezar únicamente con documentación, un paquete mínimo, tests y CI; no es necesario generar decenas de archivos vacíos. Revisar licencias antes de publicar código, corpus, datasets o documentación de terceros.

## 14. Estrategia de pruebas y CI

### 14.1 Pirámide de verificación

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

### 14.2 Pipeline mínimo

El gate base `make check` incluye formato, lint, tipos, pruebas y build. Ampliar las verificaciones de PR con integración local, migraciones y detección de secretos cuando corresponda al alcance del incremento. Build de contenedor y smoke test cuando exista Dockerfile. Reportar cobertura de código para localizar brechas, no como sustituto de calidad o métrica de RAG.

Merge o ejecución manual autorizada: suites completas, evaluación pequeña con proveedor real si se habilitó, build reproducible. Despliegue AWS mediante workflow separado, sujeto a aprobación y revisión de Terraform plan. No conceder credenciales cloud a PR no confiables.

### 14.3 Evidencia de aceptación técnica

Cada capacidad se considera disponible cuando cumple sus criterios observables, cuenta con pruebas pertinentes y documentación suficiente para reproducirla. Registrar limitaciones, fallos y verificaciones omitidas; no considerar un despliegue exitoso sin un smoke test real. La revisión y aprobación de cambios se rigen por `AGENTS.md` y el flujo de PR.

## 15. Roadmap por incrementos

MVP tras I03; V1 tras I05; V1.1 tras I08. I06 (ML) es complementario. Los IDs siguientes identifican unidades técnicas del roadmap; no son un tracker de estado ni requieren necesariamente un issue de GitHub por cada ID. Las tareas y su orden se concretan según sus dependencias y decisiones aprobadas. Consultar GitHub y `kb/ACTIVE.md` para el estado real.

| Incremento | Resultado | Dependencias |
|---|---|---|
| I00 | Base técnica reproducible y CI | Ninguna |
| I01 | Backend y datos locales | I00 |
| I02 | LLM baseline directo | I01 |
| I03 | MVP RAG evaluado | I02 |
| I04 | Agentic investigation | I03 |
| I05 | Seguridad, evaluación y observabilidad | I04 (evaluación básica desde I02) |
| I06 | Clasificador ML opcional | I03; parcialmente independiente de I04 |
| I07 | AWS / Bedrock | I05 |
| I08 | Dashboard y demo | I05; incorporar I06/I07 si completos |

### I00 — Base técnica del aplicativo

**Objetivo:** disponer de una base Python instalable, comprobable y reproducible antes de implementar funcionalidades de producto.

- OP-001: disponer del repositorio y resolver condiciones de licencia y distribución aplicables.
- OP-002: establecer el alcance del producto, sus decisiones técnicas iniciales y roadmap.
- OP-003: configurar el paquete Python 3.14 mínimo y el harness local reproducible con `uv`, Hatchling, Ruff, mypy, pytest y GNU Make.
- OP-004: configurar GitHub Actions para ejecutar `make check` en el mismo entorno Python 3.14.

**Gate I00:** desde una copia limpia, `uv sync --locked` y `make check` pasan; el paquete es importable, las instrucciones de instalación son reproducibles y CI ejecuta el gate en GitHub. No requiere llamadas pagas ni recursos cloud. Decisiones de entorno y harness: [DR-0003](../kb/decisions/DR-0003-python-bootstrap-and-harness.md). El cierre y su evidencia se registran en las fuentes de estado del proyecto.

### I01 — Python y backend foundation

- OP-101: modelos de dominio, schemas Pydantic, errores y endpoints de salud.
- OP-102: PostgreSQL, SQLAlchemy/Alembic y Docker Compose; migración y seed reproducibles.
- OP-103: API de incidentes, validación, autenticación/alcance inicial y pruebas de contrato.
- OP-104: persistencia de runs, logs estructurados y correlation IDs; tests de fallos y autorización.

**Gate I01:** crear/consultar incidentes desde una instalación limpia; migraciones, unit/integration tests y contratos verificados; no dependencia de LLM.

### I02 — LLM Engineering

- OP-201: seleccionar proveedor inicial y registrar la decisión aprobada en `kb/decisions/`; comprobar documentación, credenciales locales y presupuesto autorizado.
- OP-202: adaptador SDK directo, structured outputs Pydantic, fake provider, retries/timeout y registro de usage.
- OP-203: prompt versionado y reporte baseline sin RAG; validación de formato y tratamiento de fallos.
- OP-204: dataset de desarrollo inicial y runner de evaluación; una pequeña prueba real solo con permiso.

**Gate I02:** baseline reproducible, salida válida, manejo de errores probado y primer informe de evaluación sin datos inventados. Streaming opcional.

### I03 — RAG

- OP-301: corpus inicial autorizado, metadata y licencias; ingestión idempotente de Markdown/texto/PDF.
- OP-302: chunking, embeddings, pgvector y búsqueda lexical; medir retrieval en casos etiquetados.
- OP-303: búsqueda híbrida y comparación de estrategias de chunking/top_k; rerank solo con hipótesis medible.
- OP-304: generación grounded con citas verificadas, abstención, aislamiento por ámbito y comparación A/B.
- OP-305: documentar MVP, reproducir demo local y realizar revisión de seguridad preliminar.

**Gate I03:** pipeline completo de documento a reporte, fuentes navegables, evaluación retrieval/generation separada y comparación contra baseline. Casos sin evidencia deben devolver limitaciones.

### I04 — Agentic AI y MCP

- OP-401: state schema, nodos LangGraph, routing y límites de loops; fake LLM para tests.
- OP-402: servidor MCP de demostración, herramientas de lectura y cliente autorizado; tests de contratos y errores.
- OP-403: checkpoints, reanudación, cancelación y persistencia de resultados de herramientas.
- OP-404: propuesta de ticket simulado, approval gate, autorización, idempotencia y reconciliación.
- OP-405: reporte final con citas y evidencias de tools; E2E de éxito, abstención, fallo y rechazo.

**Gate I04:** investigación multistep reproducible; ninguna escritura antes de aprobación válida; límites, cancelación y reanudación verificados. El sistema sigue funcionando si una herramienta falla.

### I05 — Evaluación, LLMOps y seguridad

- OP-501: ampliar dataset hacia 100–200 casos si es viable; congelar test y rubric; mantener procedencia.
- OP-502: runner comparativo A/B/C, métricas de retrieval, generación, tools y task success; registrar configuración y costos.
- OP-503: tracing, Langfuse o alternativa y dashboards básicos de errores, tokens y latencia.
- OP-504: suite adversarial: injection, permisos, citas falsas, límites, approvals y duplicados.
- OP-505: comparar resultados, revisar muestra humana, documentar limitaciones y reproducir regresiones.

**Gate I05:** informe reproducible, comparación contra baselines, invariantes de seguridad probados y costos/latencia medidos o marcados como no disponibles. No se exige inventar una mejora si el experimento no la encuentra.

### I06 — Machine Learning tradicional (complementario)

- OP-601: definir taxonomía y dataset etiquetado; splits sin leakage.
- OP-602: entrenar baseline mayoritario y TF-IDF + clasificador lineal; pipeline reproducible.
- OP-603: comparar con LLM y opcionalmente embeddings + clasificador; métricas por clase, costo y latencia.
- OP-604: integrar sugerencia de routing si aporta valor; documentar límites y reproducibilidad.

**Gate I06:** reporte real con macro F1, matriz de confusión y baseline; artefacto reproducible. No presentar dataset sintético como validación real de empresa.

### I07 — AWS y LLMOps

- OP-701: comparar arquitectura, precios y disponibilidad; registrar las decisiones aprobadas de presupuesto y modelo; revisar el Terraform plan.
- OP-702: adaptador Bedrock, pruebas de capabilities y comparación pequeña con proveedor inicial.
- OP-703: módulos Terraform de recursos mínimos, IAM, secretos, red y observabilidad; checks de IaC.
- OP-704: despliegue autorizado, smoke test y trazas; documentar evidencia y teardown.

**Gate I07:** solo marcar como desplegado si existen recursos comprobados y smoke test real. Si el presupuesto o permisos impiden el despliegue, entregar IaC validada, plan y limitación; no confundir con deployment exitoso.

### I08 — Dashboard y demo

- OP-801: dashboard React con incidentes, reporte, citas, estado y errores.
- OP-802: vista de approval y trazabilidad; no mostrar datos privados; UX de cancelación y accesibilidad básica.
- OP-803: README inglés, diagramas, Decision Records, comandos de reproducción, informe de evaluación y demo grabada.
- OP-804: validar security checklist, licencias y ausencia de secretos; revisar la release.
- OP-805: preparar una release reproducible y documentar las capacidades efectivamente implementadas, probadas y desplegadas.

**Gate I08:** la documentación permite reproducir una demo local, inspeccionar arquitectura, resultados y limitaciones; la release incluye las verificaciones de seguridad y licencias aplicables.

## 16. Documentación y demostración técnica

### 16.1 Entregables del aplicativo

| Artefacto | Propósito |
|---|---|
| README en inglés | Instalación, uso, configuración y límites |
| Decision Records y diagramas | Arquitectura, decisiones y alternativas consideradas |
| Contratos HTTP y MCP | Interfaces, invariantes y comportamiento ante errores |
| Dataset y manifests | Procedencia, reproducibilidad, casos y splits |
| Evaluation report | Resultados de baselines, calidad, costos y fallos |
| Suites automatizadas | Invariantes, seguridad, contratos y regresiones |
| Trazas sanitizadas | Ejecuciones, retrieval, herramientas, presupuestos y errores |
| Cloud smoke report | Despliegue AWS, verificación y teardown si se realiza |
| Demo local | Flujo de investigación reproducible con datos permitidos |

### 16.2 Escenario de demostración

1. Registrar un incidente sintético y recuperar fuentes.
2. Mostrar tool calls, evidencia y limitaciones del reporte cuando estén disponibles.
3. Proponer un ticket, rechazarlo o aprobarlo en sandbox y mostrar la auditoría (V1).
4. Mostrar comparación A/B y, en V1, A/B/C, costos y casos de fallo o abstención.

Distinguir capacidades planificadas, implementadas, probadas y desplegadas. No afirmar adopción, escala empresarial, resultados cuantitativos ni disponibilidad operativa sin evidencia.

## 17. Backlog inicial y riesgos

Priorizar los issues I00–I05. I06–I08 agregan capacidades complementarias y una demo, no deben bloquear un MVP demostrable. Las integraciones reales, multiagente, PyTorch, Kubernetes, fine-tuning y otra base vectorial quedan en backlog opcional, sujetos a necesidad y presupuesto.

| Riesgo | Impacto | Respuesta |
|---|---|---|
| Alcance excesivo | Alto | MVP local primero; congelar P0; UI, ML y AWS en fases posteriores |
| Complejidad prematura de frameworks | Alto | SDK y retrieval directo antes de LangGraph; añadir orquestación solo cuando el baseline funcione |
| Evaluación sesgada o leakage | Alto | Dataset versionado, splits y casos negativos; revisión humana |
| Costos cloud o LLM | Alto | Fake provider, presupuesto, alerts y teardown |
| Ingestión de datos no autorizados | Alto | Corpus sintético/público permitido y metadata de licencia |
| Tool calls inseguros | Alto | Allowlist, límites, autorización fuera del LLM y pruebas adversariales |
| Cambios de librerías / proveedores | Medio | Lockfile, Decision Records y adaptadores pequeños; revisar documentación vigente |
| Resultados no reproducibles | Medio | Demo sanitizada y manifests reproducibles; no publicar secretos |

### Decisiones pendientes del propietario

- Condiciones de licencia y distribución, si aún no están resueltas.
- Proveedor/modelo de inferencia y embeddings iniciales.
- Presupuesto máximo para APIs y AWS; región, acceso y condiciones de despliegue.
- Autenticación de demo y política de publicación de datos/trazas.
- Alcance de ML tradicional antes de publicar V1.1.

Ninguna de estas decisiones autoriza automáticamente compras, despliegues o publicación. El bootstrap puede avanzar sin resolverlas todas.

## 18. Criterios de cierre del proyecto

### MVP — Core RAG

- [ ] Instalación local reproducible, API e incidentes persistentes.
- [ ] Ingestión autorizada con metadata, chunking, embeddings y búsqueda.
- [ ] Reportes estructurados con citas válidas y abstención.
- [ ] Baselines LLM-only/RAG evaluados en dataset versionado.
- [ ] Tests, documentación técnica y reproducción del MVP.

### V1 — Agentic Investigation

- [ ] Workflow LangGraph con estado, límites, checkpoints y manejo de fallos.
- [ ] Servidor y cliente MCP funcionando con herramientas de lectura.
- [ ] Ticket simulado protegido por aprobación e idempotencia.
- [ ] Suite de seguridad y evaluación A/B/C reproducible.
- [ ] Trazabilidad, costos y latencia reportados; limitaciones explícitas.
- [ ] Pruebas y documentación de los componentes principales.

### V1.1 — Dashboard y demo

- [ ] Dashboard o demo funcional con evidencia, citas y aprobaciones.
- [ ] README inglés, Decision Records, informe de evaluación, instrucciones y video.
- [ ] Clasificador ML y/o segundo proveedor documentados si se completaron.
- [ ] Despliegue AWS verificable si se autorizó y completó; de lo contrario, limitación documentada.
- [ ] Release revisada, sin secretos, con licencias y datos permitidos.

Un componente opcional no completado no invalida el MVP. No se declarará una capacidad disponible sin evidencia de implementación y verificación.

## Anexos técnicos

### A. Manifiesto de experimento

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

### B. Referencias técnicas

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
