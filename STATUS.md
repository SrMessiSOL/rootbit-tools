# Rootbit · Estado de ejecución

**Hito activo 4.0 — Consolidación.** Preparación de C08. C06 y la publicación de C07 quedan pendientes dentro de 4.0. Ningún hito está cerrado. La versión experimental 4.0.0.dev6 sigue en desarrollo. Las casillas indican criterios completos con evidencia y no reflejan un porcentaje de trabajo.

## C01 · Fuentes y versiones

| Superficie | Referencia observada al adoptar el plan | Función |
|---|---|---|
| [rootbit](https://github.com/SrMessiSOL/rootbit) | README 3.5.0 | Repositorio público principal y sitio |
| [rootbit-dev](https://github.com/SrMessiSOL/rootbit-dev) | README 3.7.0 | Desarrollo previo |
| [rootbit-tools](https://github.com/SrMessiSOL/rootbit-tools) | DX 1.2, CLI 3.7.3 | Herramientas distribuidas |
| [PyPI](https://pypi.org/project/rootbit-solana/3.7.3/) | 3.7.3 | El workflow de publicación conserva la versión y el hash ya revisados |
| [VSIX](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/vscode-v3.7.2) | 3.7.2 | Descarga pública en GitHub |
| [Candidato local](versions.json) | CLI 4.0.0.dev6, DX 1.3, VSIX 3.8.0, ABI 1.0 | Combinación local sin publicar |

La matriz local registra versiones de componentes independientes. El compilador sigue definiendo la versión del wheel mediante rb.__version__. El empaquetado valida que el contenido de la CLI, las guías, la extensión y el kit corresponda a esta matriz. La matriz inicial es histórica. El perfil nativo local pasó a ABI 1.0 en C03.
[Reproducción local y ensayo de migración](reports/consolidation/README.md). Dos exportaciones limpias coincidieron en los ocho hashes. El proyecto de prueba compiló, pasó su prueba y se verificó con Z3.

[C01 cerrado localmente](reports/c01/README.md). La fuente de integración es SrMessiSOL/rootbit. El candidato permanece separado hasta revisión. [C02 cerrado localmente](reports/c02/README.md). Perfil predeterminado, diagnóstico estable y formatos RB 05 y 6.1. Regresión 74 de 74.

## Evidencia y bloqueos

- [C03 cerrado localmente](reports/c03/README.md). ABI nativa 1.0, regresión 76/76 y 24 ejecuciones verificadas en LiteSVM.
- [C04 cerrado para el ELF fijado](reports/c04/README.md). Pruebas por composición de los divisores y cinco operaciones, 2117 casos en LiteSVM y regresión 78/78. Ver supuestos y cobertura en el informe.
- [C05 cerrado para las regresiones históricas](reports/c05/verified/README.md). bands40 recupera ambas operaciones con prioridad. Pierde en 72 casos de frontera. reuse40 conserva el orden y evita esas pérdidas frente a dev6. Regresión 82/82. Perfiles experimentales separados.
- C06 sigue abierto. [Control de 12 participantes](reports/c06/control/README.md) con reuse40 y Crust de 10.184 bytes. 106,72 CU, 5.984 bytes, 13/14 y empate en Vault Coverage. Faltan la reproducción de Crust de 9.952 bytes, la media inferior a 100 CU y el 14/14 estricto.
- C07 completó las [pruebas locales de CPI y Token-2022](reports/c07/four/README.md) con Rootbit, C, Rust y Pinocchio. Las referencias son de los mantenedores. La publicación continúa pendiente por decisión del fundador.
- C08 inició la [verificación de la distribución preliminar](reports/c08/README.md). Siete paquetes y el archivo de hashes coinciden entre dos exportaciones. Las 24 compilaciones reproducen los ELF fijados. Faltan verificar la distribución estable y sus canales públicos, la revisión y la autorización.

## Cambios del plan

El fundador adoptó el plan completo en esta sesión y autorizó adelantar etapas cuando se terminen antes. El fundador aplazó las metas de C06 y permitió avanzar dentro de 4.0. C06 permanece abierto y sus umbrales se conservan. Registrar aquí futuras decisiones con fecha, criterio afectado, motivo, impacto y evidencia de la decisión.
