# Rootbit · Plan maestro vinculante

**Write it. Prove it. Run it.** Lenguaje de código abierto, sin token, orientado a la comunidad, para que humanos y agentes escriban programas de Solana eficientes y verificables.

## Regla de ejecución

Este documento fija el alcance aprobado por el fundador. El orden de las ocho fases es obligatorio. La primera fase con criterios pendientes determina el trabajo actual. Las fechas son metas de planificación. Una fase completa habilita la siguiente inmediatamente, aunque quede tiempo en el calendario. Una fecha cumplida jamás habilita saltarse pruebas.

1. Al comenzar, leer las instrucciones de seguridad y ejecutar `python3 -I tools/roadmap.py`. Elegir una tarea del primer hito abierto. Se pueden resolver dependencias y trabajar en paralelo dentro de ese hito.
2. Antes de cambiar código, identificar el criterio, la métrica y el riesgo de regresión. Preservar ejemplos y prototipos previos. Su mera existencia no demuestra que estén terminados.
3. Al cerrar un criterio, marcar su casilla y registrar en la misma línea, después de ` | `, la ruta relativa a un informe versionado con revisión, comandos, resultados, limitaciones y hashes aplicables. Ejecutar las pruebas y el control del plan. Si falta evidencia, dejar la casilla abierta.
4. Conservar el registro de avances en [STATUS.md](STATUS.md). En cada entrega informar qué cambió, qué se probó, qué falta y cuál es el próximo criterio. Las tareas ajenas al plan quedan en espera. Los cambios de alcance, orden, umbrales o excepciones requieren decisión explícita del fundador registrada con motivo y consecuencias.
5. Seguridad, correcciones que preserven la integridad de los resultados y recuperación de fallos tienen prioridad. Mantener aislamiento, firmas, revisión y aprobación del responsable. Pasar un control local no autoriza publicar, fusionar, desplegar ni firmar transacciones.

## Decisión del fundador · 2026-12-23

El fundador pidió trasladar formalmente los objetivos pendientes de C06 para preparar la versión estable sin condicionar su distribución al rendimiento competitivo. C06 conserva la reproducción de la comparación realizada. O04 incorpora las metas pendientes en 4.4, después de las optimizaciones del compilador. Los umbrales originales se mantienen. El [control de C06](reports/c06/control/README.md) utiliza el ELF anterior de Crust y registra un empate. Este cambio no acredita las metas de O04 ni autoriza fusionar o publicar.

## 4.0 · Consolidación y estabilidad

- [x] C01 Definir una fuente canónica y una matriz de versiones entre los repositorios, CLI, PyPI, VSIX, SDK, web y ejemplos. Verificar artefactos reconstruibles y guía de migración. | reports/c01/README.md
- [x] C02 Estabilizar la semántica, tipos y errores del lenguaje. Documentar la IR binaria, su versión, compatibilidad y vectores de prueba. | reports/c02/README.md
- [x] C03 Congelar ABI 1.0 con esquema, validador, clientes y pruebas independientes de interoperabilidad. Distinguir paridad de bytes, ejecución y estado. | reports/c03/README.md
- [x] C04 Completar la verificación pendiente del divisor y las rutas financieras, uniendo modelos, instrucciones, invariantes y supuestos. Documentar cobertura y límites. | reports/c04/README.md
- [x] C05 Separar las optimizaciones de Claim y Remove Liquidity, resolver regresiones conocidas y generalizar los pases fuera del programa financiero fijado. | reports/c05/verified/README.md
- [x] C06 Consolidar benchmarks reproducibles con un único ELF de Rootbit inferior a 6.000 bytes, 100.000 casos nuevos por operación, 12 participantes, semántica comparable, hashes y resultados por entrada. Identificar la versión de cada referencia y separar mediciones de declaraciones externas. | reports/c06/control/README.md
- [x] C07 Extender las pruebas CPI y Token-2022 a implementaciones externas comparables. Publicar metodología, cobertura y límites de las comparaciones por separado. | reports/c08/4.0.0/publication.md
- [x] C08 Cerrar sin regresiones funcionales conocidas, con 100 % de builds oficiales reproducibles y versiones públicas coherentes. Preparar revisión, notas, recuperación y publicación autorizada de la versión estable. | reports/c08/4.0.0/publication.md

