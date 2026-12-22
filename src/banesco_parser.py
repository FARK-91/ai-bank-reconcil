import io
import re

import pdfplumber

from src.markdown import PERIOD_PATTERN

DAY_PATTERN = re.compile(r"^\d{1,2}$")
AMOUNT_PATTERN = re.compile(r"^-?\d{1,3}(?:\.\d{3})*,\d{2}$")
IGNORED_MARKERS = ("SALDO MES ANTERIOR", "RESUMEN DE MOVIMIENTOS", "RESUMEN DE SALDOS")


def _parse_local_amount(raw):
    cleaned = (raw or "").strip().replace(".", "").replace(",", ".")
    return float(cleaned) if cleaned else None


def _parse_row(row, year_month):
    cells = [(cell or "").strip() for cell in row]
    if len(cells) < 4 or not DAY_PATTERN.match(cells[0]):
        return None
    concept = cells[2]
    upper_concept = concept.upper()
    if any(marker in upper_concept for marker in IGNORED_MARKERS):
        return None

    if len(cells) >= 5:
        cargo = _parse_local_amount(cells[3])
        abono = _parse_local_amount(cells[4])
        if abono is not None:
            amount = abs(abono)
        elif cargo is not None:
            amount = -abs(cargo)
        else:
            return None
    else:
        amount = _parse_local_amount(cells[3])
        if amount is None:
            return None

    return {
        "date": f"{year_month}-{int(cells[0]):02d}",
        "ref": cells[1],
        "payment_ref": concept,
        "amount": amount,
    }


def _group_words_by_line(words, tolerance=2.0):
    lines = []
    for word in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(word["top"] - lines[-1][0]["top"]) <= tolerance:
            lines[-1].append(word)
        else:
            lines.append([word])
    return lines


def _parse_positioned_panel(words, x_min, x_max, min_top, year_month, ref_x0, concept_x0, cargos_x0, cargos_x1, abonos_x0, abonos_x1):
    panel_words = [
        w for w in words if x_min <= w["x0"] < x_max and w["top"] > min_top
    ]
    day_end = ref_x0 - 20.0
    ref_end = concept_x0 - 35.0
    amount_start = cargos_x0 - 20.0
    midpoint = (cargos_x1 + abonos_x0) / 2.0
    abono_end = abonos_x1 + 10.0

    movements = []
    for line in _group_words_by_line(panel_words):
        line.sort(key=lambda w: w["x0"])
        if len(line) < 4:
            continue
        joined_upper = " ".join(w["text"] for w in line).upper()
        if any(marker in joined_upper for marker in IGNORED_MARKERS):
            continue

        day_text = "".join(w["text"] for w in line if w["x0"] < day_end).strip()
        if not DAY_PATTERN.match(day_text):
            continue
        ref_text = "".join(w["text"] for w in line if day_end <= w["x0"] < ref_end).strip()
        concept_text = " ".join(
            w["text"] for w in line if ref_end <= w["x0"] < amount_start
        ).strip()
        if concept_text and sum(1 for t in concept_text.split() if len(t) == 1) > len(concept_text.split()) / 2:
            concept_text = concept_text.replace(" ", "")

        cargo_text = "".join(w["text"] for w in line if amount_start <= w["x0"] and w["x1"] <= midpoint).strip()
        abono_text = "".join(w["text"] for w in line if midpoint < w["x1"] <= abono_end).strip()

        if AMOUNT_PATTERN.match(abono_text):
            amount = abs(_parse_local_amount(abono_text))
        elif AMOUNT_PATTERN.match(cargo_text):
            amount = -abs(_parse_local_amount(cargo_text))
        else:
            continue

        movements.append(
            {
                "date": f"{year_month}-{int(day_text):02d}",
                "ref": ref_text,
                "payment_ref": concept_text,
                "amount": amount,
            }
        )
    return movements


def _extract_positioned_movements(page, year_month):
    words = page.extract_words() or []
    headers = sorted(
        [w for w in words if w["text"] == "DETALLEDEMOVIMIENTOS"],
        key=lambda w: w["x0"],
    )
    if not headers:
        return []
    movements = []
    for idx, header in enumerate(headers):
        x_min = header["x0"] - 10.0
        x_max = headers[idx + 1]["x0"] - 10.0 if idx + 1 < len(headers) else page.width + 10.0
        header_row_top = header["top"] + 5.0

        def _find_col(label):
            matches = [
                w for w in words
                if x_min <= w["x0"] < x_max and w["text"] == label and w["top"] >= header_row_top
            ]
            return matches[0] if matches else None

        ref_header = _find_col("REF.")
        concept_header = _find_col("CONCEPTO")
        cargos_header = _find_col("CARGOS")
        abonos_header = _find_col("ABONOS")
        if not all((ref_header, concept_header, cargos_header, abonos_header)):
            continue
        movements.extend(
            _parse_positioned_panel(
                words,
                x_min=x_min,
                x_max=x_max,
                min_top=cargos_header["top"] + 4.0,
                year_month=year_month,
                ref_x0=ref_header["x0"],
                concept_x0=concept_header["x0"],
                cargos_x0=cargos_header["x0"],
                cargos_x1=cargos_header["x1"],
                abonos_x0=abonos_header["x0"],
                abonos_x1=abonos_header["x1"],
            )
        )
    return movements


def parse_banesco_pdf_movements(pdf_bytes):
    movements = []
    year_month = None
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if year_month is None:
                match = PERIOD_PATTERN.search(text)
                if match:
                    month, year = match.group(1).split("-")
                    year_month = f"{year}-{month}"
            if not year_month:
                continue
            if hasattr(page, "extract_words"):
                positioned = _extract_positioned_movements(page, year_month)
                if positioned:
                    movements.extend(positioned)
                    continue
            for table in page.extract_tables() or []:
                for row in table:
                    parsed = _parse_row(row, year_month)
                    if parsed:
                        movements.append(parsed)
    return movements
