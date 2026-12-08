from app.dto.ReporteDTO import ReporteCrearDTO
from app.integraciones.jira_cliente import ClienteJira


IMPACTO_A_PRIORIDAD = {
    "alto": "High",
    "medio": "Medium",
    "bajo": "Low",
}


class ReporteService:
    def __init__(self):
        self.cliente_jira = ClienteJira()

    def crear_reporte(self, datos: ReporteCrearDTO) -> str:
        resumen = f"[BUG][{datos.categoria}] {datos.titulo}"
        descripcion = (
            f"Reportado por: {datos.email}\n"
            f"Categoría: {datos.categoria}\n"
            f"Impacto: {datos.impacto}\n"
            f"\n"
            f"Descripción del problema:\n{datos.descripcion}"
        )
        prioridad = IMPACTO_A_PRIORIDAD[datos.impacto]
        return self.cliente_jira.crear_issue(resumen, descripcion, prioridad=prioridad)
