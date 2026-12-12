"""Deteccion de desviaciones (drift) entre el YAML y el switch.

Autor: Miguel Angel
Uso: python detectar_drift.py [estado_deseado.yaml] [estado_real.yaml]
Solo reporta; nunca cambia la configuracion del equipo.
"""
import json
import sys
from pathlib import Path

import yaml

CARPETA = Path(__file__).resolve().parent


def cargar_estado(ruta):
    """Lee y valida un archivo de estado antes de usarlo."""
    try:
        with open(ruta, encoding="utf-8") as archivo:
            estado = yaml.safe_load(archivo)
    except yaml.YAMLError as error:
        marca = getattr(error, "problem_mark", None)
        lugar = f" (linea {marca.line + 1})" if marca else ""
        raise ValueError(f"YAML invalido en {Path(ruta).name}{lugar}") from error
    # La sintaxis puede ser correcta y aun asi faltar informacion
    if not isinstance(estado, dict):
        raise ValueError(f"{Path(ruta).name} no tiene la estructura esperada")
    for clave in ("vlans", "interfaces"):
        if not isinstance(estado.get(clave), list):
            raise ValueError(f"Falta la lista '{clave}' en {Path(ruta).name}")
    return estado


def comparar_lista(tipo, llave, deseados, reales):
    """Compara dos listas de elementos usando su id o nombre."""
    deseados = {e[llave]: e for e in deseados}
    reales = {e[llave]: e for e in reales}
    diferencias = []

    def agregar(clase, elemento, esperado, encontrado):
        diferencias.append({"tipo": clase, "elemento": elemento,
                            "esperado": esperado, "encontrado": encontrado})

    for ident, deseado in deseados.items():
        if ident not in reales:
            agregar("faltante", f"{tipo} {ident}", "existe", "no existe")
            continue
        # El elemento esta en ambos: se revisa campo por campo
        for campo, valor in deseado.items():
            encontrado = reales[ident].get(campo)
            if encontrado != valor:
                agregar("valor", f"{tipo} {ident} / {campo}", valor, encontrado)

    for ident, real in reales.items():
        if ident not in deseados:
            detalle = real.get("nombre") if llave == "id" else real.get("estado")
            agregar("extra", f"{tipo} {ident}", "no existe",
                    f"existe ({detalle})" if detalle else "existe")
    return diferencias


def detectar(deseado, real):
    """Junta las diferencias de VLANs e interfaces."""
    return (comparar_lista("VLAN", "id", deseado["vlans"], real["vlans"])
            + comparar_lista("Interfaz", "nombre", deseado["interfaces"],
                             real["interfaces"]))


def main():
    ruta_deseado = sys.argv[1] if len(sys.argv) > 1 else CARPETA / "estado_deseado.yaml"
    ruta_real = sys.argv[2] if len(sys.argv) > 2 else CARPETA / "estado_real.yaml"
    print("Deteccion de desviaciones - Miguel Angel")
    try:
        deseado, real = cargar_estado(ruta_deseado), cargar_estado(ruta_real)
    except (OSError, ValueError) as error:
        # Con un archivo invalido no se compara nada
        print("ERROR:", error)
        print("No se comparo ningun estado.")
        return 2

    diferencias = detectar(deseado, real)
    print(f"{'TIPO':<10}{'ELEMENTO':<48}{'ESPERADO':<12}ENCONTRADO")
    for d in diferencias:
        print(f"{d['tipo']:<10}{d['elemento']:<48}{str(d['esperado']):<12}{d['encontrado']}")
    print(f"Total de desviaciones: {len(diferencias)}")
    with open(CARPETA / "reporte_drift.json", "w", encoding="utf-8") as archivo:
        json.dump(diferencias, archivo, indent=2, ensure_ascii=False)
    return 1 if diferencias else 0


if __name__ == "__main__":
    sys.exit(main())
