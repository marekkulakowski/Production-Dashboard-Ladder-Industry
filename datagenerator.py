import datetime
import os
import random
import holidays
import pandas as pd

# 1. Reference tables
STANDARD_TIME_DATA = [
    {"Product_Code": "LL-6", "est_prod_time_min": 1.2},
    {"Product_Code": "LL-8", "est_prod_time_min": 1.5},
    {"Product_Code": "LL-10", "est_prod_time_min": 1.8},
    {"Product_Code": "LL-12", "est_prod_time_min": 2.1},
]

BOM_DATA = [
    {"Product_Code": "LL-6", "Material_Code": "RP_ALU_55x20x1,3x1650", "kg_per_pt": 1.654},
    {"Product_Code": "LL-6", "Material_Code": "RG_ALU_27x27", "kg_per_pt": 0.866},
    {"Product_Code": "LL-6", "Material_Code": "FT_PP_BL_55x20", "kg_per_pt": 0.240},
    {"Product_Code": "LL-8", "Material_Code": "RP_ALU_55x20x1,3x2190", "kg_per_pt": 2.194},
    {"Product_Code": "LL-8", "Material_Code": "RG_ALU_27x27", "kg_per_pt": 1.155},
    {"Product_Code": "LL-8", "Material_Code": "FT_PP_BL_55x20", "kg_per_pt": 0.240},
    {"Product_Code": "LL-10", "Material_Code": "RP_ALU_65x20x1,4x2730", "kg_per_pt": 3.118},
    {"Product_Code": "LL-10", "Material_Code": "RG_ALU_27x27", "kg_per_pt": 1.444},
    {"Product_Code": "LL-10", "Material_Code": "FT_PP_BL_65x20", "kg_per_pt": 0.280},
    {"Product_Code": "LL-12", "Material_Code": "RP_ALU_65x20x1,4x3270", "kg_per_pt": 3.734},
    {"Product_Code": "LL-12", "Material_Code": "RG_ALU_27x27", "kg_per_pt": 1.733},
    {"Product_Code": "LL-12", "Material_Code": "FT_PP_BL_65x20", "kg_per_pt": 0.280},
]

OPERATORS = [
    "Jan Nowak",
    "Anna Kwiatkowska",
    "Robert Kowalski",
    "Piotr Lewandowski",
]

MINOR_DOWNTIME_REASONS = [
    "Material Shortage",
    "Material Jam",
    "Tooling Adjustment",
    "Quality Issue",
]

DEFECT_COLS = [
    "Defect_Foot_Fitting",
    "Defect_Hole_Misalignment",
    "Defect_Scratches",
    "Defect_Swaging",
    "Defect_Other",
]

PRODUCTION_REPORT_COLS = [
    "Production_Report_ID",
    "Report_Date",
    "Shift",
    "Operator_Name",
    "Product_Code",
    "Qty_Good",
    "Qty_Rejected",
    "Defect_Foot_Fitting",
    "Defect_Hole_Misalignment",
    "Defect_Scratches",
    "Defect_Swaging",
    "Defect_Other",
    "factor",
]

SCRAP_REPORT_COLS = [
    "Scrap_ID",
    "Production_Report_ID",
    "Material_Code",
    "Qty_kg",
]

DOWNTIME_EVENTS_COLS = [
    "Downtime_ID",
    "Production_Report_ID",
    "Downtime_Start",
    "Downtime_End",
    "Downtime_Reason",
]


def format_id_token(rep_date: datetime.date, shift_num: int) -> str:
    """Returns YYYY_MM_DD_shiftnumber with zero-padded month and day."""
    return f"{rep_date.year}_{rep_date.month:02d}_{rep_date.day:02d}_{shift_num}"


def generate_2026_shifts() -> list[tuple[datetime.date, int, datetime.datetime]]:
    """Generates all (date, shift_number, shift_start_dt) tuples for 2026
    starting from 2026-01-02 Shift 1 through 2026-12-31 Shift 2,
    Monday-Friday, excluding Polish public holidays.
    """
    pl_holidays = holidays.Poland(years=2026)
    start_date = datetime.date(2026, 1, 2)
    end_date = datetime.date(2026, 12, 31)

    shifts = []
    curr = start_date
    while curr <= end_date:
        if curr.weekday() < 5 and curr not in pl_holidays:
            shifts.append((curr, 1, datetime.datetime.combine(curr, datetime.time(6, 0))))
            shifts.append((curr, 2, datetime.datetime.combine(curr, datetime.time(14, 0))))
        curr += datetime.timedelta(days=1)
    return shifts


