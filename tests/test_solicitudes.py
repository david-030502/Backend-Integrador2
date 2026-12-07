import httpx
import pytest

from app.dto.SolicitudDTO import SolicitudRespuestaDTO
from app.dto.UsuarioDTO import UsuarioCrearDTO
from app.entidades.Solicitud import Solicitud
from app.entidades.TipoSolicitud import TipoSolicitud
from app.repositorios.SolicitudRepositorio import SolicitudRepositorio
from app.repositorios.TipoSolicitudRepositorio import TipoSolicitudRepositorio
from app.servicios.SolicitudService import SolicitudService
from app.servicios.UsuarioService import UsuarioService


CATALOGO = [
    ("Guía de uso y explicación de rangos seguros", "autogestionable"),
    ("Exportación de reporte de viajes", "autogestionable"),
    ("Consulta de pérdidas de señal GPS", "autogestionable"),
    ("Estado de calibración de sensores", "autogestionable"),
    ("Restablecimiento de contraseña", "autogestionable"),
    ("Creación de cuenta de operador", "jira"),
    ("Modificación de rol y permisos", "jira"),
    ("Registro de nuevo dispositivo IoT", "jira"),
    ("Baja de acceso", "jira"),
]

OPERADOR = {
    "nombre": "Operador Solicitud",
    "email": "operador.solicitud@test.com",
    "contrasena": "Password123",
    "rol": "operador",
}

ADMIN = {
    "nombre": "Admin Test",
    "email": "admin@test.com",
    "contrasena": "Password123",
    "rol": "admin",
}


@pytest.fixture(autouse=True)
def sembrar_tipos(cliente):
    repositorio = TipoSolicitudRepositorio()
    existentes = {tipo.nombre for tipo in repositorio.listar()}
    for nombre, canal in CATALOGO:
        if nombre not in existentes:
            repositorio.guardar(TipoSolicitud(nombre=nombre, canal=canal))


def _crear_operador():
    return UsuarioService().registrar_usuario(UsuarioCrearDTO(**OPERADOR))


def _usuario_autenticado(operador):
    # Simula el dict que devuelve obtener_usuario_actual (id_usuario como str).
    return {
        "id_usuario": str(operador.id_usuario),
        "nombre": operador.nombre,
        "email": operador.email,
    }


@pytest.fixture
def token_operador(cliente):
    _crear_operador()
    respuesta = cliente.post(
        "/api/usuarios/login",
        json={"email": OPERADOR["email"], "contrasena": OPERADOR["contrasena"]},
    )
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


@pytest.fixture
def token_admin(cliente):
    UsuarioService().registrar_usuario(UsuarioCrearDTO(**ADMIN))
    respuesta = cliente.post(
        "/api/usuarios/login",
        json={"email": ADMIN["email"], "contrasena": ADMIN["contrasena"]},
    )
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


def _post_solicitud(cliente, token, tipo, detalle="", archivos=None):
    data = {"tipo": tipo, "detalle": detalle}
    files = []
    for nombre, contenido, tipo_contenido in (archivos or []):
        files.append(("archivos", (nombre, contenido, tipo_contenido)))
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return cliente.post(
        "/api/solicitudes/",
        data=data,
        files=files or None,
        headers=headers,
    )


def test_catalogo_referencia_sembrado(cliente):
    tipos = TipoSolicitudRepositorio().listar()
    por_nombre = {tipo.nombre: tipo.canal for tipo in tipos}

    assert len(por_nombre) == 9
    assert por_nombre["Baja de acceso"] == "jira"
    assert por_nombre["Exportación de reporte de viajes"] == "autogestionable"


def test_guardar_listar_solicitud(cliente):
    operador = _crear_operador()
    repositorio = SolicitudRepositorio()

    solicitud = Solicitud(
        tipo="Baja de acceso",
        detalle="Desactivar el acceso del operador retirado",
        id_usuario=operador.id_usuario,
    )
    repositorio.guardar(solicitud)

    assert solicitud.id_solicitud is not None
    assert solicitud.estado == "pendiente"
    assert solicitud.fecha_creacion is not None
    assert solicitud.clave_jira is None

    solicitudes = repositorio.listar()
    assert len(solicitudes) == 1
    assert solicitudes[0].tipo == "Baja de acceso"

    dto = SolicitudRespuestaDTO.model_validate(solicitud)
    assert dto.tipo == "Baja de acceso"
    assert dto.estado == "pendiente"


def test_crear_solicitud_crea_issue_y_guarda(cliente, monkeypatch):
    operador = _crear_operador()
    llamadas = []

    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        llamadas.append((resumen, descripcion, tipo_issue))
        return "SOP-100"

    def adjuntar_fake(self, clave, nombre, contenido, tipo_contenido):
        pass

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )
    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.adjuntar_archivo", adjuntar_fake
    )

    servicio = SolicitudService()
    solicitud = servicio.crear_solicitud(
        "Baja de acceso", "Desactivar acceso", _usuario_autenticado(operador)
    )

    assert solicitud.clave_jira == "SOP-100"
    assert solicitud.id_usuario == operador.id_usuario
    assert solicitud.detalle == "Desactivar acceso"

    resumen, descripcion, tipo_issue = llamadas[0]
    assert resumen == "[Solicitud] Baja de acceso"
    assert tipo_issue == "10034"
    assert operador.nombre in descripcion
    assert "Desactivar acceso" in descripcion


