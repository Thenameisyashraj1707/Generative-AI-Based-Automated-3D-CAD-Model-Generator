import json
import re
from pathlib import Path
from datetime import datetime

import pandas as pd
import cadquery as cq

# Optional Ollama (fallback parsing works without it)
import ollama

from model.bonnet import build_bonnet_api_style
from model.flange import build_flange
from model.spool import build_spool


DATA_PATH = Path("data/api6a.csv")
OUT_DIR = Path(".")


# -------------------- FALLBACK PARSERS --------------------

def _fraction_to_decimal(text: str):
    """
    Converts:
      '3-1/16', '3 1/16' -> decimal inches
      '3.0625' -> decimal inches
    """
    t = text.lower().replace('"', "").strip()

    m = re.search(r"\b(\d+)\s*[- ]\s*(\d+)\s*/\s*(\d+)\b", t)
    if m:
        whole = int(m.group(1))
        num = int(m.group(2))
        den = int(m.group(3))
        if den == 0:
            return None
        return whole + (num / den)

    m2 = re.search(r"\b(\d+\.\d+)\b", t)
    if m2:
        return float(m2.group(1))

    return None


def _parse_pressure(text: str):
    """
    Converts:
      '10k' -> 10000
      '10,000' -> 10000
      '10000' -> 10000
    """
    t = text.lower().replace(",", " ")

    mk = re.search(r"\b(\d+)\s*k\b", t)
    if mk:
        return int(mk.group(1)) * 1000

    mn = re.search(r"\b(\d{4,6})\b", t)
    if mn:
        return int(mn.group(1))

    return None


def normalize_to_sixteenth(size_inch: float) -> float:
    """Snap to nearest 1/16 inch to avoid float mismatch."""
    return round(size_inch * 16) / 16.0


def parse_part(text: str) -> str:
    """
    Detect part type from prompt.
    Default: bonnet
    """
    t = text.lower()
    if "flange" in t:
        return "flange"
    if "spool" in t:
        return "spool"
    if "bonnet" in t:
        return "bonnet"
    return "bonnet"


# -------------------- PARSER (OLLAMA + FALLBACK) --------------------

def extract_request(user_text: str) -> tuple[str, float, int]:
    """
    Returns: (part, size_inch, pressure_psi)
    """
    part = parse_part(user_text)

    system_prompt = (
        "Return ONLY valid JSON, nothing else.\n"
        "Schema:\n"
        "{\n"
        '  \"size_inch\": number,\n'
        '  \"pressure_psi\": integer\n'
        "}\n"
        "Rules:\n"
        "- Convert 3-1/16 to 3.0625.\n"
        "- Convert 2-1/16 to 2.0625.\n"
        "- Convert 10k or 10,000 to 10000.\n"
        "- Do not add extra keys.\n"
    )

    user_prompt = f"Text: {user_text}\nReturn JSON now."

    # Try Ollama first, else fallback to regex parsing
    try:
        resp = ollama.chat(
            model="llama3",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={"temperature": 0},
        )

        content = resp["message"]["content"].strip()

        # Extract JSON safely even if model adds extra text
        m = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if not m:
            raise ValueError("LLM did not return JSON.")

        data = json.loads(m.group(0))
        size = float(data["size_inch"])
        pressure = int(data["pressure_psi"])

    except Exception:
        size = _fraction_to_decimal(user_text)
        pressure = _parse_pressure(user_text)

        if size is None or pressure is None:
            raise ValueError(
                "Could not parse input.\n"
                "Try: Generate API 6A bonnet 3-1/16 10k PSI\n"
                "Try: Generate API 6A flange 3.0625 10000\n"
                "Try: Generate API 6A spool 3-1/16 10k\n"
            )

    size = normalize_to_sixteenth(size)
    return part, size, pressure


# -------------------- DATASET --------------------

def list_supported():
    df = pd.read_csv(DATA_PATH)
    df["size"] = df["size"].astype(float)
    df["pressure"] = df["pressure"].astype(int)
    df["part"] = df["part"].astype(str)
    return df[["part", "size", "pressure"]].drop_duplicates().sort_values(["part", "pressure", "size"])


