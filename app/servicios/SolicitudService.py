from app.core.config import jira_settings
from app.dto.SolicitudDTO import SolicitudCrearDTO
from app.entidades.Solicitud import Solicitud
from app.integraciones.jira_cliente import ClienteJira
from app.repositorios.SolicitudRepositorio import SolicitudRepositorio
from app.repositorios.TipoSolicitudRepositorio import TipoSolicitudRepositorio


class SolicitudService:
    def __init__(self):
        self.repositorio = SolicitudRepositorio()
        self.repositorio_tipos = TipoSolicitudRepositorio()
        self.cliente_jira = ClienteJira()

    def crear_solicitud(self, datos: SolicitudCrearDTO, usuario: dict) -> Solicitud:
        tipo = self.repositorio_tipos.obtener_por_nombre(datos.tipo)
        if tipo is None:
            raise ValueError(f"El tipo de solicitud '{datos.tipo}' no es válido")
        if tipo.canal != "jira":
            raise ValueError(f"La solicitud '{datos.tipo}' no requiere intervención")

        resumen = f"[Solicitud] {datos.tipo}"
        descripcion = self._armar_descripcion(datos, usuario)
        clave_jira = self.cliente_jira.crear_issue(
            resumen,
            descripcion,
            tipo_issue=jira_settings.tipo_issue_solicitud,
        )

        solicitud = Solicitud(
            tipo=datos.tipo,
            detalle=datos.detalle,
            id_usuario=int(usuario["id_usuario"]),
            clave_jira=clave_jira,
        )
        return self.repositorio.guardar(solicitud)

    def listar_solicitudes(self):
        return self.repositorio.listar()

    def listar_tipos(self):
        return self.repositorio_tipos.listar()

    def _armar_descripcion(self, datos: SolicitudCrearDTO, usuario: dict) -> str:
        detalle = datos.detalle or "Sin detalle adicional"
        return (
            f"Solicitante: {usuario['nombre']} ({usuario['email']})\n\n"
            f"Detalle:\n{detalle}"
        )
