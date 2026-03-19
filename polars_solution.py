import polars as pl

DATASET_PATH = "dataset.csv"


def load_and_clean_data(path: str = DATASET_PATH) -> pl.DataFrame:
    """Load the solar dataset and clean the most obvious data quality issues."""
    df = pl.read_csv(path)

    # ----------------------------
    # 1) Standardize text columns
    # ----------------------------
    text_cols = ["team", "panel_id", "room", "weather", "operator", "notes"]
    df = df.with_columns(
        [pl.col(col).cast(pl.String).str.strip_chars() for col in text_cols]
    )

    df = df.with_columns(
        pl.col("panel_id").str.replace_all("_", "-").alias("panel_id"),
        pl.when(pl.col("room") == "lab-1").then(pl.lit("Lab-1")).otherwise(pl.col("room")).alias("room"),
        (
            pl.when(pl.col("weather") == "suny").then(pl.lit("sunny"))
            .when(pl.col("weather") == "indoor lamp").then(pl.lit("indoor-lamp"))
            .otherwise(pl.col("weather"))
            .alias("weather")
        ),
    )

    # ----------------------------
    # 2) Convert data types
    # ----------------------------
    df = df.with_columns(
        pl.col("lamp_distance_cm")
        .str.replace_all("cm", "")
        .str.strip_chars()
        .cast(pl.Float64, strict=False),
        pl.col("light_intensity_lux").cast(pl.Float64, strict=False),
        pl.col("temperature_c").cast(pl.Float64, strict=False),
        pl.col("voltage_v").cast(pl.Float64, strict=False),
        pl.col("current_a").cast(pl.Float64, strict=False),
        pl.col("power_w").cast(pl.Float64, strict=False),
        pl.col("timestamp").str.strptime(pl.Datetime, strict=False),
        pl.col("angle_deg").cast(pl.Float64, strict=False),
    )

    # ----------------------------
    # 3) Mark impossible values as null
    # ----------------------------
    df = df.with_columns(
        pl.when(pl.col("lamp_distance_cm") < 0).then(None).otherwise(pl.col("lamp_distance_cm")).alias("lamp_distance_cm"),
        pl.when(pl.col("angle_deg").is_between(0, 90, closed="both")).then(pl.col("angle_deg")).otherwise(None).alias("angle_deg"),
        pl.when(pl.col("light_intensity_lux").is_between(0, 120_000, closed="both")).then(pl.col("light_intensity_lux")).otherwise(None).alias("light_intensity_lux"),
        pl.when(pl.col("temperature_c").is_between(0, 60, closed="both")).then(pl.col("temperature_c")).otherwise(None).alias("temperature_c"),
        pl.when(pl.col("voltage_v").is_between(0, 10, closed="both")).then(pl.col("voltage_v")).otherwise(None).alias("voltage_v"),
        pl.when(pl.col("current_a").is_between(0, 2, closed="both")).then(pl.col("current_a")).otherwise(None).alias("current_a"),
        pl.when(pl.col("power_w").is_between(0, 10, closed="both")).then(pl.col("power_w")).otherwise(None).alias("power_w"),
    )

    # ----------------------------
    # 4) Fill missing categoricals with simple logical rules
    # ----------------------------
    df = df.with_columns(
        pl.when(pl.col("weather").is_null() & pl.col("room").str.starts_with("Lab"))
        .then(pl.lit("indoor-lamp"))
        .when(pl.col("weather").is_null() & (pl.col("room") == "Roof"))
        .then(pl.lit("outdoor-unknown"))
        .otherwise(pl.col("weather"))
        .alias("weather"),
        pl.when(pl.col("room").is_null() & (pl.col("weather") == "indoor-lamp"))
        .then(pl.lit("Lab-unknown"))
        .otherwise(pl.col("room"))
        .alias("room"),
    )

    # ----------------------------
    # 5) Remove exact duplicate rows
    # ----------------------------
    df = df.unique(maintain_order=True)

    # ----------------------------
    # 6) Fill numeric nulls with median inside (room, weather), then global median
    # ----------------------------
    numeric_cols = [
        "lamp_distance_cm",
        "angle_deg",
        "light_intensity_lux",
        "temperature_c",
        "voltage_v",
        "current_a",
        "power_w",
    ]

    for col in numeric_cols:
        df = df.with_columns(
            pl.col(col)
            .fill_null(pl.col(col).median().over(["room", "weather"]))
            .fill_null(pl.col(col).median())
            .alias(col)
        )

    for col in ["room", "weather", "operator", "notes"]:
        df = df.with_columns(pl.col(col).fill_null("unknown").alias(col))

    # ----------------------------
    # 7) Derived columns
    # ----------------------------
    df = df.with_columns(
        (pl.col("voltage_v") * pl.col("current_a")).alias("power_calc"),
        (pl.col("power_w") - (pl.col("voltage_v") * pl.col("current_a"))).abs().alias("power_abs_diff"),
        (pl.col("power_w") / (pl.col("light_intensity_lux") / 1000)).alias("efficiency_per_klux"),
    )

    return df


def run_analysis(df: pl.DataFrame) -> None:
    print("=== HEAD ===")
    print(df.head(), end="\n\n")

    print("=== SHAPE ===")
    print(df.shape, end="\n\n")

    print("=== SCHEMA ===")
    print(df.schema, end="\n\n")

    print("=== TASK 3: power_calc vs power_w ===")
    print(
        df.select(
            pl.col("power_w").mean().alias("mean_power_w"),
            pl.col("power_calc").mean().alias("mean_power_calc"),
            pl.col("power_abs_diff").mean().alias("avg_abs_diff"),
        ),
        end="\n\n",
    )

    print("=== TASK 4: effect of angle ===")
    print(
        df.group_by("angle_deg")
        .agg(pl.col("power_w").mean().alias("avg_power_w"))
        .sort("angle_deg"),
        end="\n\n",
    )

    print("=== TASK 5: light intensity vs power ===")
    print(df.select(pl.corr("light_intensity_lux", "power_w").alias("corr_lux_power")), end="\n\n")

    print("=== TASK 6: environment comparison ===")
    print(
        df.group_by("weather")
        .agg(pl.col("power_w").mean().alias("avg_power_w"))
        .sort("avg_power_w", descending=True),
        end="\n\n",
    )

    print("=== TASK 7: best conditions ===")
    print(
        df.sort("power_w", descending=True)
        .select(["panel_id", "angle_deg", "room", "weather", "light_intensity_lux", "power_w", "power_calc"])
        .head(5),
        end="\n\n",
    )

    print("=== TASK 8: anomalies ===")
    print("Highest power rows:")
    print(
        df.sort("power_w", descending=True)
        .select(["measurement_id", "panel_id", "power_w", "power_calc", "light_intensity_lux", "weather"])
        .head(10),
        end="\n\n",
    )

    print("Highest lux rows:")
    print(
        df.sort("light_intensity_lux", descending=True)
        .select(["measurement_id", "panel_id", "light_intensity_lux", "power_w", "weather"])
        .head(10),
        end="\n\n",
    )

    print("=== TASK 9: own analysis ===")
    print(
        df.group_by("panel_id")
        .agg(
            pl.col("power_w").mean().alias("avg_power"),
            pl.col("efficiency_per_klux").mean().alias("avg_efficiency_per_klux"),
            pl.len().alias("count"),
        )
        .sort("avg_efficiency_per_klux", descending=True)
    )


if __name__ == "__main__":
    cleaned_df = load_and_clean_data()
    run_analysis(cleaned_df)
