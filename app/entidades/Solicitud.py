from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Solicitud(Base):
    __tablename__ = "solicitudes"
    __mapper_args__ = {"eager_defaults": True}

    id_solicitud: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(60))
    detalle: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    clave_jira: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id_usuario"))
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    fecha_resolucion: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