def generate_defects(qty_rejected: int) -> dict[str, int]:
    """Generates defect counts summing to a random integer in [qty_rejected, qty_rejected + 5].
    Defect_Foot_Fitting and Defect_Swaging have 2x weight compared to the other three columns.
    """
    target_sum = random.randint(qty_rejected, qty_rejected + 3)
    counts = {col: 0 for col in DEFECT_COLS}

    if target_sum <= 0:
        return counts

    weights = [2, 1, 1, 2, 1]
    picks = random.choices(DEFECT_COLS, weights=weights, k=target_sum)
    for col in picks:
        counts[col] += 1
    return counts


def find_non_overlapping_slot(
    duration_min: int,
    occupied: list[tuple[int, int]],
    shift_len_min: int = 480,
    max_attempts: int = 500,
) -> tuple[int, int] | None:
    """Finds a non-overlapping [start_min, end_min) interval within [0, shift_len_min)."""
    if duration_min > shift_len_min:
        return None

    for _ in range(max_attempts):
        start_min = random.randint(0, shift_len_min - duration_min)
        end_min = start_min + duration_min
        overlaps = any(
            start_min < occ_end and end_min > occ_start
            for occ_start, occ_end in occupied
        )
        if not overlaps:
            occupied.append((start_min, end_min))
            return start_min, end_min
    return None


def load_or_init_csv(filepath: str, columns: list[str]) -> pd.DataFrame:
    """Loads an existing semicolon-separated CSV or creates an empty DataFrame with given columns."""
    if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
        df = pd.read_csv(filepath, sep=";")
        df = df.loc[:, ~df.columns.str.startswith("Unnamed:")]
        df.columns = df.columns.str.strip()
        for col in columns:
            if col not in df.columns:
                df[col] = pd.NA
        return df[columns]
    return pd.DataFrame(columns=columns)


