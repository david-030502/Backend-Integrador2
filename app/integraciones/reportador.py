import threading
import time
from concurrent.futures import ThreadPoolExecutor

from app.core.config import jira_settings
from app.integraciones.jira_cliente import ClienteJira


class ReportadorErrores:
    def __init__(self, cliente: ClienteJira, cooldown_segundos: int):
        self._cliente = cliente
        self._cooldown = cooldown_segundos
        self._ultimos: dict[str, float] = {}
        self._bloqueo = threading.Lock()
        self._ejecutor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="jira")

    def reportar(self, firma: str, resumen: str, descripcion: str) -> None:
        ahora = time.monotonic()
        with self._bloqueo:
            expirados = [
                f for f, v in self._ultimos.items() if v <= ahora
            ]
            for f in expirados:
                del self._ultimos[f]
            if firma in self._ultimos:
                return
            self._ultimos[firma] = ahora + self._cooldown
        self._ejecutor.submit(self._enviar, resumen, descripcion)

    def _enviar(self, resumen: str, descripcion: str) -> None:
        try:
            clave = self._cliente.crear_issue(resumen, descripcion)
            print(f"Jira issue creado: {clave}")
        except Exception as error:
            print(f"Error al crear issue Jira: {error}")


cliente_jira = ClienteJira()
reportador_errores = ReportadorErrores(
    cliente=cliente_jira,
    cooldown_segundos=jira_settings.cooldown_minutos * 60,
)