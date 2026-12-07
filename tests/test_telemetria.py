import hashlib
import hmac
import secrets
import time

import pytest

from app.core.config import configuracion_hmac
from app.dto.UsuarioDTO import UsuarioCrearDTO
from app.entidades.Dispositivo import Dispositivo
from app.entidades.Telemetria import Telemetria
from app.repositorios.DispositivoRepositorio import DispositivoRepositorio
from app.repositorios.TelemetriaRepositorio import TelemetriaRepositorio
from app.servicios.UsuarioService import UsuarioService


def _firmar(payload):
    lecturas = {lectura["sensor"]: lectura for lectura in payload["readings"]}
    temperatura = lecturas["dht22_temp"]
    humedad = lecturas["dht22_hum"]
    gases = lecturas["mq135_raw"]
    mensaje = "|".join(
        (
            payload["device_id"],
            str(payload["batch_id"]),
            str(payload["nonce"]),
            str(temperatura["t"]),
            str(int(temperatura["v"] * 10)),
            str(int(humedad["v"] * 10)),
            str(int(gases["v"])),
        )
    )
    return hmac.new(
        configuracion_hmac.secret.encode("utf-8"),
        mensaje.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _payload(device_id="E0:8C:FE:77:6D:D0", batch_id=1, nonce=None):
    if nonce is None:
        nonce = secrets.randbits(32)
    ahora = int(time.time())
    payload = {
        "device_id": device_id,
        "schema_version": 1,
        "batch_id": batch_id,
        "sent_at": ahora,
        "nonce": nonce,
        "readings": [
            {"sensor": "dht22_temp", "t": ahora, "v": 33.5},
            {"sensor": "dht22_hum", "t": ahora, "v": 60.0},
            {"sensor": "mq135_raw", "t": ahora, "v": 150.0},
        ],
        "gps": [
            {
                "t": ahora,
                "lat": -13.4080,
                "lon": -76.1320,
                "speed": 45.0,
                "alt": 150.0,
                "fix": 1,
            }
        ],
        "alerts": [],
    }
    payload["signature"] = _firmar(payload)
    return payload


def test_telemetria_valida(cliente):
    respuesta = cliente.post("/api/telemetria/", json=_payload())
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["mensaje"] == "Lote procesado exitosamente"
    assert "id_lectura" in cuerpo


def test_telemetria_firma_invalida(cliente):
    payload = _payload()
    payload["signature"] = "0" * 64
    respuesta = cliente.post("/api/telemetria/", json=payload)
    assert respuesta.status_code == 401


def test_telemetria_nonce_repetido(cliente):
    payload = _payload()
    assert cliente.post("/api/telemetria/", json=payload).status_code == 201
    assert cliente.post("/api/telemetria/", json=payload).status_code == 401


def test_telemetria_con_alerta(cliente):
    payload = _payload()
    # Las alertas no forman parte de la firma canónica, por lo que la firma sigue siendo válida.
    payload["alerts"] = [
        {
            "sensor": "dht22_temp",
            "type": "temp_high",
            "threshold": 30.0,
            "value": 33.5,
            "t": int(time.time()),
        }
    ]
    respuesta = cliente.post("/api/telemetria/", json=payload)
    assert respuesta.status_code == 201
    assert respuesta.json()["alerta_generada"]["id_alerta"] is not None


ADMIN = {
    "nombre": "Admin Test",
    "email": "admin@test.com",
    "contrasena": "Password123",
    "rol": "admin",
}


@pytest.fixture
def token_admin(cliente):
    UsuarioService().registrar_usuario(UsuarioCrearDTO(**ADMIN))
    respuesta = cliente.post(
        "/api/usuarios/login",
        json={"email": ADMIN["email"], "contrasena": ADMIN["contrasena"]},
    )
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


def _crear_dispositivo():
    return DispositivoRepositorio().guardar(
        Dispositivo(placa="ABC123", nombre_chofer="Chofer Test", estado="Activo")
    )


def _crear_lectura(id_dispositivo, latitud=None, longitud=None):
    return TelemetriaRepositorio().guardar(
        Telemetria(
            temperatura=25.0,
            humedad=60.0,
            gases=100.0,
            latitud=latitud,
            longitud=longitud,
            id_dispositivo=id_dispositivo,
        )
    )


def test_exportar_csv_devuelve_datos(cliente, token_admin):
    dispositivo = _crear_dispositivo()
    _crear_lectura(dispositivo.id_dispositivo, latitud=-12.0, longitud=-77.0)
    _crear_lectura(dispositivo.id_dispositivo, latitud=None, longitud=None)

    respuesta = cliente.get(
        f"/api/telemetria/dispositivo/{dispositivo.id_dispositivo}/exportar",
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("text/csv")

    lineas = respuesta.text.strip().splitlines()
    assert lineas[0] == "fecha_hora,temperatura,humedad,gases,latitud,longitud"
    assert len(lineas) == 3


def test_perdidas_gps_devuelve_solo_sin_coordenadas(cliente, token_admin):
    dispositivo = _crear_dispositivo()
    _crear_lectura(dispositivo.id_dispositivo, latitud=-12.0, longitud=-77.0)
    _crear_lectura(dispositivo.id_dispositivo, latitud=None, longitud=None)
    _crear_lectura(dispositivo.id_dispositivo, latitud=None, longitud=-77.0)

    respuesta = cliente.get(
        f"/api/telemetria/dispositivo/{dispositivo.id_dispositivo}/perdidas-gps",
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 200
    perdidas = respuesta.json()
    assert len(perdidas) == 2


def test_exportar_csv_rango_invalido_400(cliente, token_admin):
    dispositivo = _crear_dispositivo()
    respuesta = cliente.get(
        f"/api/telemetria/dispositivo/{dispositivo.id_dispositivo}/exportar",
        params={"desde": "2026-12-10T00:00:00", "hasta": "2026-12-01T00:00:00"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert respuesta.status_code == 400