## 4.1 · Experiencia de desarrollo

El fundador aprobó trabajar en D02 mientras se valida D01. D01 permanece abierto hasta revisar entre 5 y 10 primeras experiencias humanas. Medir sobre el total de participantes válidos, incluidos intentos incompletos. Se requiere al menos 90 % de finalización, 80 % de programas funcionales en menos de 300 segundos, 80 % de finalizaciones sin asistencia y facilidad media de al menos 8/10. Una primera experiencia por persona. No contar pruebas automáticas ni redondear para aprobar.

- [ ] D01 CLI unificada, gestión de paquetes y lockfiles, instalación limpia y primer programa funcional en menos de cinco minutos medidos por usuarios nuevos.
- [x] D02 Framework de pruebas, parámetros, generación de casos por propiedades, simulación y depuración con mapas de código fuente. | reports/d02/README.md
- [ ] D03 LSP semántico de proyecto, integración con editores, publicación en VS Code Marketplace, documentación generada y playground completo en navegador.

## 4.2 · Biblioteca estándar de Solana

- [ ] S01 Core, matemáticas de precisión fija, colecciones, cuentas, ciclo de vida, PDA, CPI tipadas y System Program. Tipos de activos, permisos, unidades y redondeo.
- [ ] S02 SPL Token, Token-2022 por extensión, cuentas asociadas, Metaplex, oráculos, utilidades financieras, serialización compatible y testing.
- [ ] S03 Completar los cinco programas P0 con la definición de entrega del catálogo. Incluir especificaciones, ejemplos, pruebas y documentación por módulo.

## 4.3 · Verificación nativa

- [ ] V01 Contratos de funciones con requires, ensures, invariant, assert, old y proves. Modelar transiciones, autorización, límites, comisiones, conservación de activos y CPI.
- [ ] V02 Generar contraejemplos y certificados reproducibles. Separar prueba, refutación, desconocido y tiempo agotado. Vincular fuente, IR, optimizaciones y ELF.
- [ ] V03 Entregar manifiesto, dependencias, parámetros, hashes, IDL, presupuesto, propiedades demostradas, supuestos y pendientes. Integrar reconstrucción verificable de Solana y Observatory con niveles de evidencia.

## 4.4 · Compilador avanzado

- [ ] O01 SSA, análisis global de flujo de datos, registros, constantes, código muerto, expresiones comunes y optimización entre funciones.
- [ ] O02 Rangos, superoptimización de bloques, perfiles, presupuestos verificables y objetivos compute, size y balanced. Rechazar candidatos sin equivalencia demostrada.
- [ ] O03 Evaluar programas arbitrarios propios y externos con métodos independientes y medir también tiempo de compilación. Completar catálogo P1.
- [ ] O04 Cumplir las metas trasladadas desde C06. Validar independientemente la referencia de Crust de 9.952 bytes fijada en reports/c06/control/README.md. Medir en un único ELF de Rootbit inferior a 6.000 bytes una media inferior a 100 CU y 14/14 victorias estrictas sin empates. Usar 100.000 casos nuevos por operación, 12 participantes, semántica comparable, hashes y resultados por entrada.

## 4.5 · Desarrollo con IA

- [ ] A01 MCP, SDK de agentes, diagnósticos JSON, documentación llms.txt, skills y herramientas de compilación, simulación y verificación. Mantener aisladas la firma y la publicación.
- [ ] A02 Especificaciones asistidas, explicación de contraejemplos, dataset público y evaluación comparada del tiempo hasta obtener programas funcionales y verificables.

