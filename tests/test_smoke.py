def test_inicio(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "mensaje" in respuesta.json()


def test_openapi(cliente):
    respuesta = cliente.get("/openapi.json")
    assert respuesta.status_code == 200
    assert respuesta.json()["info"]["title"] == "Monitoreo Avícola Los Andes"
    assert "/metrics" not in respuesta.json()["paths"]


def test_metrics(cliente):
    respuesta = cliente.get("/metrics")
    assert respuesta.status_code == 200
    assert "# HELP" in respuesta.text