def load_dimensions(part: str, size_inch: float, pressure_psi: int) -> dict:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing dataset: {DATA_PATH.resolve()}")

    df = pd.read_csv(DATA_PATH)
    df["size"] = df["size"].astype(float)
    df["pressure"] = df["pressure"].astype(int)
    df["part"] = df["part"].astype(str)

    match = df[(df["part"] == part) & (df["pressure"] == pressure_psi) & (df["size"] == size_inch)]
    if match.empty:
        available = list_supported()
        raise ValueError(
            f"No CSV match for part={part}, size={size_inch}, pressure={pressure_psi}.\n\n"
            f"Available combos:\n{available.to_string(index=False)}"
        )

    row = match.iloc[0]

    def g(col, default=0.0):
        return float(row[col]) if col in row and pd.notna(row[col]) else float(default)

    # NOTE: We may load extra keys (like spool_length),
    # but we will filter before passing to specific builders.
    dims = {
        "body_od": g("body_od"),
        "body_height": g("body_height"),
        "bore": g("bore"),
        "flange_od": g("flange_od"),
        "flange_thk": g("flange_thk"),
        "hub_od": g("hub_od"),
        "hub_height": g("hub_height"),
        "bolt_circle_dia": g("bolt_circle_dia"),
        "bolt_hole_dia": g("bolt_hole_dia"),
        "bolt_count": int(row["bolt_count"]) if "bolt_count" in row and pd.notna(row["bolt_count"]) else 0,
        "fillet_r": g("fillet_r", 0.0),
        "counterbore_dia": g("counterbore_dia", 0.0),
        "counterbore_depth": g("counterbore_depth", 0.0),
        "seal_groove_dia": g("seal_groove_dia", 0.0),
        "seal_groove_width": g("seal_groove_width", 0.0),
        "seal_groove_depth": g("seal_groove_depth", 0.0),
        "spool_length": g("spool_length", 0.0),
    }

    return dims


# -------------------- EXPORT --------------------

def export_step(model: cq.Workplane, out_path: Path) -> Path:
    out_path = out_path.resolve()
    cq.exporters.export(model, str(out_path))
    return out_path


def unique_step_name(part: str, size_inch: float, pressure_psi: int) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    size_txt = str(size_inch).replace(".", "_")
    return f"{part}_{size_txt}_{pressure_psi}_{ts}.step"


# -------------------- GENERATOR --------------------

def generate_from_prompt(prompt: str) -> str:
    part, size_inch, pressure_psi = extract_request(prompt)
    dims = load_dimensions(part, size_inch, pressure_psi)

    if part == "bonnet":
        # ✅ Filter ONLY bonnet keys to avoid unexpected keyword errors
        bonnet_keys = [
            "body_od",
            "body_height",
            "bore",
            "flange_od",
            "flange_thk",
            "hub_od",
            "hub_height",
            "bolt_circle_dia",
            "bolt_hole_dia",
            "bolt_count",
            "fillet_r",
            "counterbore_dia",
            "counterbore_depth",
            "seal_groove_dia",
            "seal_groove_width",
            "seal_groove_depth",
        ]
        bonnet_dims = {k: dims[k] for k in bonnet_keys if k in dims}
        model = build_bonnet_api_style(**bonnet_dims)

    elif part == "flange":
        model = build_flange(
            flange_od=dims["flange_od"],
            flange_thk=dims["flange_thk"],
            bore=dims["bore"],
            bolt_circle_dia=dims["bolt_circle_dia"],
            bolt_hole_dia=dims["bolt_hole_dia"],
            bolt_count=dims["bolt_count"],
            fillet_r=dims["fillet_r"],
        )

    elif part == "spool":
        model = build_spool(
            flange_od=dims["flange_od"],
            flange_thk=dims["flange_thk"],
            bore=dims["bore"],
            bolt_circle_dia=dims["bolt_circle_dia"],
            bolt_hole_dia=dims["bolt_hole_dia"],
            bolt_count=dims["bolt_count"],
            spool_length=dims["spool_length"],
            fillet_r=dims["fillet_r"],
        )
    else:
        raise ValueError(f"Unknown part type: {part}")

    out_name = unique_step_name(part, size_inch, pressure_psi)
    out_path = export_step(model, OUT_DIR / out_name)
    return str(out_path)


# -------------------- CLI --------------------

def main():
    prompt = input("Enter prompt (bonnet / flange / spool): ").strip()
    out = generate_from_prompt(prompt)
    print(f"✅ STEP created: {out}")


if __name__ == "__main__":
    main()
