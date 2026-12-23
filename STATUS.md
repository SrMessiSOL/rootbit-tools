# Rootbit · Estado de ejecución

**Hito activo 4.0 — Consolidación.** Primera tarea C01. Ningún hito está cerrado. La versión experimental 4.0.0.dev6 sigue en desarrollo. Las casillas indican criterios completos con evidencia y no reflejan un porcentaje de trabajo.

## C01 · Fuentes y versiones

| Superficie | Referencia observada al adoptar el plan | Función |
|---|---|---|
| [rootbit](https://github.com/SrMessiSOL/rootbit) | README 3.5.0 | Repositorio público principal y sitio |
| [rootbit-dev](https://github.com/SrMessiSOL/rootbit-dev) | README 3.7.0 | Desarrollo previo |
| [rootbit-tools](https://github.com/SrMessiSOL/rootbit-tools) | DX 1.2, CLI 3.7.3 | Herramientas distribuidas |
| [PyPI](https://pypi.org/project/rootbit-solana/3.7.3/) | 3.7.3 | El workflow de publicación conserva la versión y el hash ya revisados |
| [VSIX](https://github.com/SrMessiSOL/rootbit-tools/releases/tag/vscode-v3.7.2) | 3.7.2 | Descarga pública en GitHub |
| [Candidato local](versions.json) | CLI 4.0.0.dev6, DX 1.3, VSIX 3.8.0, ABI 1 draft 2 | Combinación local sin publicar |

La matriz local registra versiones de componentes independientes. El compilador sigue definiendo la versión del wheel mediante rb.__version__. El empaquetado valida que el contenido de la CLI, las guías, la extensión y el kit corresponda a esta matriz. El ABI sigue en borrador.
[Reproducción local y ensayo de migración](reports/consolidation/README.md). Dos exportaciones limpias coincidieron en los ocho hashes. El proyecto de prueba compiló, pasó su prueba y se verificó con Z3.

**Siguiente paso** — establecer la procedencia de los tres árboles y la correspondencia entre cada artefacto y una revisión canónica. Validar la guía con proyectos existentes y comprobar las versiones soportadas antes de cambiar canales públicos. La copia local del kit no tiene remoto configurado. La propuesta es mantener SrMessiSOL/rootbit como raíz pública del núcleo, con un único manifiesto de distribución por versión. No se modificó la titularidad de ningún repositorio.

## Evidencia y bloqueos

- C02 y C03 siguen abiertos hasta resolver diferencias de especificación, completar los archivos referenciados por el ABI y verificar la interoperabilidad.
- C04 y C05 siguen abiertos. El [informe dev6](reports/4.0-dev6/README.md) limita las afirmaciones de equivalencia y muestra una regresión de Remove Liquidity.
- C06 sigue abierto. El candidato midió 106,96 CU, 5.992 bytes y 13/14 contra la referencia disponible. Falta reproducir el ELF de Crust de 9.952 bytes.
- C07 sigue abierto. Las siete [cargas de CPI](reports/4.0-dev6/cpi.csv) corresponden a Rootbit.
- C08 requiere evidencia de toda la distribución, revisión y decisión del fundador.

## Cambios del plan

El fundador adoptó el plan completo en esta sesión y autorizó adelantar etapas cuando se terminen antes. No hay excepciones aprobadas. Registrar aquí futuras decisiones con fecha, criterio afectado, motivo, impacto y evidencia de la decisión.
