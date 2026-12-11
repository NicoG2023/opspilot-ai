# OpsPilot AI — misión y criterios de éxito

## Misión

OpsPilot AI ayuda a ingenieros de software, SRE, operadores y personal de soporte a investigar incidentes técnicos. Reúne evidencia de documentación y fuentes de diagnóstico permitidas y la organiza en un reporte verificable con citas, hipótesis, información faltante y pasos recomendados.

El reto principal del proyecto es demostrar rigurosamente si, y en qué casos, la recuperación aumentada por generación (RAG) mejora esos reportes frente a un modelo que responde sin recuperar documentos. La investigación asistida apoya el juicio del operador; no promete determinar siempre la causa raíz ni resolver el incidente.

La primera demostración usará un escenario acotado, como un servicio de pagos que devuelve HTTP 503 después de un despliegue, junto con documentación autorizada y datos sintéticos.

## Criterios de éxito

El objetivo principal se habrá alcanzado cuando una evaluación reproducible muestre que RAG mejora la calidad de los reportes para los casos definidos, de acuerdo con criterios establecidos antes de ejecutar la comparación.

- **Comparación justa:** evaluar RAG y el baseline sin recuperación sobre los mismos casos, con el mismo modelo y configuración, salvo la recuperación de contexto.
- **Evaluación definida de antemano:** usar un conjunto de incidentes versionado y criterios explícitos para valorar corrección, respaldo de las afirmaciones por las citas y reconocimiento de evidencia insuficiente.
- **Mejora demostrada:** los reportes con RAG superan al baseline según las métricas acordadas, sin degradar de forma inaceptable la calidad de las citas ni aumentar las afirmaciones sin sustento.
- **Reproducibilidad y transparencia:** documentar el método, la configuración, las métricas, los fallos observados y los costos y la latencia relevantes para que otra persona pueda repetir la evaluación.
- **Umbral previo:** acordar y registrar el tamaño del conjunto de evaluación y la mejora mínima aceptable antes de correr la comparación. Esos valores siguen pendientes; no deben elegirse a partir de los resultados observados.

Si la evaluación no muestra una mejora suficiente, el proyecto habrá producido evidencia útil, pero no habrá cumplido su objetivo principal de demostrar una mejora de RAG.

## Límites del proyecto

- Es una herramienta enfocada en investigar incidentes, no un chatbot de propósito general.
- Sus reportes son asistencia para el diagnóstico, no una garantía de causa raíz o resolución.
- No ejecuta comandos arbitrarios, reinicia servicios reales ni modifica producción de forma autónoma. Toda acción con efectos externos requiere autorización y aprobación humana explícitas.
- La demostración no procesa datos privados de empleadores ni credenciales reales. Usa datos sintéticos y documentación con uso permitido.
- No entrena un modelo de lenguaje desde cero ni hace fine-tuning sin una hipótesis y datos que lo justifiquen.
- El MVP se centra en API, ingesta documental, RAG con citas, reportes y evaluación básica. La prioridad es medir RAG antes de ampliar el producto.
- Dashboard, ML clásico, AWS y herramientas de escritura son posteriores u opcionales; no son requisitos para demostrar el objetivo del MVP.
- No se incorporan microservicios, múltiples agentes, Kubernetes ni varias bases vectoriales sin una necesidad demostrada.
- No se afirmarán adopción empresarial, operación de producción, métricas ni capacidades que no estén implementadas y verificadas.
