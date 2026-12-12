# Diseño del pipeline

Autor: Miguel Angel

El flujo está en `.github/workflows/pipeline.yml`, porque GitHub solo ejecuta los que están en esa carpeta.

commit (push o pull request) -> lint -> test -> release

- **lint**: flake8. Se detiene si hay un error de sintaxis o de estilo.
- **test**: pytest. Solo corre si lint pasó. Se detiene si falla una prueba.
- **release**: crea la versión `v1.0.N`. Solo corre en `main` y si lint y test pasaron (`needs`).
