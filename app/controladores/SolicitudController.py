from typing import List

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import obtener_usuario_actual
from app.dto.SolicitudDTO import SolicitudCrearDTO, SolicitudRespuestaDTO
from app.dto.TipoSolicitudDTO import TipoSolicitudRespuestaDTO
from app.servicios.SolicitudService import SolicitudService

router = APIRouter(prefix="/solicitudes", tags=["Solicitudes"])
servicio = SolicitudService()


@router.post(
    "/",
    response_model=SolicitudRespuestaDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una solicitud de intervención",
)
def crear_solicitud(
    datos: SolicitudCrearDTO, usuario: dict = Depends(obtener_usuario_actual)
):
    try:
        return servicio.crear_solicitud(datos, usuario)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo enviar la solicitud a Jira. Intente nuevamente.",
        ) from error


@router.get(
    "/tipos",
    response_model=List[TipoSolicitudRespuestaDTO],
    summary="Listar los tipos de solicitud disponibles",
)
def listar_tipos(_: dict = Depends(obtener_usuario_actual)):
    return servicio.listar_tipos()


@router.get(
    "/",
    response_model=List[SolicitudRespuestaDTO],
    summary="Listar las solicitudes registradas",
)
def listar_solicitudes(usuario_actual: dict = Depends(obtener_usuario_actual)):
    if usuario_actual["rol"].lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador puede listar solicitudes",
        )
    return servicio.listar_solicitudes()
