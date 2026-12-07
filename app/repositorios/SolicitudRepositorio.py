from sqlalchemy import select

from app.core.database import obtener_sesion
from app.entidades.Solicitud import Solicitud


class SolicitudRepositorio:
    def guardar(self, solicitud):
        with obtener_sesion() as sesion:
            sesion.add(solicitud)
            sesion.flush()
        return solicitud

    def listar(self):
        with obtener_sesion() as sesion:
            resultado = sesion.execute(
                select(Solicitud).order_by(Solicitud.fecha_creacion.desc())
            )
            return resultado.scalars().all()

    def obtener_byid(self, id_solicitud):
        with obtener_sesion() as sesion:
            return sesion.get(Solicitud, id_solicitud)
