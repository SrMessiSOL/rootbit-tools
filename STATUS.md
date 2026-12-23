# Rootbit · Estado de ejecución

**Hito activo 4.0 — Consolidación.** Tarea activa C05. Ningún hito está cerrado. La versión experimental 4.0.0.dev6 sigue en desarrollo. Las casillas indican criterios completos con evidencia y no reflejan un porcentaje de trabajo.

## C01 · Fuentes y versiones

| Superficie | Referencia observada al adoptar el plan | Función |
|---|---|---|
| [rootbit](https://github.com/SrMessiSOL/rootbit) | README 3.5.0 | Repositorio público principal y sitio |
| [rootbit-dev](https://github.com/SrMessiSOL/rootbit-dev) | README 3.7.0 | Desarrollo previo |
| [rootbit-tools](https://github.com/SrMessiSOL/rootbit-tools) | DX 1.2, CLI 3.7.3 | Herramientas distribuidas |
| [PyPI](https://pypi.org/project/rootbit-solana/3.7.3/) | 3.7.3 | El workflow de publicación conserva la versión y el hash ya revisados |
| [VSIX](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/vscode-v3.7.2) | 3.7.2 | Descarga pública en GitHub |
| [Candidato local](versions.json) | CLI 4.0.0.dev6, DX 1.3, VSIX 3.8.0, ABI 1 draft 2 | Combinación local sin publicar |

La matriz local registra versiones de componentes independientes. El compilador sigue definiendo la versión del wheel mediante rb.__version__. El empaquetado valida que el contenido de la CLI, las guías, la extensión y el kit corresponda a esta matriz. La matriz inicial es histórica. El perfil nativo local pasó a ABI 1.0 en C03.
[Reproducción local y ensayo de migración](reports/consolidation/README.md). Dos exportaciones limpias coincidieron en los ocho hashes. El proyecto de prueba compiló, pasó su prueba y se verificó con Z3.

[C01 cerrado localmente](reports/c01/README.md). La fuente de integración es SrMessiSOL/rootbit. El candidato permanece separado hasta revisión. [C02 cerrado localmente](reports/c02/README.md). Perfil predeterminado, diagnóstico estable y formatos RB 05 y 6.1. Regresión 74 de 74.

## Evidencia y bloqueos

- [C03 cerrado localmente](reports/c03/README.md). ABI nativa 1.0, regresión 76/76 y 24 ejecuciones verificadas en LiteSVM.
- C05 sigue abierto. El [informe dev6](reports/4.0-dev6/README.md) limita las afirmaciones de equivalencia y muestra una regresión de Remove Liquidity.
- [C04 cerrado para el ELF fijado](reports/c04/README.md). Pruebas por composición de los divisores y cinco operaciones, 2117 casos en LiteSVM y regresión 78/78. Ver supuestos y cobertura en el informe.
- [C05 en curso](reports/c05/README.md). Dos experimentos de escalado. El perfil anterior sigue vigente. La variante de identidad reduce medias en dos muestras y empeora entradas individuales. Ambos ELF experimentales miden 6.000 bytes.
- C06 sigue abierto. El candidato midió 106,96 CU, 5.992 bytes y 13/14 contra la referencia disponible. Falta reproducir el ELF de Crust de 9.952 bytes.
- C07 sigue abierto. Las siete [cargas de CPI](reports/4.0-dev6/cpi.csv) corresponden a Rootbit.
- C08 requiere evidencia de toda la distribución, revisión y decisión del fundador.

## Cambios del plan

El fundador adoptó el plan completo en esta sesión y autorizó adelantar etapas cuando se terminen antes. No hay excepciones aprobadas. Registrar aquí futuras decisiones con fecha, criterio afectado, motivo, impacto y evidencia de la decisión.
