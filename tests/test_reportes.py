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
    "categoria": "telemetria",
    "impacto": "alto",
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

    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None, prioridad=None):
        llamadas.append((resumen, descripcion, prioridad))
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

    resumen, descripcion, prioridad = llamadas[0]
    assert resumen == "[BUG][telemetria] No cargan los datos del sensor"
    assert "operador@test.com" in descripcion
    assert "El dashboard no muestra lecturas desde hace rato" in descripcion
    assert "Categoría: telemetria" in descripcion
    assert "Impacto: alto" in descripcion
    assert prioridad == "High"


def test_crear_reporte_impacto_bajo_mapea_priority_low(cliente, token_admin, monkeypatch):
    llamadas = []

    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None, prioridad=None):
        llamadas.append(prioridad)
        return "SOP-2"

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    datos = {**REPORTE, "impacto": "bajo"}
    respuesta = cliente.post(
        "/api/reportes/",
        json=datos,
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 201
    assert llamadas[0] == "Low"


def test_crear_reporte_sin_token_devuelve_401(cliente):
    respuesta = cliente.post("/api/reportes/", json=REPORTE)
    assert respuesta.status_code == 401


def test_crear_reporte_jira_falla_devuelve_502(cliente, token_admin, monkeypatch):
    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None, prioridad=None):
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


def test_crear_reporte_categoria_invalida_devuelve_422(cliente, token_admin):
    datos = {**REPORTE, "categoria": "no-existe"}
    respuesta = cliente.post(
        "/api/reportes/",
        json=datos,
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert respuesta.status_code == 422


def test_crear_reporte_impacto_invalido_devuelve_422(cliente, token_admin):
    datos = {**REPORTE, "impacto": "critico"}
    respuesta = cliente.post(
        "/api/reportes/",
        json=datos,
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert respuesta.status_code == 422
