from sqlalchemy import select

from app.core.database import obtener_sesion
from app.entidades.TipoSolicitud import TipoSolicitud


class TipoSolicitudRepositorio:
    def guardar(self, tipo_solicitud):
        with obtener_sesion() as sesion:
            sesion.add(tipo_solicitud)
            sesion.flush()
        return tipo_solicitud

    def listar(self):
        with obtener_sesion() as sesion:
            resultado = sesion.execute(
                select(TipoSolicitud).order_by(TipoSolicitud.id_tipo_solicitud)
            )
            return resultado.scalars().all()

    def obtener_por_nombre(self, nombre):
        with obtener_sesion() as sesion:
            resultado = sesion.execute(
                select(TipoSolicitud).where(TipoSolicitud.nombre == nombre)
            )
            return resultado.scalar_one_or_none()
