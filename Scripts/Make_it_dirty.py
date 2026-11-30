import os
import random
import pandas as pd

# Controlled variants for known values
KNOWN_VARIANTS: dict[str, list[str]] = {
    # Operators
    "Anna Kwiatkowska": ["Anna Kwiatkowska ", "ANNA KWIATKOWSKA", "Anna Kwiatkowka"],
    "Robert Kowalski": [" Robert Kowalski", "robert kowalski", "Robert Kowalskii"],
    "Piotr Lewandowski": ["Piotr Lewandowski ", "PIOTR LEWANDOWSKI", "Piotr Lewndowski"],
    "Jan Nowak": [" jan nowak ", "JAN NOWAK", "Jan Nowka"],
    # Product_Code
    "LL-6": ["ll-6", "LL_6", "LL6", "LL-6 "],
    "LL-8": ["ll-8", "LL_8", "LL8", " LL-8"],
    "LL-10": ["ll-10", "LL_10", "LL10", "LL-10 "],
    "LL-12": ["ll-12", "LL_12", "LL12", " LL-12"],
    # Material_Code
    "RP_ALU_55x20x1,3x1650": [
        "rp_alu_55x20x1,3x1650",
        "RP_ALU_55X20X1.3X1650",
        "RP-ALU-55x20x1,3x1650",
        " RP_ALU_55x20x1,3x1650 ",
    ],
    "RP_ALU_55x20x1,3x2190": [
        "rp_alu_55x20x1,3x2190",
        "RP_ALU_55X20X1.3X2190",
        "RP-ALU-55x20x1,3x2190",
        "RP_ALU_55x20x1,3x2190 ",
    ],
    "RP_ALU_65x20x1,4x2730": [
        "rp_alu_65x20x1,4x2730",
        "RP_ALU_65X20X1.4X2730",
        "RP-ALU-65x20x1,4x2730",
        " RP_ALU_65x20x1,4x2730",
    ],
    "RP_ALU_65x20x1,4x3270": [
        "rp_alu_65x20x1,4x3270",
        "RP_ALU_65X20X1.4X3270",
        "RP-ALU-65x20x1,4x3270",
        "RP_ALU_65x20x1,4x3270 ",
    ],
    "RG_ALU_27x27": [
        "rg_alu_27x27",
        "RG_ALU_27X27",
        "RG-ALU-27x27",
        " rg_alu_27x27 ",
    ],
    "FT_PP_BL_55x20": [
        "ft_pp_bl_55x20",
        "FT_PP_BL_55X20",
        "FT-PP-BL-55x20",
        "FT_PP_BL_55x20 ",
    ],
    "FT_PP_BL_65x20": [
        "ft_pp_bl_65x20",
        "FT_PP_BL_65X20",
        "FT-PP-BL-65x20",
        " FT_PP_BL_65x20",
    ],
}

DEFAULT_ID_COLS = {
    "Production_Report_ID",
    "Scrap_ID",
    "Downtime_ID",
    "Standard_Time_ID",
    "BOM_ID",
}


def introduce_typo(text: str, rng: random.Random) -> str:
    """Introduces a simple typo: adjacent character swap, character duplication,
    or single character removal.
    """
    if not isinstance(text, str) or len(text) < 4:
        return text

    choice = rng.choice(["swap", "dup", "drop"])
    idx = rng.randint(1, len(text) - 2)

    if choice == "swap":
        chars = list(text)
        chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
        return "".join(chars)
    elif choice == "dup":
        return text[:idx] + text[idx] + text[idx:]
    else:
        return text[:idx] + text[idx + 1 :]


def vary_casing_and_spaces(
    text: str,
    rng: random.Random,
    allow_chaotic_mixed: bool = False,
) -> str:
    """Adjusts letter casing and adds leading/trailing whitespace."""
    if not isinstance(text, str) or not text:
        return text

    modes = ["upper", "lower", "title"]
    if allow_chaotic_mixed:
        modes.append("mixed")

    mode = rng.choice(modes)
    if mode == "upper":
        res = text.upper()
    elif mode == "lower":
        res = text.lower()
    elif mode == "title":
        res = text.title()
    else:
        res = "".join(
            ch.upper() if i % 2 == 0 else ch.lower() for i, ch in enumerate(text)
        )

    leading = " " * rng.choice([0, 0, 0, 1])
    trailing = " " * rng.choice([0, 0, 0, 1])
    return f"{leading}{res}{trailing}"


def is_numeric_like(val: str) -> bool:
    """Checks whether a string represents an integer or decimal number."""
    cleaned = val.strip().replace(",", ".", 1)
    if cleaned.startswith("-"):
        cleaned = cleaned[1:]
    parts = cleaned.split(".")
    return len(parts) in (1, 2) and all(p.isdigit() for p in parts if p != "") and any(parts)


