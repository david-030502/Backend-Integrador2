from app.dto.SolicitudDTO import SolicitudRespuestaDTO
from app.dto.UsuarioDTO import UsuarioCrearDTO
from app.entidades.Solicitud import Solicitud
from app.repositorios.SolicitudRepositorio import SolicitudRepositorio
from app.servicios.UsuarioService import UsuarioService


OPERADOR = {
    "nombre": "Operador Solicitud",
    "email": "operador.solicitud@test.com",
    "contrasena": "Password123",
    "rol": "operador",
}


def _crear_operador():
    return UsuarioService().registrar_usuario(UsuarioCrearDTO(**OPERADOR))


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
