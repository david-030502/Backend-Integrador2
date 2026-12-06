import traceback
from datetime import datetime, timezone

from fastapi import Request
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse

from app.integraciones.reportador import reportador_errores


async def manejar_excepcion_no_controlada(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc.detail)},
        )

    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tipo = type(exc).__name__
    metodo = request.method
    ruta = request.url.path

    firma = f"{metodo}:{ruta}:{tipo}"
    resumen = f"[Backend] Error no controlado en {metodo} {ruta}"

    tb_completo = list(traceback.TracebackException.from_exception(exc).format())
    lineas_tb = tb_completo[-10:]
    tb_texto = "".join(lineas_tb)

    descripcion = (
        f"Timestamp (UTC): {ahora}\n"
        f"Excepción: {tipo}\n"
        f"Ruta: {metodo} {ruta}\n"
        f"\n"
        f"Traceback:\n{tb_texto}"
    )

    reportador_errores.reportar(firma, resumen, descripcion)

    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor"},
    )