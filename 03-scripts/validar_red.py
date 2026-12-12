"""Validacion diaria de los equipos de red del inventario.

Autor: Miguel Angel
Por cada equipo revisa el SSH (Netmiko) y la API RESTCONF (Requests)
y guarda el resultado en reporte.json.
"""
import json
import os
from datetime import datetime
from pathlib import Path

import requests
import urllib3
from dotenv import load_dotenv
from netmiko import ConnectHandler

from validador_ip import es_ip_valida

CARPETA = Path(__file__).resolve().parent
INVENTARIO = CARPETA / "inventario.json"
REPORTE = CARPETA / "reporte.json"
CABECERAS = {"Accept": "application/yang-data+json"}
ESPERA = 10  # timeout en segundos


def leer_credenciales(prefijo):
    """Toma usuario y clave de las variables de entorno."""
    usuario = os.environ.get(f"{prefijo}_USUARIO")
    clave = os.environ.get(f"{prefijo}_CLAVE")
    if not usuario or not clave:
        raise RuntimeError(f"faltan {prefijo}_USUARIO y {prefijo}_CLAVE en .env")
    return usuario, clave


def interpretar_brief(texto):
    """Convierte la tabla de 'show ip interface brief' en una lista."""
    interfaces = []
    for linea in texto.splitlines():
        partes = linea.split()
        # Una linea util tiene 6 columnas o mas y no es el encabezado
        if len(partes) < 6 or partes[0] == "Interface":
            continue
        interfaces.append({
            "nombre": partes[0],
            "ip": partes[1],
            "estado": " ".join(partes[4:-1]),
            "protocolo": partes[-1],
        })
    return interfaces


def revisar_ssh(equipo, usuario, clave):
    """Entra por SSH y ejecuta show ip interface brief."""
    with ConnectHandler(
        device_type=equipo["tipo"],
        host=equipo["ip"],
        port=equipo["puerto_ssh"],
        username=usuario,
        password=clave,
        conn_timeout=ESPERA,
    ) as conexion:
        return interpretar_brief(conexion.send_command("show ip interface brief"))


def revisar_restconf(equipo, usuario, clave):
    """Consulta las interfaces por RESTCONF con autenticacion basica."""
    url = (f"{equipo['esquema']}://{equipo['ip']}:{equipo['puerto_api']}"
           "/restconf/data/ietf-interfaces:interfaces")
    respuesta = requests.get(url, auth=(usuario, clave), headers=CABECERAS,
                             verify=equipo["verificar_tls"], timeout=ESPERA)
    # Primero el codigo HTTP: con 401, 404 o 406 lanza HTTPError
    respuesta.raise_for_status()
    datos = respuesta.json()["ietf-interfaces:interfaces"]["interface"]
    return respuesta.status_code, [
        {"nombre": i["name"], "activa": i.get("enabled", True)} for i in datos
    ]


def revisar_equipo(equipo):
    """Revisa un equipo y devuelve su entrada del reporte."""
    entrada = {
        "fecha_hora": datetime.now().isoformat(timespec="seconds"),
        "host": equipo["nombre"],
        "ip": equipo["ip"],
        "sucursal": equipo["sucursal"],
        "estado_ssh": "no probado",
        "estado_restconf": "no probado",
        "interfaces": [],
        "interfaces_restconf": [],
        "errores": [],
    }
    # Escenario C: la IP se valida antes de intentar conectarse
    if not es_ip_valida(equipo["ip"]):
        entrada["estado_ssh"] = "omitido"
        entrada["estado_restconf"] = "omitido"
        entrada["errores"].append(f"IP invalida en el inventario: {equipo['ip']}")
        return entrada

    try:
        usuario, clave = leer_credenciales(equipo["credenciales"])
    except RuntimeError as error:
        entrada["errores"].append(str(error))
        return entrada

    # SSH y RESTCONF van separados: si uno falla, el otro se prueba igual
    try:
        entrada["interfaces"] = revisar_ssh(equipo, usuario, clave)
        entrada["estado_ssh"] = "ok"
    except Exception as error:
        entrada["estado_ssh"] = "fallo"
        detalle = str(error).strip().splitlines() or [""]
        entrada["errores"].append(f"SSH: {type(error).__name__}: {detalle[0]}")

    try:
        codigo, interfaces = revisar_restconf(equipo, usuario, clave)
        entrada["estado_restconf"] = f"ok ({codigo})"
        entrada["interfaces_restconf"] = interfaces
    except requests.HTTPError as error:
        # Escenarios A y B: queda registrado el codigo 401, 406, etc.
        codigo = error.response.status_code
        entrada["estado_restconf"] = f"fallo ({codigo})"
        entrada["errores"].append(f"RESTCONF: HTTP {codigo}")
    except (requests.RequestException, KeyError, ValueError) as error:
        entrada["estado_restconf"] = "fallo"
        entrada["errores"].append(f"RESTCONF: {type(error).__name__}")
    return entrada


def main():
    load_dotenv(CARPETA.parent / ".env")
    # El sandbox usa certificado autofirmado; se oculta solo ese aviso
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    with open(INVENTARIO, encoding="utf-8") as archivo:
        equipos = json.load(archivo)

    reporte = []
    print("Validacion de red - Miguel Angel")
    print(f"{'HOST':<14}{'IP':<17}{'SSH':<12}{'RESTCONF':<14}INTERFACES")
    for equipo in equipos:
        # Este try evita que un renglon danado detenga el ciclo
        try:
            entrada = revisar_equipo(equipo)
        except Exception as error:
            entrada = {
                "fecha_hora": datetime.now().isoformat(timespec="seconds"),
                "host": equipo.get("nombre", "desconocido"),
                "ip": equipo.get("ip", ""),
                "estado_ssh": "fallo",
                "estado_restconf": "fallo",
                "interfaces": [],
                "errores": [f"{type(error).__name__}: {error}"],
            }
        reporte.append(entrada)
        print(f"{entrada['host']:<14}{entrada['ip']:<17}{entrada['estado_ssh']:<12}"
              f"{entrada['estado_restconf']:<14}{len(entrada['interfaces'])}")
        for error in entrada["errores"]:
            print(f"   -> {error}")

    with open(REPORTE, "w", encoding="utf-8") as archivo:
        json.dump(reporte, archivo, indent=2, ensure_ascii=False)
    print(f"Reporte guardado en {REPORTE.name} ({len(reporte)} equipos)")


if __name__ == "__main__":
    main()
