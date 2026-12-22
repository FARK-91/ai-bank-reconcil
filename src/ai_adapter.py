import json

EXTRACTION_PROMPT = (
    "Extrae únicamente los movimientos bancarios reales del siguiente estado de cuenta en Markdown.\n"
    "Responde solo con un arreglo JSON de objetos con las claves: "
    "date (YYYY-MM-DD), ref, payment_ref, amount (número con punto decimal; "
    "positivo para ABONOS, negativo para CARGOS).\n"
    "Reglas:\n"
    "- Si cada fila solo muestra el día, combina 'Período: MM-YYYY' con ese día para formar YYYY-MM-DD. "
    "Si ya trae fecha completa, consérvala en YYYY-MM-DD.\n"
    "- Convierte montos en formato local ('.' miles, ',' decimales) a número decimal estándar.\n"
    "- Excluye encabezados repetidos, banners publicitarios, tablas de resumen "
    "(RESUMEN DE MOVIMIENTOS, RESUMEN DE SALDOS) y la fila SALDO MES ANTERIOR.\n"
    "- Si no hay movimientos bancarios válidos, responde [].\n\n"
    "{markdown}"
)


class AiClient:
    def __init__(self, complete_fn):
        self._complete_fn = complete_fn

    def extract_movements(self, markdown):
        prompt = EXTRACTION_PROMPT.format(markdown=markdown)
        raw_response = self._complete_fn(prompt)
        return json.loads(raw_response)
