from datetime import datetime

from fastapi import APIRouter, status, HTTPException, Depends
from fastapi.responses import Response
from typing import List

from app.dto.TelemetriaDTO import TelemetriaLoteEntradaDTO, TelemetriaRespuestaDTO
from app.servicios.TelemetriaService import TelemetriaService
from app.servicios.DispositivoService import DispositivoService
from app.core.auth import obtener_usuario_actual
from app.core.telemetria_auth import calcular_firma, reservar_nonce, verificar_firma

router = APIRouter(prefix="/telemetria", tags = ["Telemetria"])
servicio = TelemetriaService()
servicio_dispositivos = DispositivoService()

@router.post("/",status_code=status.HTTP_201_CREATED)
def recibir_telemetria(datos: TelemetriaLoteEntradaDTO):
    """
        Endpoint que recibe el paquete JSON desde el ESP32,
        lo valida mediante el DTO y lo manda a procesar al
        servicio
    """
    try:
        firma_valida = verificar_firma(datos)
    except ValueError as error:
        print(f"[telemetria] 401 falta_lectura device={datos.device_id}: {error}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        ) from error

    if not firma_valida:
        mensaje_canonico, firma_esperada = calcular_firma(datos)
        print(
            f"[telemetria] 401 firma_invalida device={datos.device_id} "
            f"nonce={datos.nonce}\n"
            f"    mensaje_canonico={mensaje_canonico}\n"
            f"    firma_recibida={datos.signature.lower()}\n"
            f"    firma_esperada={firma_esperada}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="signature invalida",
        )
    if not reservar_nonce(datos):
        print(
            f"[telemetria] 401 nonce_repetido device={datos.device_id} "
            f"nonce={datos.nonce}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="nonce repetido (posible replay)",
        )

    dispositivo = servicio_dispositivos.obtener_dispositivo_bymac(datos.device_id)
    if not dispositivo:
        dispositivo = servicio_dispositivos.registrar_dispositivo_bymac(
            datos.device_id
        )

    print("Payload recibido:", datos.model_dump_json())
    respuesta = servicio.procesar_lote_telemetria(datos, dispositivo.id_dispositivo)
    return respuesta

@router.get("/")
def consultar_telemetria(limite: int=10, _: dict = Depends(obtener_usuario_actual)):
    """Endpoint para que el front reciba las últimas lecturas de los camiones"""
    if limite < 0 :
        # TODO: Decidir despues si para este caso emitir una excepcion o solo ignorar. Por ahora se ignora.
        # raise HTTPException(
        #    status_code=status.HTTP_400_BAD_REQUEST,
        #    detail=f"No existe un limite negativo"
        #)
        limite = 10

    return servicio.obtener_ultimas_lecturas(limite)

@router.get(
    "/dispositivo/{id_dispositivo}/exportar",
    summary="Exportar la telemetría del dispositivo en CSV",
)
def exportar_telemetria_csv(
    id_dispositivo: int,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    _: dict = Depends(obtener_usuario_actual),
):
    try:
        contenido = servicio.exportar_csv(id_dispositivo, desde, hasta)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    return Response(
        content=contenido,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="telemetria_{id_dispositivo}.csv"'
        },
    )

@router.get(
    "/dispositivo/{id_dispositivo}/perdidas-gps",
    response_model=List[TelemetriaRespuestaDTO],
    summary="Lecturas del dispositivo sin señal GPS",
)
def obtener_perdidas_gps(
    id_dispositivo: int,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    _: dict = Depends(obtener_usuario_actual),
):
    try:
        return servicio.obtener_perdidas_gps(id_dispositivo, desde, hasta)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

@router.get(
    "/dispositivo/{id_dispositivo}",
    response_model=List[TelemetriaRespuestaDTO],
    summary="Historial de telemetría del camión"
)
def obtener_historial_camion(id_dispositivo, limite:int = 10, _: dict = Depends(obtener_usuario_actual)):
    if limite < 0:
        #default
        limite = 10
    return servicio.obtener_ultimas_lecturas_byunidad(id_dispositivo, limite)

@router.get(
    "/dispositivo/{id_dispositivo}/ultima",
    response_model=TelemetriaRespuestaDTO,
    summary="Ultima lectura y ubicacion del camión"
)
def obtener_ultima_lectura_byunidad(id_dispositivo, _: dict = Depends(obtener_usuario_actual)):
    lectura = servicio.obtener_ultima_lectura_byunidad(id_dispositivo)
    if not lectura:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontraron lecturas para el dispositivo {id_dispositivo}"
        )
    return lectura

@router.get(
    "/recientes",
    response_model=List[TelemetriaRespuestaDTO],
    summary="Historial general"
)
def obtener_historial_general(limite: int = 10, _: dict = Depends(obtener_usuario_actual)):
    if limite < 0:
        # default
        limite = 10
    return servicio.obtener_ultimas_lecturas(limite)