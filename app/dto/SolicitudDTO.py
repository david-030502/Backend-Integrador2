from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class SolicitudRespuestaDTO(BaseModel):
    id_solicitud: int
    tipo: str
    detalle: Optional[str] = None
    estado: str
    clave_jira: Optional[str] = None
    id_usuario: int
    fecha_creacion: datetime
    fecha_resolucion: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
