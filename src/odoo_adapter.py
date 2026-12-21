class OdooClient:
    def __init__(self, models, db, uid, password):
        self._models = models
        self._db = db
        self._uid = uid
        self._password = password

    def create_statement_lines(self, journal_id, movements):
        vals_list = [
            {
                "journal_id": journal_id,
                "date": m["date"],
                "ref": m["ref"],
                "payment_ref": m["payment_ref"],
                "amount": m["amount"],
            }
            for m in movements
        ]
        return self._models.execute_kw(
            self._db,
            self._uid,
            self._password,
            "account.bank.statement.line",
            "create",
            [vals_list],
        )
