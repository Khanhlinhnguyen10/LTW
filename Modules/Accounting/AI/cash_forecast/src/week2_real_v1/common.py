import csv, json, hashlib
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

R = Path(__file__).resolve().parents[2]
V = "week2_real_v1"

D = R / "data/splits" / V
O = R / "reports" / V
C = R / "configs" / V
M = R / "docs" / V

W = timedelta(days=7)
D6 = timedelta(days=6)
TARGETS = ("inflow_actual", "outflow_actual")


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def read_csv(rel):
    with (R / rel).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_json(rel):
    return json.loads(
        (R / rel).read_text(encoding="utf-8-sig")
    )


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def txt(p, text):
    with p.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)


def js(p, obj):
    txt(
        p,
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    )


def table(p, header, rows):
    with p.open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def flag(v):
    s = str(v).strip().lower()

    need(
        s in ("true", "false"),
        "Invalid boolean: " + s
    )

    return s == "true"


def flow(weeks, start):
    row = weeks.get(start)
    return row[2] if row is not None else None


def load_weekly():

    spec = read_json("configs/temporal_split_spec.json")
    design = read_json("configs/experiment_design.json")

    cap = date.fromisoformat(spec["last_pretest_week_end"])
    selection = date.fromisoformat(spec["selection_cutoff"])

    folds = [
        (
            f["fold_id"],
            date.fromisoformat(f["train_end"]),
            date.fromisoformat(f["evaluation_start"]),
            date.fromisoformat(f["evaluation_end"])
        )
        for f in spec["folds"]
        if f["evaluation_type"] == "VALIDATION"
    ]

    tests = [
        f for f in spec["folds"]
        if f["evaluation_type"] == "TEST"
    ]

    need(
        len(folds) == 3
        and len(tests) == 1
        and date.fromisoformat(tests[0]["evaluation_start"]) > cap,
        "Invalid reserved final test"
    )

    for _, t, s, e in folds:

        need(
            t + timedelta(days=1) == s
            and s.weekday() == 0
            and e.weekday() == 6
            and e-s == timedelta(days=83)
            and e <= cap,
            "Invalid rolling fold"
        )

    need(
        all(
            folds[i][3] < folds[i+1][2]
            for i in range(2)
        ),
        "Fold overlap"
    )

    candidates = read_csv("docs/candidate_accounts.csv")

    ids = sorted(
        {r["account_id"] for r in candidates},
        key=int
    )

    need(
        len(ids) == len(candidates) == 20,
        "Expected 20 fixed accounts"
    )

    series = {a: {} for a in ids}

    for r in read_csv(
        "data/processed/weekly_cashflow_candidates.csv"
    ):

        start = date.fromisoformat(r["week_start"])
        end = date.fromisoformat(r["week_end"])

        if end > cap:
            continue

        a = r["account_id"]

        need(
            a in series
            and start.weekday() == 0
            and end == start+D6
            and start not in series[a],
            "Invalid weekly key"
        )

        observed = flag(r["has_transaction"])
        boundary = flag(r["is_boundary_week"])

        need(
            r["observation_status"] ==
            ("OBSERVED" if observed else "UNOBSERVED"),
            "Observation flag mismatch"
        )

        v = None

        if observed:

            i,o,n = [
                Decimal(r[k])
                for k in (*TARGETS, "net_cashflow")
            ]

            need(
                all(x.is_finite() for x in (i,o,n))
                and i >= 0
                and o >= 0
                and i-o == n,
                "Invalid monetary reconciliation"
            )

            if not boundary:
                v = (i,o)

        else:

            need(
                not any(
                    r[k].strip()
                    for k in (*TARGETS,"net_cashflow")
                ),
                "Missing week contains cash"
            )

        series[a][start] = (observed,boundary,v)

    for weeks in series.values():

        days = sorted(weeks)

        need(
            bool(days)
            and all(
                y-x == W
                for x,y in zip(days,days[1:])
            ),
            "Calendar gap"
        )

    return series, folds, cap, selection, design
