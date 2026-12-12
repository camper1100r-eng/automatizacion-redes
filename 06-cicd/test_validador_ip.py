"""Pruebas unitarias de la validacion de IP. Autor: Miguel Angel."""
from validador_ip import es_ip_valida


def test_ip_bien_formada():
    # Cuatro octetos entre 0 y 255
    assert es_ip_valida("192.168.10.1") is True


def test_ip_fuera_de_rango():
    # 260 es mayor que 255
    assert es_ip_valida("10.0.12.260") is False


def test_cadena_sin_formato_de_ip():
    # Es un nombre, no una direccion
    assert es_ip_valida("router-principal") is False
