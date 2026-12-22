import json
import re

CODE_FENCE_PATTERN = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)

EXTRACTION_PROMPT = (
    "Extrae únicamente los movimientos bancarios reales del siguiente estado de cuenta en Markdown.\n"
    "Responde solo con un arreglo JSON minificado de arreglos compactos "
    "[date, ref, payment_ref, amount] donde date es YYYY-MM-DD y amount es número con punto decimal "
    "(positivo para ABONOS, negativo para CARGOS).\n"
    "Reglas:\n"
    "- Si cada fila solo muestra el día, combina 'Período: MM-YYYY' con ese día para formar YYYY-MM-DD. "
    "Si ya trae fecha completa, consérvala en YYYY-MM-DD.\n"
    "- Convierte montos en formato local ('.' miles, ',' decimales) a número decimal estándar.\n"
    "- Excluye encabezados repetidos, banners publicitarios, tablas de resumen "
    "(RESUMEN DE MOVIMIENTOS, RESUMEN DE SALDOS) y la fila SALDO MES ANTERIOR.\n"
    "- Si no hay movimientos bancarios válidos, responde [].\n\n"
    "{markdown}"
)


def _normalize_movement(item):
    if isinstance(item, list) and len(item) == 4:
        return {
            "date": item[0],
            "ref": item[1],
            "payment_ref": item[2],
            "amount": item[3],
        }
    return item


class AiClient:
    def __init__(self, complete_fn):
        self._complete_fn = complete_fn

    def extract_movements(self, markdown):
        prompt = EXTRACTION_PROMPT.format(markdown=markdown)
        raw_response = self._complete_fn(prompt)
        if not raw_response or not isinstance(raw_response, str):
            print("[IA] Respuesta vacia o nula del modelo.", flush=True)
            raise ValueError("La respuesta de IA esta vacia o es None.")
        cleaned = CODE_FENCE_PATTERN.sub("", raw_response.strip()).strip()
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            print(f"[IA] JSON invalido o truncado ({exc.msg}).", flush=True)
            raise ValueError(f"La respuesta de IA no es JSON valido o esta truncada: {exc}") from exc
        if not isinstance(parsed, list):
            print(f"[IA] Formato inesperado: se esperaba lista y llego {type(parsed).__name__}.", flush=True)
            raise ValueError("La respuesta de IA debe ser un arreglo JSON.")
        return [_normalize_movement(item) for item in parsed]
