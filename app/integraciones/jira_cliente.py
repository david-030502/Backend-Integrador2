import base64

import httpx

from app.core.config import jira_settings


def _texto_a_adf(texto: str) -> dict:
    contenido = []
    for indice, linea in enumerate(texto.splitlines()):
        if indice:
            contenido.append({"type": "hardBreak"})
        contenido.append({"type": "text", "text": linea})
    return {"type": "doc", "version": 1, "content": [{"type": "paragraph", "content": contenido}]}


class ClienteJira:
    def __init__(self):
        credencial = base64.b64encode(
            f"{jira_settings.email}:{jira_settings.clave}".encode("utf-8")
        ).decode("utf-8")
        self._base_url = f"{jira_settings.dominio}/rest/api/3"
        self._encabezados = {
            "Authorization": f"Basic {credencial}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def crear_issue(
        self,
        resumen: str,
        descripcion: str,
        tipo_issue: str | None = None,
        prioridad: str | None = None,
    ) -> str:
        carga = {
            "fields": {
                "project": {"key": jira_settings.proyecto},
                "issuetype": {"id": tipo_issue or jira_settings.tipo_issue},
                "summary": resumen,
                "description": _texto_a_adf(descripcion),
                "priority": {"name": prioridad or jira_settings.prioridad},
            }
        }
        with httpx.Client(headers=self._encabezados, timeout=10.0) as cliente:
            respuesta = cliente.post(f"{self._base_url}/issue", json=carga)
            respuesta.raise_for_status()
            return respuesta.json()["key"]

    def adjuntar_archivo(
        self,
        clave_issue: str,
        nombre_archivo: str,
        contenido: bytes,
        tipo_contenido: str,
    ) -> None:
        encabezados = {
            "Authorization": self._encabezados["Authorization"],
            "Accept": "application/json",
            "X-Atlassian-Token": "no-check",
        }
        with httpx.Client(headers=encabezados, timeout=30.0) as cliente:
            respuesta = cliente.post(
                f"{self._base_url}/issue/{clave_issue}/attachments",
                files={"file": (nombre_archivo, contenido, tipo_contenido)},
            )
            respuesta.raise_for_status()
