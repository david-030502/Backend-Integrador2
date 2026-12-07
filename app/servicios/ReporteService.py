from app.dto.ReporteDTO import ReporteCrearDTO
from app.integraciones.jira_cliente import ClienteJira


class ReporteService:
    def __init__(self):
        self.cliente_jira = ClienteJira()

    def crear_reporte(self, datos: ReporteCrearDTO) -> str:
        resumen = f"[BUG] {datos.titulo}"
        descripcion = (
            f"Reportado por: {datos.email}\n\n"
            f"Descripción del problema:\n{datos.descripcion}"
        )
        return self.cliente_jira.crear_issue(resumen, descripcion)
