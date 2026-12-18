"""Scheduling, hydration math, and forecast helpers."""

from typing import Optional


def predict_rise_time(hydration_pct: float, temp_c: float, inoculation_pct: float) -> float:
    """Predict rise time in hours.

    Simple heuristics appropriate for sourdough: warmer temps and higher
    inoculation speed up rises; lower temps slow them. Not a substitute for
    observation — bakers should track actual results in crumb notes.
    """
    if temp_c <= 0:
        raise ValueError("Temperature must be above 0 C")
    # Base time in hours at 25 C with 20% inoculation and 65% hydration
    base_hours = 8.0
    temp_factor = 25.0 / max(temp_c, 5.0)
    inoc_factor = 20.0 / max(inoculation_pct, 1.0)
    hyd_factor = 1.0 + (hydration_pct - 65.0) / 200.0
    hours = base_hours * temp_factor * inoc_factor * hyd_factor
    return round(hours, 1)


def suggest_temperature_for_window(target_hours: float,
                                   hydration_pct: float,
                                   inoculation_pct: float) -> float:
    """Suggest fermentation temp (C) to hit a target rise time window."""
    # Invert predict_rise_time: temp = 25 / (target/base * inoc * hyd)
    base_hours = 8.0
    inoc_factor = 20.0 / max(inoculation_pct, 1.0)
    hyd_factor = 1.0 + (hydration_pct - 65.0) / 200.0
    temp = 25.0 / ((target_hours / base_hours) * inoc_factor * hyd_factor)
    return round(max(min(temp, 32.0), 4.0), 1)


def adjust_hydration(current_water_g: float, current_flour_g: float,
                     target_hydration_pct: float) -> dict:
    """Compute how much water to add/remove to hit target hydration.

    Returns dict with delta_water_g, new_water_g, resulting_hydration_pct.
    """
    if current_flour_g <= 0:
        raise ValueError("Flour weight must be positive")
    target_water = (target_hydration_pct / 100.0) * current_flour_g
    delta = target_water - current_water_g
    new_water = round(target_water, 1)
    return {
        "current_flour_g": current_flour_g,
        "current_water_g": current_water_g,
        "current_hydration_pct": round((current_water_g / current_flour_g) * 100, 1),
        "target_hydration_pct": target_hydration_pct,
        "delta_water_g": round(delta, 1),
        "new_water_g": new_water,
        "new_hydration_pct": round((new_water / current_flour_g) * 100, 1),
    }


def scale_recipe(flour_g: float, water_pct: float, salt_pct: float,
                 starter_pct: float) -> dict:
    """Scale ingredient weights for a given flour weight at given baker's percentages."""
    scale = flour_g / 100.0
    return {
        "flour_g": round(flour_g, 1),
        "water_g": round(water_pct * scale, 1),
        "salt_g": round(salt_pct * scale, 1),
        "starter_g": round(starter_pct * scale, 1),
    }


def schedule_forecast(mix_time: str, bulk_hours: float,
                      proof_hours: float) -> dict:
    """Compute forecast timestamps for a bake schedule.

    mix_time: ISO 8601 string
    Returns timestamps for mix end, bulk end, proof end, bake ready.
    """
    from datetime import datetime, timedelta

    start = datetime.fromisoformat(mix_time.replace("Z", "+00:00"))
    bulk_end = start + timedelta(hours=bulk_hours)
    proof_end = bulk_end + timedelta(hours=proof_hours)
    bake_ready = proof_end + timedelta(minutes=30)
    return {
        "mix_start": start.isoformat(),
        "bulk_end": bulk_end.isoformat(),
        "proof_end": proof_end.isoformat(),
        "bake_ready": bake_ready.isoformat(),
    }