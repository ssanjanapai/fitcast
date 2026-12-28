"""Weather lookup through Open-Meteo (free, no API key).

forecast(location, date, start_hour, end_hour) returns a short plain-text summary
of the conditions over that window, in Fahrenheit and mph.
"""
from datetime import date as Date

import httpx2  # installed with the anthropic SDK; ships its own CA certificates

GEO = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST = "https://api.open-meteo.com/v1/forecast"

WMO = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast", 45: "fog", 48: "freezing fog",
       51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 56: "freezing drizzle", 57: "freezing drizzle",
       61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain", 67: "freezing rain",
       71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains", 80: "rain showers",
       81: "rain showers", 82: "violent rain showers", 85: "snow showers", 86: "heavy snow showers",
       95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with hail"}


def _get(url: str, params: dict) -> dict:
    r = httpx2.get(url, params=params, timeout=15)
    r.raise_for_status()
    return r.json()


# short forms people type after the comma, mapped to what the geocoder returns
ALIASES = {
    "ny": "new york", "nj": "new jersey", "ca": "california", "ma": "massachusetts", "il": "illinois",
    "tx": "texas", "fl": "florida", "pa": "pennsylvania", "ct": "connecticut", "dc": "district of columbia",
    "wa": "washington", "ga": "georgia", "co": "colorado", "la": "louisiana",
    "uk": "united kingdom", "england": "united kingdom", "scotland": "united kingdom", "britain": "united kingdom",
    "us": "united states", "usa": "united states", "uae": "united arab emirates", "korea": "south korea",
    "holland": "netherlands", "the netherlands": "netherlands",
}


def geocode(location: str) -> dict:
    """Resolve 'Brooklyn, NY', 'Paris, France', 'London, UK' or just 'Tokyo' to the best matching place."""
    name, *rest = [p.strip() for p in location.split(",") if p.strip()] or [""]
    if not name:
        raise ValueError("No place given.")
    hint = ALIASES.get(" ".join(rest).lower(), " ".join(rest).lower())
    results = _get(GEO, {"name": name, "count": 20, "language": "en"}).get("results") or []
    if not results:
        raise ValueError(f"Could not find a place called '{location}'.")
    def score(r):
        fields = " ".join(str(r.get(k, "")) for k in ("admin1", "admin2", "country", "country_code")).lower()
        return (bool(hint) and hint in fields, r.get("population") or 0)
    return max(results, key=score)


def forecast_data(location: str, date: str, start_hour: int, end_hour: int) -> dict:
    """Numbers for one place, day and time window. Temperatures in °F with °C copies; wind in mph and km/h."""
    place = geocode(location)
    day = Date.fromisoformat(date)
    data = _get(FORECAST, {
        "latitude": place["latitude"], "longitude": place["longitude"], "timezone": "auto",
        "temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "precipitation_unit": "inch",
        "start_date": day.isoformat(), "end_date": day.isoformat(),
        "hourly": "temperature_2m,apparent_temperature,precipitation_probability,precipitation,"
                  "weather_code,wind_speed_10m,uv_index,relative_humidity_2m",
        "daily": "sunrise,sunset,temperature_2m_max,temperature_2m_min",
    })
    h = data["hourly"]
    start_hour, end_hour = max(0, start_hour), min(23, max(start_hour, end_hour))
    idx = [i for i, t in enumerate(h["time"]) if start_hour <= int(t[11:13]) <= end_hour]
    pick = lambda k: [h[k][i] for i in idx if h[k][i] is not None]
    temp, feels, pop = pick("temperature_2m"), pick("apparent_temperature"), pick("precipitation_probability")
    rain, wind, uv, hum = pick("precipitation"), pick("wind_speed_10m"), pick("uv_index"), pick("relative_humidity_2m")
    codes = pick("weather_code")
    d = data["daily"]
    out = {
        "place": ", ".join(x for x in (place.get("name"), place.get("admin1"), place.get("country")) if x),
        "city": place.get("name"), "country": place.get("country", ""), "country_code": place.get("country_code", ""),
        "timezone": data.get("timezone", ""), "date": day.isoformat(), "start_hour": start_hour, "end_hour": end_hour,
        "conditions": list(dict.fromkeys(WMO.get(c, f"code {c}") for c in codes)),
        "weather_code": max(codes, default=0),  # the most severe code in the window
        "temp_min": round(min(temp)), "temp_max": round(max(temp)),
        "feels_min": round(min(feels)), "feels_max": round(max(feels)),
        "day_min": round(d["temperature_2m_min"][0]), "day_max": round(d["temperature_2m_max"][0]),
        "precip_chance": max(pop, default=0), "precip_in": round(sum(rain), 2),
        "wind_max": round(max(wind, default=0)), "humidity_min": min(hum, default=0),
        "humidity_max": max(hum, default=0), "uv_max": round(max(uv, default=0)),
        "sunrise": d["sunrise"][0][11:], "sunset": d["sunset"][0][11:],
    }
    c = lambda f: round((f - 32) * 5 / 9)
    for k in ("temp_min", "temp_max", "feels_min", "feels_max", "day_min", "day_max"):
        out[k + "_c"] = c(out[k])
    out["wind_max_kmh"] = round(out["wind_max"] * 1.609)
    return out


def describe(w: dict) -> str:
    day = Date.fromisoformat(w["date"])
    return (
        f"{w['place']} on {day:%A %B %d}, {w['start_hour']:02d}:00-{w['end_hour']:02d}:00 local time\n"
        f"- conditions: {', '.join(w['conditions'])}\n"
        f"- temperature: {w['temp_min']}-{w['temp_max']}°F / {w['temp_min_c']}-{w['temp_max_c']}°C "
        f"(feels like {w['feels_min']}-{w['feels_max']}°F / {w['feels_min_c']}-{w['feels_max_c']}°C); "
        f"day range {w['day_min']}-{w['day_max']}°F / {w['day_min_c']}-{w['day_max_c']}°C\n"
        f"- chance of precipitation: up to {w['precip_chance']}%, total {w['precip_in']:.2f} in\n"
        f"- wind: up to {w['wind_max']} mph ({w['wind_max_kmh']} km/h); humidity {w['humidity_min']}-{w['humidity_max']}%; "
        f"max UV index {w['uv_max']}\n"
        f"- sunrise {w['sunrise']}, sunset {w['sunset']}"
    )


def forecast(location: str, date: str, start_hour: int, end_hour: int) -> str:
    return describe(forecast_data(location, date, start_hour, end_hour))


if __name__ == "__main__":
    import sys
    print(forecast(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
