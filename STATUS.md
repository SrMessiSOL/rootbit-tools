# Rootbit · Estado de ejecución

**Hito activo 4.0 — Consolidación.** Quedan pendientes la publicación de C07 y la coordinación de la entrega de C08. Ningún hito está cerrado. El candidato 4.0.0 es local. Las casillas indican criterios completos con evidencia y no reflejan un porcentaje de trabajo.

## C01 · Fuentes y versiones

| Superficie | Referencia observada al adoptar el plan | Función |
|---|---|---|
| [rootbit](https://github.com/SrMessiSOL/rootbit) | README 3.5.0 | Repositorio público principal y sitio |
| [rootbit-dev](https://github.com/SrMessiSOL/rootbit-dev) | README 3.7.0 | Desarrollo previo |
| [rootbit-tools](https://github.com/SrMessiSOL/rootbit-tools) | DX 1.2, CLI 3.7.3 | Herramientas distribuidas |
| [PyPI](https://pypi.org/project/rootbit-solana/3.7.3/) | 3.7.3 | El workflow de publicación conserva la versión y el hash ya revisados |
| [VSIX](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/vscode-v3.7.2) | 3.7.2 | Descarga pública en GitHub |
| [Candidato local](versions.json) | CLI 4.0.0, DX 1.3, VSIX 3.8.0, ABI 1.0 | Combinación local sin publicar |

La matriz local registra versiones de componentes independientes. El compilador sigue definiendo la versión del wheel mediante rb.__version__. El empaquetado valida que el contenido de la CLI, las guías, la extensión y el kit corresponda a esta matriz. La matriz inicial es histórica. El perfil nativo local pasó a ABI 1.0 en C03.
[Reproducción local y ensayo de migración](reports/consolidation/README.md). Dos exportaciones limpias coincidieron en los ocho hashes. El proyecto de prueba compiló, pasó su prueba y se verificó con Z3.

[C01 cerrado localmente](reports/c01/README.md). La fuente de integración es SrMessiSOL/rootbit. El candidato permanece separado hasta revisión. [C02 cerrado localmente](reports/c02/README.md). Perfil predeterminado, diagnóstico estable y formatos RB 05 y 6.1. Regresión 74 de 74.

## Evidencia y bloqueos

- [C03 cerrado localmente](reports/c03/README.md). ABI nativa 1.0, regresión 76/76 y 24 ejecuciones verificadas en LiteSVM.
- [C04 cerrado para el ELF fijado](reports/c04/README.md). Pruebas por composición de los divisores y cinco operaciones, 2117 casos en LiteSVM y regresión 78/78. Ver supuestos y cobertura en el informe.
- [C05 cerrado para las regresiones históricas](reports/c05/verified/README.md). bands40 recupera ambas operaciones con prioridad. Pierde en 72 casos de frontera. reuse40 conserva el orden y evita esas pérdidas frente a dev6. Regresión 82/82. Perfiles experimentales separados.
- C06 cerrado con el [control reproducible](reports/c06/control/README.md). 106,72 CU, 5.984 bytes y 13/14. O04 conserva los objetivos pendientes.
- C07 completó las [pruebas locales de CPI y Token-2022](reports/c07/four/README.md) con Rootbit, C, Rust y Pinocchio. Las referencias son de los mantenedores. La publicación continúa pendiente por decisión del fundador.
- C08 cuenta con la [revisión final de 4.0.0](reports/c08/4.0.0/README.md) y el [historial de RC1](reports/c08/rc1/README.md). Quedan pendientes la coordinación de los canales y la autorización de publicación.

## Preparación de la distribución

- C07 · [Borrador público separado](reports/c07/public.md) con las siete mediciones, el alcance y los límites. La tabla se contrasta con los registros archivados.
- C08 · [Orden de publicación y revisión local](reports/c08/4.0.0/launch.md). La rama local release/pypi-4.0.0 conserva el disparo manual. No se ejecutó el workflow. El paquete firmado sigue congelado.

## Cambios del plan

2026-12-23 · El fundador pidió trasladar los objetivos pendientes de C06 para priorizar la preparación de la versión estable. [O04](ROADMAP.md) exige la reproducción de Crust y conserva los umbrales en la fase 4.4. C07 y C08 mantienen sus requisitos de publicación.
