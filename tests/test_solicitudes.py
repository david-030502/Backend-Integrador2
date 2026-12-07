import pytest

from app.dto.SolicitudDTO import SolicitudCrearDTO, SolicitudRespuestaDTO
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


def test_catalogo_referencia_sembrado(cliente):
    tipos = TipoSolicitudRepositorio().listar()
    por_nombre = {tipo.nombre: tipo.canal for tipo in tipos}

    assert len(por_nombre) == 9
    assert por_nombre["Baja de acceso"] == "jira"
    assert por_nombre["Exportación de reporte de viajes"] == "autogestionable"


def test_guardar_listar_obtener_solicitud(cliente):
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

    obtenida = repositorio.obtener_byid(solicitud.id_solicitud)
    assert obtenida is not None
    assert obtenida.id_usuario == operador.id_usuario

    dto = SolicitudRespuestaDTO.model_validate(solicitud)
    assert dto.tipo == "Baja de acceso"
    assert dto.estado == "pendiente"


def test_crear_solicitud_crea_issue_y_guarda(cliente, monkeypatch):
    operador = _crear_operador()
    llamadas = []

    def crear_issue_fake(self, resumen, descripcion, tipo_issue=None):
        llamadas.append((resumen, descripcion, tipo_issue))
        return "SOP-100"

    monkeypatch.setattr(
        "app.integraciones.jira_cliente.ClienteJira.crear_issue", crear_issue_fake
    )

    servicio = SolicitudService()
    datos = SolicitudCrearDTO(tipo="Baja de acceso", detalle="Desactivar acceso")
    solicitud = servicio.crear_solicitud(datos, _usuario_autenticado(operador))

    assert solicitud.id_solicitud is not None
    assert solicitud.clave_jira == "SOP-100"
    assert solicitud.estado == "pendiente"
    assert solicitud.id_usuario == operador.id_usuario

    resumen, descripcion, tipo_issue = llamadas[0]
    assert resumen == "[Solicitud] Baja de acceso"
    assert tipo_issue == "10034"
    assert operador.nombre in descripcion
    assert "Desactivar acceso" in descripcion


def test_crear_solicitud_tipo_autogestionable_lanza_error(cliente):
    servicio = SolicitudService()
    datos = SolicitudCrearDTO(tipo="Exportación de reporte de viajes")
    usuario = {"id_usuario": "1", "nombre": "X", "email": "x@test.com"}

    with pytest.raises(ValueError):
        servicio.crear_solicitud(datos, usuario)


def test_crear_solicitud_tipo_inexistente_lanza_error(cliente):
    servicio = SolicitudService()
    datos = SolicitudCrearDTO(tipo="Tipo que no existe")
    usuario = {"id_usuario": "1", "nombre": "X", "email": "x@test.com"}

    with pytest.raises(ValueError):
        servicio.crear_solicitud(datos, usuario)
