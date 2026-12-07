from pydantic import BaseModel, EmailStr, Field


class ReporteCrearDTO(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=120)
    descripcion: str = Field(..., min_length=1, max_length=2000)
    email: EmailStr = Field(..., max_length=120)


class ReporteRespuestaDTO(BaseModel):
    clave_jira: str
    mensaje: str
