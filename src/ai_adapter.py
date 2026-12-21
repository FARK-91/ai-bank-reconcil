import json

EXTRACTION_PROMPT = (
    "Extrae los movimientos bancarios del siguiente estado de cuenta en Markdown. "
    "Responde únicamente con un arreglo JSON de objetos con las claves: "
    "date, ref, payment_ref, amount (positivo para abonos, negativo para cargos).\n\n"
    "{markdown}"
)


class AiClient:
    def __init__(self, complete_fn):
        self._complete_fn = complete_fn

    def extract_movements(self, markdown):
        prompt = EXTRACTION_PROMPT.format(markdown=markdown)
        raw_response = self._complete_fn(prompt)
        return json.loads(raw_response)
