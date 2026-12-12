# Automatización de redes - Unidad IV

Autor: Miguel Angel

**Documento de entrega con las respuestas y capturas:** [Unidad_IV_R1_Miguel_Angel.pdf](Unidad_IV_R1_Miguel_Angel.pdf)

| Carpeta | Contenido |
|---|---|
| `03-scripts` | Validación del inventario por SSH y RESTCONF, con reporte JSON |
| `04-devnet` | Consulta RESTCONF de GigabitEthernet1 y colección de Postman |
| `05-iac` | Estado deseado en YAML y detector de desviaciones |
| `06-cicd` | Pruebas unitarias y diseño del pipeline |
| `laboratorio` | Simulador local de routers (no es equipo real) |

## Cómo ejecutarlo

    pip install -r requirements.txt
    copy .env.example .env
    python laboratorio/simulador.py

En otra ventana de CMD:

    python 03-scripts/validar_red.py
    python 04-devnet/restconf_interfaz.py --lab
    python 05-iac/detectar_drift.py
    python -m pytest -v

Para usar el Cisco DevNet Sandbox hay que reservar el Catalyst 8000v, conectar la VPN, escribir `DEVNET_USUARIO` y `DEVNET_CLAVE` en `.env`
y ejecutar `python 04-devnet/restconf_interfaz.py`.

## Pipeline

Cada push a `main` ejecuta lint, test y release. Los resultados están en
https://github.com/camper1100r-eng/automatizacion-redes/actions