def build_reports(
    prod_path: str = "production_report.csv",
    scrap_path: str = "scrap_report.csv",
    downtime_path: str = "downtime_events.csv",
    seed: int | None = None,
):
    if seed is not None:
        random.seed(seed)

    std_df = pd.DataFrame(STANDARD_TIME_DATA)
    std_times = dict(zip(std_df["Product_Code"], std_df["est_prod_time_min"]))
    product_codes = list(std_times.keys())

    bom_df = pd.DataFrame(BOM_DATA)
    bom_by_product = {
        code: grp[["Material_Code", "kg_per_pt"]].to_dict("records")
        for code, grp in bom_df.groupby("Product_Code", sort=False)
    }

    existing_prod = load_or_init_csv(prod_path, PRODUCTION_REPORT_COLS)
    existing_scrap = load_or_init_csv(scrap_path, SCRAP_REPORT_COLS)
    existing_downtime = load_or_init_csv(downtime_path, DOWNTIME_EVENTS_COLS)

    all_shifts = generate_2026_shifts()

    if not existing_prod.empty and "Production_Report_ID" in existing_prod.columns:
        existing_ids = set(existing_prod["Production_Report_ID"].dropna().astype(str))
        shifts_to_run = [
            s for s in all_shifts
            if f"PR_{format_id_token(s[0], s[1])}" not in existing_ids
        ]
    else:
        shifts_to_run = all_shifts

    prod_rows = []
    scrap_rows = []
    downtime_rows = []

    prev_product_code: str | None = (
        str(existing_prod["Product_Code"].dropna().iloc[-1])
        if not existing_prod.empty and not existing_prod["Product_Code"].dropna().empty
        else None
    )
    remaining_shifts_for_current_product = 0
    current_product_code: str | None = None

    for idx, (rep_date, shift_num, shift_start_dt) in enumerate(shifts_to_run):
        base_token = format_id_token(rep_date, shift_num)
        report_id = f"PR_{base_token}"
        operator_name = OPERATORS[idx % len(OPERATORS)]

        if remaining_shifts_for_current_product <= 0 or current_product_code is None:
            candidates = [c for c in product_codes if c != current_product_code]
            current_product_code = random.choice(candidates)
            remaining_shifts_for_current_product = random.randint(2, 6)

        is_changeover = (
            prev_product_code is not None and current_product_code != prev_product_code
        )
        remaining_shifts_for_current_product -= 1

        avail_minutes = 450 - (30 if is_changeover else 0)
        est_prod_time = std_times[current_product_code]
        factor = round(random.uniform(0.60, 1.10), 4)
        qty_good = int(round((avail_minutes / est_prod_time) * factor))
        qty_rejected = int(round(qty_good * random.uniform(0.01, 0.07)))
        defects = generate_defects(qty_rejected)

        prod_rows.append({
            "Production_Report_ID": report_id,
            "Report_Date": rep_date.strftime("%Y-%m-%d"),
            "Shift": shift_num,
            "Operator_Name": operator_name,
            "Product_Code": current_product_code,
            "Qty_Good": qty_good,
            "Qty_Rejected": qty_rejected,
            **defects,
            "factor": factor,
        })

        # 2. Scrap report (3 records per production report)
        materials = bom_by_product[current_product_code]
        for seq_num, mat in enumerate(materials, start=1):
            mat_code = mat["Material_Code"]
            kg_per_pt = mat["kg_per_pt"]
            scrap_factor = random.uniform(0.0, 0.03)
            if mat_code == "RG_ALU_27x27":
                scrap_factor += 0.04
            raw_qty_kg = (qty_good * kg_per_pt * scrap_factor) + (qty_rejected * kg_per_pt)
            qty_kg = round(raw_qty_kg, 2)  # Round to 10 grams (0.01 kg)

            scrap_rows.append({
                "Scrap_ID": f"SC_{base_token}_{seq_num}",
                "Production_Report_ID": report_id,
                "Material_Code": mat_code,
                "Qty_kg": qty_kg,
            })

        # 3. Downtime events (0 to 4 records per production report, non-overlapping)
        occupied_slots: list[tuple[int, int]] = []
        shift_events: list[tuple[int, int, str]] = []

        if is_changeover:
            co_dur = random.randint(20, 40)
            slot = find_non_overlapping_slot(co_dur, occupied_slots)
            if slot is not None:
                occupied_slots.remove(slot)
                occupied_slots.append((0, co_dur))
                shift_events.append((0, co_dur, "Changeover"))

        # Independent conditions so overlapping ranges (e.g. 0.60-0.75 and 0.60-0.85) both apply
        if 0.60 <= factor <= 0.75:
            mf_dur = random.randint(30, 120)
            slot = find_non_overlapping_slot(mf_dur, occupied_slots)
            if slot is not None:
                shift_events.append((slot[0], slot[1], "Machine Failure"))

        if 0.60 <= factor <= 0.85:
            for _ in range(2):
                dur = random.randint(10, 40)
                slot = find_non_overlapping_slot(dur, occupied_slots)
                if slot is not None:
                    reason = random.choice(MINOR_DOWNTIME_REASONS)
                    shift_events.append((slot[0], slot[1], reason))
        elif 0.85 < factor <= 0.95:
            dur = random.randint(10, 40)
            slot = find_non_overlapping_slot(dur, occupied_slots)
            if slot is not None:
                reason = random.choice(MINOR_DOWNTIME_REASONS)
                shift_events.append((slot[0], slot[1], reason))

        shift_events.sort(key=lambda x: x[0])
        for dt_seq, (start_min, end_min, reason) in enumerate(shift_events[:4], start=1):
            dt_start = shift_start_dt + datetime.timedelta(minutes=start_min)
            dt_end = shift_start_dt + datetime.timedelta(minutes=end_min)
            downtime_rows.append({
                "Downtime_ID": f"DT_{base_token}_{dt_seq}",
                "Production_Report_ID": report_id,
                "Downtime_Start": dt_start.strftime("%Y-%m-%d %H:%M"),
                "Downtime_End": dt_end.strftime("%Y-%m-%d %H:%M"),
                "Downtime_Reason": reason,
            })

        prev_product_code = current_product_code

    new_prod_df = pd.DataFrame(prod_rows, columns=PRODUCTION_REPORT_COLS)
    final_prod_df = pd.concat([existing_prod, new_prod_df], ignore_index=True)

    if "factor" in final_prod_df.columns:
        final_prod_df = final_prod_df.drop(columns=["factor"])

    new_scrap_df = pd.DataFrame(scrap_rows, columns=SCRAP_REPORT_COLS)
    final_scrap_df = pd.concat([existing_scrap, new_scrap_df], ignore_index=True)

    new_downtime_df = pd.DataFrame(downtime_rows, columns=DOWNTIME_EVENTS_COLS)
    final_downtime_df = pd.concat([existing_downtime, new_downtime_df], ignore_index=True)

    final_prod_df.to_csv(prod_path, sep=";", index=False)
    final_scrap_df.to_csv(scrap_path, sep=";", index=False)
    final_downtime_df.to_csv(downtime_path, sep=";", index=False)

    print(f"Added {len(new_prod_df)} rows to '{prod_path}' (without 'factor' column).")
    print(f"Added {len(new_scrap_df)} rows to '{scrap_path}'.")
    print(f"Added {len(new_downtime_df)} rows to '{downtime_path}'.")


if __name__ == "__main__":
    build_reports()