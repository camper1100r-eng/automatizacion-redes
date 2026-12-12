# Diseño del detector de desviaciones

Autor: Miguel Angel

1. Lee `estado_deseado.yaml` con `yaml.safe_load` y revisa que tenga las listas `vlans` e `interfaces`.
2. Lee el estado real. En este ejercicio está en `estado_real.yaml`, copiado de la tabla del Ejercicio 14.
3. Busca cada VLAN por su `id` y cada interfaz por su `nombre`, y compara campo por campo.
4. Clasifica la diferencia: `faltante`, `extra` o `valor`.
5. Imprime el resultado y lo guarda en `reporte_drift.json` con tipo, elemento, esperado y encontrado.

Si el YAML es inválido, avisa en qué línea está el error y termina sin comparar nada.
