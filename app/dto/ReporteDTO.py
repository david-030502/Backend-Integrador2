from typing import Literal

from pydantic import BaseModel, EmailStr, Field


CategoriaBug = Literal[
    "telemetria",
    "gps",
    "alertas",
    "interfaz",
    "conectividad",
    "accesos",
    "reportes",
    "otro",
]

ImpactoBug = Literal["alto", "medio", "bajo"]


class ReporteCrearDTO(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=120)
    descripcion: str = Field(..., min_length=1, max_length=2000)
    email: EmailStr = Field(..., max_length=120)
    categoria: CategoriaBug
    impacto: ImpactoBug


class ReporteRespuestaDTO(BaseModel):
    clave_jira: str
    mensaje: str