## 4.6 · Interoperabilidad

- [ ] I01 IDL compatible con Anchor, importación de interfaces, Borsh, clientes TypeScript y Rust, SDK Python, wallets y CPI hacia programas existentes.
- [ ] I02 Migración incremental, exploradores y pruebas cruzadas. Completar catálogo P2 y documentar compatibilidad por versión.

## 5.0 · Madurez para producción

- [ ] P01 Auditoría externa y revisión independiente de demostraciones, hallazgos resueltos, pruebas repetidas, especificación estable y compilador reproducible.
- [ ] P02 Política de seguridad, divulgación responsable, compatibilidad, documentación de riesgos, experiencia en Devnet y aplicaciones externas reales.
- [ ] P03 Completar evaluación del motor de perpetuos P3 y revisión de preparación para producción. Decisión explícita del responsable antes de distribuir.

## Catálogo y adopción

Cada programa de referencia debe incluir implementación completa, tests, especificación, invariantes, benchmark, cliente TypeScript, documentación, demostración autorizada en Devnet y evidencia reproducible. Las dependencias de fases posteriores se registran explícitamente. Los ejemplos P0 usan clientes específicos antes de automatizar la generación en 4.6.

| Prioridad | Programas |
|---|---|
| P0 | Counter, Token Vault, Escrow, Token Vesting, Multisig |
| P1 | Staking, Token Launchpad, AMM de producto constante, Lending, Order Book |
| P2 | Governance DAO, AMM de liquidez concentrada |
| P3 | Perpetuals Engine |

Mantener desafíos neutrales, Academy, Built with Rootbit, candidatura a Linguist y colaboración en estándares abiertos de benchmarks, evidencias y ABI. Validar despliegues con reconstrucciones y atribución, sin inferir autoría solo por formato. Medir retención a 90 días, primera compilación, costo real, tiempos de compilación, errores detectados y propiedades demostradas. Priorizar adopción independiente y recurrente.

Academy cubre primer programa, cuentas, PDA, CPI, SPL, escrow, vault, aritmética financiera, verificación y AMM. Mantener el núcleo en un repositorio común durante la consolidación. Evaluar grants, patrocinio y donaciones sin condicionar el acceso al lenguaje.

## Calendario y objetivos aspiracionales

Los períodos del plan original guían la capacidad. Los hitos técnicos anteriores determinan el orden. Las metas intermedias de adopción no habilitan releases ni justifican relajar criterios.

| Días | Objetivo de trabajo |
|---|---|
| 1–15 | Consolidación y candidata 4.0 |
| 16–30 | CLI, editor y testing |
| 31–45 | Biblioteca, vault, escrow y tokens |
| 46–60 | Contratos e invariantes |
| 61–75 | Superoptimización general |
| 76–90 | Academy, SDK y adopción externa |

El esfuerzo previsto se reparte entre compilador 25 %, verificación 25 %, experiencia de desarrollo 20 %, biblioteca 15 %, seguridad y calidad 10 %, comunidad y documentación 5 %.

| Indicador | 90 días | 6 meses | 12 meses |
|---|---:|---:|---:|
| Estrellas | 250 | 1.000 | 3.000 |
| Contribuidores | 10 | 30 | 75 |
| Proyectos externos | 15 | 50 | 150 |
| Programas de referencia | 5 | 10 | 15 |
| Programas Mainnet verificados | 3 | 15 | 50 |
| Benchmarks comparables | 25 | 50 | 100 |
| Tutoriales | 15 | 40 | 80 |
| Bibliotecas oficiales | 5 | 12 | 25 |
| Auditorías independientes | Preparación | 1 | 2 |

El catálogo inicial contiene 13 programas. Los dos adicionales de la meta anual requieren selección por el fundador. Las metas dependen de recursos, participación externa y resultados verificables.
