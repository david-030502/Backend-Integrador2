import httpx
import pytest

from app.dto.UsuarioDTO import UsuarioCrearDTO
from app.servicios.UsuarioService import UsuarioService

ADMIN = {
    "nombre": "Admin Test",
    "email": "admin@test.com",
    "contrasena": "Password123",
    "rol": "admin",
}

REPORTE = {
    "titulo": "No cargan los datos del sensor",
    "descripcion": "El dashboard no muestra lecturas desde hace rato",
    "email": "operador@test.com",
}


@pytest.fixture
def token_admin(cliente):
    UsuarioService().registrar_usuario(UsuarioCrearDTO(**ADMIN))
    respuesta = cliente.post(
        "/api/usuarios/login",
        json={"email": ADMIN["email"], "contrasena": ADMIN["contrasena"]},
    )
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


def test_crear_reporte_envia_a_jira(cliente, token_admin, monkeypatch):
    llamadas = []

    def crear_issue_fake(self, resumen, descripcion):
        llamadas.append((resumen, descripcion))
        return "SOP-1"

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    respuesta = cliente.post(
        "/api/reportes/",
        json=REPORTE,
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["clave_jira"] == "SOP-1"
    assert cuerpo["mensaje"] == "Reporte enviado correctamente"

    resumen, descripcion = llamadas[0]
    assert resumen == "[BUG] No cargan los datos del sensor"
    assert "operador@test.com" in descripcion
    assert "El dashboard no muestra lecturas desde hace rato" in descripcion


def test_crear_reporte_sin_token_devuelve_401(cliente):
    respuesta = cliente.post("/api/reportes/", json=REPORTE)
    assert respuesta.status_code == 401


def test_crear_reporte_jira_falla_devuelve_502(cliente, token_admin, monkeypatch):
    def crear_issue_fake(self, resumen, descripcion):
        raise httpx.ConnectError("sin conexion")

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    respuesta = cliente.post(
        "/api/reportes/",
        json=REPORTE,
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 502


def test_crear_reporte_email_invalido_devuelve_422(cliente, token_admin):
    datos = {**REPORTE, "email": "no-es-un-email"}
    respuesta = cliente.post(
        "/api/reportes/",
        json=datos,
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert respuesta.status_code == 422
