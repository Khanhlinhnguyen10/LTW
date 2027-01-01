from datetime import date, datetime, timedelta
from decimal import Decimal


def due_schedule(
    invoices,
    cutoff,
    entity_id,
    currency,
    verified_snapshot,
    collection_ratio,
    recurring_non_ap,
    verified_non_ap
):

    if not verified_snapshot or not verified_non_ap:

        return {
            "status":"BLOCKED_HISTORICAL_AR_AP",
            "prediction":None
        }

    if not isinstance(cutoff,datetime) or cutoff.tzinfo is None:
        raise ValueError("Timezone-aware cutoff required")

    if cutoff.date().weekday() != 6:
        raise ValueError("Sunday cutoff required")

    if (
        invoices is None
        or collection_ratio is None
        or recurring_non_ap is None
    ):

        return {
            "status":"ABSTAIN_MISSING_INPUT",
            "prediction":None
        }

    ratio = Decimal(str(collection_ratio))

    recurring = [
        Decimal(str(v))
        for v in recurring_non_ap
    ]

    if (
        not ratio.is_finite()
        or not 0 <= ratio <= 1
        or len(recurring) != 4
        or any(
            not v.is_finite() or v < 0
            for v in recurring
        )
    ):

        raise ValueError(
            "Invalid historical collection/expense inputs"
        )

    pred = [
        [Decimal(0),sum(recurring)/4]
        for _ in range(12)
    ]

    seen = set()

    for row in invoices:

        ref = row["invoice_ref"]

        if (
            ref in seen
            or row["entity_id"] != entity_id
            or row["currency"] != currency
        ):

            raise ValueError(
                "Duplicate invoice or entity/currency mismatch"
            )

        seen.add(ref)

        created = datetime.fromisoformat(row["created_at"])
        posted = date.fromisoformat(row["posting_date"])

        if (
            created.tzinfo is None
            or created > cutoff
            or posted > cutoff.date()
        ):

            raise ValueError(
                "Future or unverified invoice"
            )

        amount = Decimal(row["open_amount"])

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Invalid open amount")

        offset = (
            date.fromisoformat(row["due_date"])
            - cutoff.date()
        ).days

        if offset <= 0:

            return {
                "status":"ABSTAIN_OVERDUE_POLICY_PENDING",
                "prediction":None
            }

        idx = (offset-1)//7
        direction = row["direction"]

        if direction not in ("receivable","payable"):
            raise ValueError("Invalid invoice direction")

        if idx < 12:

            if direction == "receivable":
                pred[idx][0] += amount*ratio
            else:
                pred[idx][1] += amount

    return {
        "status":"PILOT_DUE_SCHEDULE",
        "prediction":pred
    }
