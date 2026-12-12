"""Simulador local de routers IOS XE (SSH + RESTCONF) para probar los scripts.

NO es un equipo Cisco real: solo imita las respuestas que usan los scripts.
Escucha unicamente en 127.0.0.1. R3 no tiene SSH para simular una falla.
"""
import os
import socket
import threading
from pathlib import Path

import paramiko
from dotenv import load_dotenv
from flask import Flask, Response, json, request

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
USUARIO = os.environ["LAB_USUARIO"]
CLAVE = os.environ["LAB_CLAVE"]
TIPO = "application/yang-data+json"
LLAVE = paramiko.RSAKey.generate(2048)

# nombre, puerto SSH (None = SSH caido), puerto RESTCONF, red
ROUTERS = [("R1-DOLORES", 2201, 8081, 10), ("R2-SANMIGUEL", 2202, 8082, 20),
           ("R3-CELAYA", None, 8083, 30)]


def interfaces(red):
    """Interfaces de ejemplo: (nombre, ip, activa)."""
    return [("GigabitEthernet1", f"192.168.{red}.1", True),
            ("GigabitEthernet2", f"10.10.{red}.1", True),
            ("GigabitEthernet3", None, False)]


def tabla_brief(red):
    lineas = ["Interface              IP-Address      OK? Method Status"
              "                Protocol"]
    for nombre, ip, activa in interfaces(red):
        estado = "up" if activa else "administratively down"
        lineas.append(f"{nombre:<23}{ip or 'unassigned':<16}YES NVRAM  "
                      f"{estado:<22}{'up' if activa else 'down'}")
    return "\r\n".join(lineas)


def a_yang(nombre, ip, activa):
    dato = {"name": nombre, "type": "iana-if-type:ethernetCsmacd",
            "enabled": activa, "ietf-ip:ipv4": {}}
    if ip:
        dato["ietf-ip:ipv4"] = {"address": [{"ip": ip, "netmask": "255.255.255.0"}]}
    return dato


def crear_api(nombre, red):
    app = Flask(nombre)

    def responder(codigo, cuerpo):
        return Response(json.dumps(cuerpo, indent=2), codigo, content_type=TIPO)

    def error(codigo, etiqueta):
        return responder(codigo, {"ietf-restconf:errors": {"error": [
            {"error-type": "protocol", "error-tag": etiqueta}]}})

    @app.before_request
    def revisar():
        acceso = request.authorization
        if not acceso or (acceso.username, acceso.password) != (USUARIO, CLAVE):
            return error(401, "access-denied")
        if request.headers.get("Accept", "*/*") not in (TIPO, "*/*"):
            return error(406, "invalid-value")

    @app.errorhandler(404)
    def no_existe(_):
        return error(404, "invalid-value")

    @app.get("/restconf/data/ietf-interfaces:interfaces")
    def todas():
        lista = [a_yang(*i) for i in interfaces(red)]
        return responder(200, {"ietf-interfaces:interfaces": {"interface": lista}})

    @app.get("/restconf/data/ietf-interfaces:interfaces/interface=<buscada>")
    def una(buscada):
        for i in interfaces(red):
            if i[0] == buscada:
                return responder(200, {"ietf-interfaces:interface": a_yang(*i)})
        return error(404, "invalid-value")

    return app


class Servidor(paramiko.ServerInterface):
    def check_auth_password(self, username, password):
        correcto = (username, password) == (USUARIO, CLAVE)
        return paramiko.AUTH_SUCCESSFUL if correcto else paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_request(self, kind, chanid):
        return paramiko.OPEN_SUCCEEDED

    def check_channel_pty_request(self, *args):
        return True

    def check_channel_shell_request(self, channel):
        return True


def atender(cliente, nombre, red):
    """Consola minima: repite lo tecleado y responde show ip interface brief."""
    transporte = paramiko.Transport(cliente)
    try:
        transporte.add_server_key(LLAVE)
        transporte.start_server(server=Servidor())
        canal = transporte.accept(20)
        if canal is None:
            return
        canal.sendall(f"\r\n{nombre}#")
        linea = ""
        while True:
            datos = canal.recv(1024).decode(errors="ignore")
            if not datos:
                return
            for letra in datos:
                if letra not in "\r\n":
                    linea += letra
                    continue
                comando, linea = linea.strip(), ""
                if comando == "exit":
                    return
                salida = tabla_brief(red) if comando == "show ip interface brief" else ""
                canal.sendall(f"{comando}\r\n{salida}\r\n{nombre}#")
    except (OSError, EOFError, paramiko.SSHException):
        pass
    finally:
        transporte.close()


def servir_ssh(nombre, puerto, red):
    escucha = socket.create_server(("127.0.0.1", puerto))
    while True:
        cliente, _ = escucha.accept()
        threading.Thread(target=atender, args=(cliente, nombre, red), daemon=True).start()


if __name__ == "__main__":
    print("SIMULADOR LOCAL de routers (no es equipo real)", flush=True)
    for nombre_r, ssh, api, red_r in ROUTERS:
        if ssh:
            threading.Thread(target=servir_ssh, args=(nombre_r, ssh, red_r), daemon=True).start()
        threading.Thread(target=crear_api(nombre_r, red_r).run,
                         kwargs={"host": "127.0.0.1", "port": api}, daemon=True).start()
    threading.Event().wait()
