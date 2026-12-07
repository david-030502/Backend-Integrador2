from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.controladores import TelemetriaController, AlertaController, UsuarioController, DispositivoController, ReporteController, SolicitudController
from app.core.database import init_db
from app.core.handler_errores import manejar_excepcion_no_controlada


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield

#App principal
app = FastAPI(
    title = "Monitoreo Avícola Los Andes",
    description = "API IoT para el monitoreo de aves durante el transporte",
    version = "1.0.0",
    lifespan=lifespan,
)

#Configuracion de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173",
                   "http://127.0.0.1:5173",
                   "https://www.losandes.smashiv.com",
                   "https://losandes.smashiv.com",
                   "https://smashiv.com",
                   "https://www.smashiv.com",
                   # TODO: agregar aca despues la ip del servidor.
                   ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

#Conectar el controlador 
app.include_router(TelemetriaController.router, prefix="/api")
app.include_router(AlertaController.router, prefix="/api" )
app.include_router(UsuarioController.router, prefix="/api")
app.include_router(DispositivoController.router, prefix="/api")
app.include_router(ReporteController.router, prefix="/api")
app.include_router(SolicitudController.router, prefix="/api")

app.add_exception_handler(Exception, manejar_excepcion_no_controlada)

@app.get("/")
def inicio():
    return{
        "mensaje" : "Servidor Monitoreo IoT",
        "documentacion" : "/docs"
    }


Instrumentator().instrument(app).expose(
    app, endpoint="/metrics", include_in_schema=False
)
