import pandas as pd
import numpy as np

DATASET_PATH = "dataset.csv"


def load_and_clean_data(path: str = DATASET_PATH) -> pd.DataFrame:
    """Load the solar dataset and clean the most obvious data quality issues."""
    df = pd.read_csv(path)

    # ----------------------------
    # 1) Standardize text columns
    # ----------------------------
    text_cols = ["team", "panel_id", "room", "weather", "operator", "notes"]
    for col in text_cols:
        df[col] = df[col].astype("string").str.strip()

    df["panel_id"] = df["panel_id"].str.replace("_", "-", regex=False)

    df["room"] = df["room"].replace({
        "lab-1": "Lab-1",
    })

    df["weather"] = df["weather"].replace({
        "suny": "sunny",
        "indoor lamp": "indoor-lamp",
    })

    # ----------------------------
    # 2) Convert data types
    # ----------------------------
    df["lamp_distance_cm"] = pd.to_numeric(
        df["lamp_distance_cm"].str.replace("cm", "", regex=False).str.strip(),
        errors="coerce",
    )

    numeric_cols = [
        "light_intensity_lux",
        "temperature_c",
        "voltage_v",
        "current_a",
        "power_w",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    # ----------------------------
    # 3) Mark impossible values as missing
    # ----------------------------
    df.loc[df["lamp_distance_cm"] < 0, "lamp_distance_cm"] = np.nan
    df.loc[~df["angle_deg"].between(0, 90), "angle_deg"] = np.nan
    df.loc[~df["light_intensity_lux"].between(0, 120_000), "light_intensity_lux"] = np.nan
    df.loc[~df["temperature_c"].between(0, 60), "temperature_c"] = np.nan
    df.loc[~df["voltage_v"].between(0, 10), "voltage_v"] = np.nan
    df.loc[~df["current_a"].between(0, 2), "current_a"] = np.nan
    df.loc[~df["power_w"].between(0, 10), "power_w"] = np.nan

    # ----------------------------
    # 4) Fill missing categoricals with simple logical rules
    # ----------------------------
    df.loc[df["weather"].isna() & df["room"].str.startswith("Lab", na=False), "weather"] = "indoor-lamp"
    df.loc[df["weather"].isna() & (df["room"] == "Roof"), "weather"] = "outdoor-unknown"
    df.loc[df["room"].isna() & (df["weather"] == "indoor-lamp"), "room"] = "Lab-unknown"

    # ----------------------------
    # 5) Remove exact duplicate rows
    # ----------------------------
    df = df.drop_duplicates().copy()

    # ----------------------------
    # 6) Fill missing numeric values with median
    #    First inside (room, weather), then global median
    # ----------------------------
    numeric_to_fill = [
        "lamp_distance_cm",
        "angle_deg",
        "light_intensity_lux",
        "temperature_c",
        "voltage_v",
        "current_a",
        "power_w",
    ]
    for col in numeric_to_fill:
        df[col] = df.groupby(["room", "weather"])[col].transform(lambda s: s.fillna(s.median()))
        df[col] = df[col].fillna(df[col].median())

    for col in ["room", "weather", "operator", "notes"]:
        df[col] = df[col].fillna("unknown")

    # ----------------------------
    # 7) Derived columns
    # ----------------------------
    df["power_calc"] = df["voltage_v"] * df["current_a"]
    df["power_abs_diff"] = (df["power_w"] - df["power_calc"]).abs()
    df["efficiency_per_klux"] = df["power_w"] / (df["light_intensity_lux"] / 1000)

    return df


def run_analysis(df: pd.DataFrame) -> None:
    print("=== HEAD ===")
    print(df.head(), end="\n\n")

    print("=== INFO ===")
    print(df.info(), end="\n\n")

    print("=== SHAPE ===")
    print(f"Rows: {df.shape[0]}")
    print(f"Columns: {df.shape[1]}", end="\n\n")

    print("=== TASK 3: power_calc vs power_w ===")
    print(df[["power_w", "power_calc", "power_abs_diff"]].describe(), end="\n\n")

    print("Average absolute difference:", round(df["power_abs_diff"].mean(), 4), end="\n\n")

    print("=== TASK 4: effect of angle ===")
    angle_summary = (
        df.groupby("angle_deg", as_index=False)["power_w"]
        .mean()
        .sort_values("angle_deg")
    )
    print(angle_summary, end="\n\n")

    print("=== TASK 5: light intensity vs power ===")
    corr = df["light_intensity_lux"].corr(df["power_w"])
    print(f"Correlation(light_intensity_lux, power_w): {corr:.4f}", end="\n\n")

    print("=== TASK 6: environment comparison ===")
    weather_summary = (
        df.groupby("weather", as_index=False)["power_w"]
        .mean()
        .sort_values("power_w", ascending=False)
    )
    print(weather_summary, end="\n\n")

    print("=== TASK 7: best conditions ===")
    print(
        df.sort_values("power_w", ascending=False)[
            ["panel_id", "angle_deg", "room", "weather", "light_intensity_lux", "power_w", "power_calc"]
        ].head(5),
        end="\n\n",
    )

    print("=== TASK 8: anomalies ===")
    print("Highest power rows:")
    print(
        df.sort_values("power_w", ascending=False)[
            ["measurement_id", "panel_id", "power_w", "power_calc", "light_intensity_lux", "weather"]
        ].head(10),
        end="\n\n",
    )

    print("Highest lux rows:")
    print(
        df.sort_values("light_intensity_lux", ascending=False)[
            ["measurement_id", "panel_id", "light_intensity_lux", "power_w", "weather"]
        ].head(10),
        end="\n\n",
    )

    print("=== TASK 9: own analysis ===")
    panel_efficiency = (
        df.groupby("panel_id")
        .agg(
            avg_power=("power_w", "mean"),
            avg_efficiency_per_klux=("efficiency_per_klux", "mean"),
            count=("panel_id", "size"),
        )
        .sort_values("avg_efficiency_per_klux", ascending=False)
    )
    print(panel_efficiency)


if __name__ == "__main__":
    cleaned_df = load_and_clean_data()
    run_analysis(cleaned_df)
