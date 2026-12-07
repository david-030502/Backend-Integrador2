from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TipoSolicitud(Base):
    __tablename__ = "tipos_solicitud"

    id_tipo_solicitud: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60), unique=True)
    canal: Mapped[str] = mapped_column(String(20))