def is_date_like(val: str) -> bool:
    """Checks whether a trimmed string matches the YYYY-MM-DD date format."""
    s = val.strip()
    return len(s) == 10 and s[4] == "-" and s[7] == "-"


def inject_human_errors(
    input_path: str,
    output_path: str | None = None,
    error_rate: float = 0.02,
    dup_rate: float = 0.02,
    allow_random_typos: bool = False,
    skip_id_cols: bool = True,
    known_variants: dict[str, list[str]] | None = None,
    seed: int | None = 42,
) -> str:
    """Injects realistic, low-frequency human input errors into a CSV file
    and saves the resulting dataset to a new file.
    """
    rng = random.Random(seed)
    variants = KNOWN_VARIANTS if known_variants is None else known_variants

    clean_path = input_path.strip().strip('"').strip("'")
    if not os.path.exists(clean_path):
        raise FileNotFoundError(f"Input file not found: {clean_path}")

    # Auto-detect delimiter (; or ,) from the header line
    with open(clean_path, "r", encoding="utf-8-sig") as f:
        first_line = f.readline()
    sep = ";" if first_line.count(";") >= first_line.count(",") else ","

    df = pd.read_csv(clean_path, sep=sep, dtype=str, keep_default_na=False)
    original_count = len(df)
    all_cols = list(df.columns)

    # 1. Controlled errors across non-ID columns
    for row_idx in range(len(df)):
        for col in all_cols:
            if skip_id_cols and (col in DEFAULT_ID_COLS or col.endswith("_ID")):
                continue

            val = df.at[row_idx, col]
            if not val or rng.random() >= error_rate:
                continue

            # Use a predefined variant when available
            if val in variants and variants[val]:
                df.at[row_idx, col] = rng.choice(variants[val])
                continue

            # Numeric values: decimal comma instead of dot, or surrounding spaces
            if is_numeric_like(val):
                if "." in val and rng.random() < 0.6:
                    df.at[row_idx, col] = val.replace(".", ",", 1)
                else:
                    df.at[row_idx, col] = f" {val} "
                continue

            # YYYY-MM-DD dates: surrounding spaces or an extra trailing character
            if is_date_like(val):
                if rng.random() < 0.6:
                    df.at[row_idx, col] = f" {val} "
                else:
                    df.at[row_idx, col] = f"{val}{rng.choice(['0', '1', '2'])}"
                continue

            # Remaining text/code values
            if allow_random_typos and rng.random() < 0.35:
                df.at[row_idx, col] = vary_casing_and_spaces(
                    introduce_typo(val, rng), rng, allow_chaotic_mixed=False
                )
            else:
                df.at[row_idx, col] = vary_casing_and_spaces(
                    val, rng, allow_chaotic_mixed=False
                )

    # 2. Add a small share of duplicate rows (e.g., double report submission)
    dup_count = 0
    if len(df) > 2 and dup_rate > 0:
        dup_count = max(1, int(len(df) * dup_rate))
        dup_indices = rng.sample(range(len(df)), k=min(dup_count, len(df)))
        dups_df = df.iloc[dup_indices].copy()
        non_id_cols = [
            c for c in all_cols if not (skip_id_cols and (c in DEFAULT_ID_COLS or c.endswith("_ID")))
        ] or all_cols
        for i in dups_df.index:
            col = rng.choice(non_id_cols)
            if dups_df.at[i, col]:
                dups_df.at[i, col] = vary_casing_and_spaces(
                    dups_df.at[i, col], rng, allow_chaotic_mixed=False
                )
        df = pd.concat([df, dups_df], ignore_index=True)

    # 3. Append blank rows at the top and bottom of the file
    empty_row = {col: "" for col in all_cols}
    leading_count = rng.randint(1, 2)
    trailing_count = rng.randint(1, 2)
    leading_empties = pd.DataFrame([empty_row] * leading_count)
    trailing_empties = pd.DataFrame([empty_row] * trailing_count)

    messy_df = pd.concat([leading_empties, df, trailing_empties], ignore_index=True)

    if output_path is None:
        base, ext = os.path.splitext(clean_path)
        output_path = f"{base}_dirty{ext or '.csv'}"

    messy_df.to_csv(output_path, sep=sep, index=False)

    print(
        f"Original rows: {original_count} | Duplicates added: +{dup_count} | "
        f"Blank rows added: +{leading_count + trailing_count} | Total rows written: {len(messy_df)}"
    )
    return output_path


if __name__ == "__main__":
    user_path = input("Enter path to CSV file: ")
    out = inject_human_errors(user_path)
    print(f"Created dirty CSV file: {out}")