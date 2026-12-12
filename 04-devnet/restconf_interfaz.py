"""Consulta GigabitEthernet1 por RESTCONF. Autor: Miguel Angel.

Uso:
  python restconf_interfaz.py          -> Cisco DevNet Sandbox
  python restconf_interfaz.py --lab    -> simulador local
"""
import os
import sys
from pathlib import Path

import requests
import urllib3
from dotenv import load_dotenv

# 1. Cargar credenciales y host desde variables de entorno (.env)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
if "--lab" in sys.argv:
    origen, base, verificar = "SIMULADOR LOCAL", "http://127.0.0.1:8081", True
    usuario, clave = os.environ.get("LAB_USUARIO"), os.environ.get("LAB_CLAVE")
else:
    host = os.environ.get("DEVNET_HOST", "devnetsandboxiosxe.cisco.com")
    origen, base, verificar = "CISCO DEVNET SANDBOX", f"https://{host}", False
    usuario, clave = os.environ.get("DEVNET_USUARIO"), os.environ.get("DEVNET_CLAVE")
    # El sandbox usa certificado autofirmado
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 2. Armar la peticion: URL del recurso, cabecera Accept y autenticacion basica
url = f"{base}/restconf/data/ietf-interfaces:interfaces/interface=GigabitEthernet1"
cabeceras = {"Accept": "application/yang-data+json"}
autenticacion = (usuario, clave) if usuario and clave else None

print("Consulta RESTCONF - Miguel Angel")
print("Origen:", origen)
print("GET", url)

try:
    # 3. Enviar el GET y verificar el codigo HTTP antes de leer los datos
    respuesta = requests.get(url, headers=cabeceras, auth=autenticacion,
                             verify=verificar, timeout=15)
    print("Codigo HTTP:", respuesta.status_code)
    respuesta.raise_for_status()

    # 4. Extraer los tres campos del JSON
    interfaz = respuesta.json()["ietf-interfaces:interface"]
    if isinstance(interfaz, list):  # algunas versiones devuelven una lista
        interfaz = interfaz[0]
    direcciones = interfaz.get("ietf-ip:ipv4", {}).get("address", [])
    print("Nombre:", interfaz["name"])
    print("IP:    ", direcciones[0]["ip"] if direcciones else "sin IP")
    print("Estado:", "activa" if interfaz.get("enabled", True) else "inactiva")

except requests.HTTPError as error:
    # 5. Explicar los codigos mas comunes
    ayuda = {401: "credenciales incorrectas o ausentes, revisa .env",
             404: "la ruta o la interfaz no existe",
             406: "la cabecera Accept no es aceptable"}
    codigo = error.response.status_code
    print(f"Error {codigo}:", ayuda.get(codigo, "respuesta inesperada"))
    sys.exit(1)
except requests.RequestException as error:
    print("Sin conexion:", type(error).__name__)
    sys.exit(1)
