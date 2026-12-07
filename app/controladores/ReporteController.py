import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import obtener_usuario_actual
from app.dto.ReporteDTO import ReporteCrearDTO, ReporteRespuestaDTO
from app.servicios.ReporteService import ReporteService

router = APIRouter(prefix="/reportes", tags=["Reportes"])
servicio = ReporteService()


@router.post(
    "/",
    response_model=ReporteRespuestaDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Reportar un error del sistema",
)
def reportar_error(datos: ReporteCrearDTO, _: dict = Depends(obtener_usuario_actual)):
    try:
        clave_jira = servicio.crear_reporte(datos)
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo enviar el reporte a Jira. Intente nuevamente.",
        ) from error
    return ReporteRespuestaDTO(
        clave_jira=clave_jira,
        mensaje="Reporte enviado correctamente",
    )