def test_crear_solicitud_tipo_autogestionable_lanza_error(cliente):
    servicio = SolicitudService()
    usuario = {"id_usuario": "1", "nombre": "X", "email": "x@test.com"}

    with pytest.raises(ValueError):
        servicio.crear_solicitud("Exportación de reporte de viajes", "", usuario)


def test_crear_solicitud_tipo_inexistente_lanza_error(cliente):
    servicio = SolicitudService()
    usuario = {"id_usuario": "1", "nombre": "X", "email": "x@test.com"}

    with pytest.raises(ValueError):
        servicio.crear_solicitud("Tipo que no existe", "", usuario)


def test_crear_solicitud_adjunta_archivos(cliente, monkeypatch):
    operador = _crear_operador()
    adjuntos = []

    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        return "SOP-100"

    def adjuntar_fake(self, clave, nombre, contenido, tipo_contenido):
        adjuntos.append((clave, nombre, tipo_contenido))

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )
    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.adjuntar_archivo", adjuntar_fake
    )

    servicio = SolicitudService()
    archivos = [("evidencia.png", b"contenido", "image/png")]
    solicitud = servicio.crear_solicitud(
        "Baja de acceso", "Detalle", _usuario_autenticado(operador), archivos
    )

    assert solicitud.clave_jira == "SOP-100"
    assert adjuntos == [("SOP-100", "evidencia.png", "image/png")]


def test_crear_solicitud_formato_no_permitido(cliente, monkeypatch):
    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        return "SOP-100"

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    servicio = SolicitudService()
    usuario = {"id_usuario": "1", "nombre": "X", "email": "x@test.com"}
    archivos = [("malicioso.exe", b"contenido", "application/octet-stream")]

    with pytest.raises(ValueError):
        servicio.crear_solicitud("Baja de acceso", "", usuario, archivos)


def test_crear_solicitud_mas_de_5_archivos(cliente, monkeypatch):
    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        return "SOP-100"

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    servicio = SolicitudService()
    usuario = {"id_usuario": "1", "nombre": "X", "email": "x@test.com"}
    archivos = [(f"a{i}.png", b"x", "image/png") for i in range(6)]

    with pytest.raises(ValueError):
        servicio.crear_solicitud("Baja de acceso", "", usuario, archivos)


def test_crear_solicitud_endpoint_devuelve_201(cliente, token_operador, monkeypatch):
    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        return "SOP-100"

    def adjuntar_fake(self, clave, nombre, contenido, tipo_contenido):
        pass

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )
    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.adjuntar_archivo", adjuntar_fake
    )

    respuesta = _post_solicitud(
        cliente, token_operador, "Baja de acceso", "Desactivar acceso"
    )

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["clave_jira"] == "SOP-100"
    assert cuerpo["tipo"] == "Baja de acceso"
    assert cuerpo["estado"] == "pendiente"


def test_crear_solicitud_endpoint_adjunta_archivo(cliente, token_operador, monkeypatch):
    adjuntos = []

    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        return "SOP-100"

    def adjuntar_fake(self, clave, nombre, contenido, tipo_contenido):
        adjuntos.append(nombre)

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )
    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.adjuntar_archivo", adjuntar_fake
    )

    respuesta = _post_solicitud(
        cliente,
        token_operador,
        "Baja de acceso",
        "Detalle",
        archivos=[("evidencia.png", b"contenido", "image/png")],
    )

    assert respuesta.status_code == 201
    assert adjuntos == ["evidencia.png"]


def test_crear_solicitud_endpoint_tipo_autogestionable_400(cliente, token_operador):
    respuesta = _post_solicitud(cliente, token_operador, "Exportación de reporte de viajes")

    assert respuesta.status_code == 400


def test_crear_solicitud_endpoint_jira_falla_502(cliente, token_operador, monkeypatch):
    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        raise httpx.ConnectError("sin conexion")

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    respuesta = _post_solicitud(cliente, token_operador, "Baja de acceso", "x")

    assert respuesta.status_code == 502


def test_crear_solicitud_sin_token_401(cliente):
    respuesta = cliente.post(
        "/api/solicitudes/",
        data={"tipo": "Baja de acceso"},
    )

    assert respuesta.status_code == 401


def test_listar_solicitudes_admin_200(cliente, token_admin):
    respuesta = cliente.get(
        "/api/solicitudes/",
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listar_solicitudes_operador_403(cliente, token_operador):
    respuesta = cliente.get(
        "/api/solicitudes/",
        headers={"Authorization": f"Bearer {token_operador}"},
    )

    assert respuesta.status_code == 403


def test_listar_tipos_200(cliente, token_operador):
    respuesta = cliente.get(
        "/api/solicitudes/tipos",
        headers={"Authorization": f"Bearer {token_operador}"},
    )

    assert respuesta.status_code == 200
    tipos = respuesta.json()
    assert len(tipos) == 9
    nombres = {tipo["nombre"] for tipo in tipos}
    assert "Baja de acceso" in nombres
    assert "Exportación de reporte de viajes" in nombres
