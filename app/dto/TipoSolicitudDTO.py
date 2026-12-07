from pydantic import BaseModel, ConfigDict


class TipoSolicitudRespuestaDTO(BaseModel):
    id_tipo_solicitud: int
    nombre: str
    canal: str

    model_config = ConfigDict(from_attributes=True)
