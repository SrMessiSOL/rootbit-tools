# Rootbit · Estado de ejecución

**Hito activo 4.1 — Experiencia de desarrollo.** La fase 4.0 cerró con la [publicación verificada](reports/c08/4.0.0/publication.md). D01 requiere una instalación limpia y un primer programa en menos de cinco minutos medidos por usuarios nuevos. La prueba automática de instalación no acredita ese objetivo.

## C01 · Fuentes y versiones

| Superficie | Referencia observada al adoptar el plan | Función |
|---|---|---|
| [rootbit](https://github.com/SrMessiSOL/rootbit) | README 3.5.0 | Repositorio público principal y sitio |
| [rootbit-dev](https://github.com/SrMessiSOL/rootbit-dev) | README 3.7.0 | Desarrollo previo |
| [rootbit-tools](https://github.com/SrMessiSOL/rootbit-tools) | DX 1.2, CLI 3.7.3 | Herramientas distribuidas |
| [PyPI](https://pypi.org/project/rootbit-solana/3.7.3/) | 3.7.3 | Referencia histórica para migración y recuperación |
| [VSIX](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/vscode-v3.7.2) | 3.7.2 | Descarga pública en GitHub |
| [Versión publicada](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/v4.0.0) | CLI 4.0.0 y ABI 1.0 | [PyPI](https://pypi.org/project/rootbit-solana/4.0.0/), DX 1.3 y VSIX 3.8.0 en vista previa |

La matriz local registra versiones de componentes independientes. El compilador sigue definiendo la versión del wheel mediante rb.__version__. El empaquetado valida que el contenido de la CLI, las guías, la extensión y el kit corresponda a esta matriz. La matriz inicial es histórica. El perfil nativo local pasó a ABI 1.0 en C03.
[Reproducción local y ensayo de migración](reports/consolidation/README.md). Dos exportaciones limpias coincidieron en los ocho hashes. El proyecto de prueba compiló, pasó su prueba y se verificó con Z3.

[C01 cerrado localmente](reports/c01/README.md). La fuente de integración es SrMessiSOL/rootbit. La web se mantiene en rootbit y el código distribuido de 4.0.0 en rootbit-tools. [C02 cerrado localmente](reports/c02/README.md). Perfil predeterminado, diagnóstico estable y formatos RB 05 y 6.1. Regresión 74 de 74.

## Evidencia y bloqueos

- [C03 cerrado localmente](reports/c03/README.md). ABI nativa 1.0, regresión 76/76 y 24 ejecuciones verificadas en LiteSVM.
- [C04 cerrado para el ELF fijado](reports/c04/README.md). Pruebas por composición de los divisores y cinco operaciones, 2117 casos en LiteSVM y regresión 78/78. Ver supuestos y cobertura en el informe.
- [C05 cerrado para las regresiones históricas](reports/c05/verified/README.md). bands40 recupera ambas operaciones con prioridad. Pierde en 72 casos de frontera. reuse40 conserva el orden y evita esas pérdidas frente a dev6. Regresión 82/82. Perfiles experimentales separados.
- C06 cerrado con el [control reproducible](reports/c06/control/README.md). 106,72 CU, 5.984 bytes y 13/14. O04 conserva los objetivos pendientes.
- C07 cerrado. [Metodología y límites](reports/c07/public.md) publicados por separado. Las referencias son de los mantenedores.
- C08 cerrado. [Publicación y pruebas](reports/c08/4.0.0/publication.md) y [revisión previa](reports/c08/4.0.0/README.md).

## Distribución pública

El fundador autorizó la publicación de [Rootbit 4.0.0](https://rootbit.org/4.0/). Las verificaciones conservan las metas competitivas de O04 en 4.4.

## Cambios del plan

2026-12-23 · El fundador pidió trasladar los objetivos pendientes de C06 para priorizar la preparación de la versión estable. [O04](ROADMAP.md) exige la reproducción de Crust y conserva los umbrales en la fase 4.4. C07 y C08 mantienen sus requisitos de publicación.

## D01 · Primer proyecto

Rama local de desarrollo 4.1.0.dev1. El comando quickstart crea, compila y prueba el proyecto inicial. Se comprobó la paridad de la CLI portátil y el wheel con la instalación pública 4.0.0. El [protocolo de medición](reports/d01/README.md) separa el tiempo del comando del tiempo real de instalación y aprendizaje. Faltan mediciones de usuarios nuevos.

4.1.0.dev2 · Se incorporó rootbit pkg y el modo --locked de check, build y test. Se verificaron los paquetes de Windows y Linux, el archivo de bloqueo y el [kit local para usuarios nuevos](reports/d01/README.md). La regresión completa pasó 104/104 pruebas. Sin mediciones humanas todavía. D01 continúa abierto y D02 en espera.

El fundador aprobó la beta D01 y el trabajo paralelo en D02 dentro de 4.1. El kit bilingüe incorpora start.html en inglés e inicio.html en español. Ambos usan el mismo wheel verificado de 4.1.0.dev2. Los criterios de D01 requieren usuarios reales. PyPI permanece en 4.0.0.

## D02 · Simulación parametrizada

La [beta pública de D01](https://rootbit.org/beta/) conserva 4.1.0.dev2 y requiere revisión humana. El panel no cierra el criterio. La rama local 4.1.0.dev3 incorpora [generación determinista y reproducción](reports/d02/README.md). La CLI portátil y el wheel coincidieron en los 32 casos del ejemplo. D02 sigue abierto.

4.1.0.dev4 · D02 completo en la rama local. [Evidencia y ejemplos](reports/d02/README.md) de generación de hasta 16 entradas, reducción acotada y mapas de líneas para build, debug y trace. Regresión sin red de 112/112. Coincidieron los 10.000 resultados de dos entradas y los 32 del ejemplo original entre el wheel y la CLI portátil. La consulta de la beta en GitHub no encontró respuestas. D01 sigue pendiente de participantes reales. D03 permanece abierto. Sin cambios de distribución pública.

## D03 · Herramientas de proyecto

El fundador autorizó avanzar con D03 en paralelo mientras D01 espera participantes, sin publicar. La consulta de GitHub no encontró resultados D01. La versión local 4.1.0.dev5 integra documentos abiertos con dependencias verificadas, documentación Markdown, VSIX 3.9.0 y simulación en el playground local. Regresión sin red de 117/117. [Evidencia y pendientes](reports/d03/README.md). D03 continúa abierto hasta validar el editor, completar el navegador autónomo y publicar en Marketplace con autorización.

4.1.0.dev6 · [D03 local](reports/d03/README.md) con compilación WebAssembly sin servidor de compilación, índice de proyectos locales y pruebas de VSIX 3.9.1 en VS Code 1.105.1. Regresión 118/118. D03 sigue abierto por Marketplace. D01 espera primeras experiencias humanas. GitHub no mostró respuestas de la beta. Sin publicación.
