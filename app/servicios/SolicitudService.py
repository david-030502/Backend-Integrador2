from app.core.config import jira_settings
from app.entidades.Solicitud import Solicitud
from app.integraciones.jira_cliente import ClienteJira
from app.repositorios.SolicitudRepositorio import SolicitudRepositorio
from app.repositorios.TipoSolicitudRepositorio import TipoSolicitudRepositorio


class SolicitudService:
    MAX_ARCHIVOS = 5
    MAX_TAMANO_ARCHIVO = 5 * 1024 * 1024
    FORMATOS_PERMITIDOS = {"jpg", "jpeg", "png", "pdf"}

    def __init__(self):
        self.repositorio = SolicitudRepositorio()
        self.repositorio_tipos = TipoSolicitudRepositorio()
        self.cliente_jira = ClienteJira()

    def crear_solicitud(self, tipo, detalle, usuario, archivos=None):
        tipo_solicitud = self.repositorio_tipos.obtener_por_nombre(tipo)
        if tipo_solicitud is None:
            raise ValueError(f"El tipo de solicitud '{tipo}' no es válido")
        if tipo_solicitud.canal != "jira":
            raise ValueError(f"La solicitud '{tipo}' no requiere intervención")

        detalle = detalle.strip() or None
        adjuntos = archivos or []
        self._validar_adjuntos(adjuntos)

        resumen = f"[Solicitud] {tipo}"
        descripcion = self._armar_descripcion(detalle, usuario)
        clave_jira = self.cliente_jira.crear_issue(
            resumen,
            descripcion,
            tipo_issue=jira_settings.tipo_issue_solicitud,
        )

        for nombre, contenido, tipo_contenido in adjuntos:
            self.cliente_jira.adjuntar_archivo(
                clave_jira, nombre, contenido, tipo_contenido
            )

        solicitud = Solicitud(
            tipo=tipo,
            detalle=detalle,
            id_usuario=int(usuario["id_usuario"]),
            clave_jira=clave_jira,
        )
        return self.repositorio.guardar(solicitud)

    def listar_solicitudes(self):
        return self.repositorio.listar()

    def listar_tipos(self):
        return self.repositorio_tipos.listar()

    def _validar_adjuntos(self, adjuntos):
        if len(adjuntos) > self.MAX_ARCHIVOS:
            raise ValueError(
                f"No se pueden adjuntar más de {self.MAX_ARCHIVOS} archivos"
            )
        for nombre, contenido, _ in adjuntos:
            extension = nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""
            if extension not in self.FORMATOS_PERMITIDOS:
                raise ValueError(
                    f"Formato no permitido en '{nombre}'. Solo JPG, PNG o PDF"
                )
            if len(contenido) > self.MAX_TAMANO_ARCHIVO:
                raise ValueError(f"El archivo '{nombre}' supera los 5 MB")

    def _armar_descripcion(self, detalle, usuario):
        detalle = detalle or "Sin detalle adicional"
        return (
            f"Solicitante: {usuario['nombre']} ({usuario['email']})\n\n"
            f"Detalle:\n{detalle}"
        )
