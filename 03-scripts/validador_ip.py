"""Validacion de direcciones IPv4. Autor: Miguel Angel."""
import ipaddress


def es_ip_valida(ip):
    """Devuelve True si el texto es una direccion IPv4 correcta."""
    try:
        ipaddress.IPv4Address(ip)
        return True
    except ValueError:
        return False
