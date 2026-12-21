"""
Vueltas (laps) de cada actividad de carrera -> base de datos `Vueltas` de Notion.

Una fila por vuelta. Clave única: Activity Id + Nº vuelta (nunca se duplica).
Campos de Garmin comprobados con get_activity_splits()["lapDTOs"] (garminconnect 0.3.2).
"""
import os
import time
from datetime import datetime, timezone

from common import MADRID_TZ, format_pace_ms, get_data_source_id, query_all

DEPORTE_PAGE_ID = os.getenv("NOTION_DEPORTE_PAGE_ID", "251bb6e94ddc8051bd2bf3887cbf481e")
ACTIVIDADES_DS_ID = os.getenv("NOTION_DS_ACTIVIDADES", "251bb6e9-4ddc-81e5-9a4c-000b38da493d")

# typeKey de Garmin que cuentan como carrera (calle, cinta, pista y trail)
RUN_TYPE_KEYS = {"running", "treadmill_running", "indoor_running", "track_running", "trail_running"}
TREADMILL_TYPE_KEYS = {"treadmill_running", "indoor_running"}

# Pausa entre llamadas a Garmin (librería no oficial: puede bloquear)
GARMIN_PAUSE = 1.5

INTENSITY_OPTIONS = ["WARMUP", "INTERVAL", "RECOVERY", "COOLDOWN", "ACTIVE", "REST", "OTHER"]

LAPS_SCHEMA = {
    "Vuelta": {"title": {}},
    "Activity Id": {"number": {}},
    "Fecha": {"date": {}},
    "Nº vuelta": {"number": {}},
    "Tipo paso": {"select": {"options": [{"name": n} for n in INTENSITY_OPTIONS]}},
    "Distancia (m)": {"number": {}},
    "Duración (s)": {"number": {}},
    "Ritmo": {"rich_text": {}},
    "GAP": {"rich_text": {}},
    "FC media": {"number": {}},
    "FC máx": {"number": {}},
    "Potencia media": {"number": {}},
    "Potencia máx": {"number": {}},
    "Potencia normalizada": {"number": {}},
    "Cadencia": {"number": {}},
    "Desnivel + (m)": {"number": {}},
    "Desnivel − (m)": {"number": {}},
    "Cinta": {"checkbox": {}},
}


def is_run(activity):
    return (activity.get("activityType") or {}).get("typeKey") in RUN_TYPE_KEYS


def create_laps_database(client):
    """Crea `Vueltas` dentro de Deporte, con la relación (unidireccional) a Actividades."""
    schema = dict(LAPS_SCHEMA)
    schema["Actividad"] = {"relation": {"data_source_id": ACTIVIDADES_DS_ID, "single_property": {}}}
    db = client.databases.create(
        parent={"type": "page_id", "page_id": DEPORTE_PAGE_ID},
        title=[{"type": "text", "text": {"content": "Vueltas"}}],
        initial_data_source={"properties": schema},
    )
    return db


def _num(value, ndigits=0, zero_is_empty=False):
    if value is None or (zero_is_empty and not value):
        return None
    return round(value, ndigits) if ndigits else round(value)


def _text(value):
    return {"rich_text": [{"text": {"content": value}}] if value else []}


def lap_start_madrid(lap):
    """startTimeGMT de la vuelta ('2026-12-19T09:38:18.0', UTC) -> datetime en hora de Madrid."""
    raw = lap["startTimeGMT"].split(".")[0]
    return datetime.strptime(raw, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).astimezone(MADRID_TZ)


def lap_properties(activity, lap, activity_page_id=None):
    """Propiedades de Notion de una vuelta. Sin dato -> vacío (nunca 0)."""
    activity_id = round(activity["activityId"])
    n = int(lap["lapIndex"])
    start = lap_start_madrid(lap)
    name = activity.get("activityName") or "Actividad"
    props = {
        "Vuelta": {"title": [{"text": {"content": f"{start.date().isoformat()} · {name} · V{n:02d}"}}]},
        "Activity Id": {"number": activity_id},
        "Fecha": {"date": {"start": start.isoformat()}},
        "Nº vuelta": {"number": n},
        "Tipo paso": {"select": {"name": lap["intensityType"]} if lap.get("intensityType") else None},
        "Distancia (m)": {"number": _num(lap.get("distance"), 1)},
        # duration = tiempo de cronómetro de la vuelta (movingDuration descuenta paradas)
        "Duración (s)": {"number": _num(lap.get("duration"), 1)},
        "Ritmo": _text(format_pace_ms(lap.get("averageSpeed"))),
        "GAP": _text(format_pace_ms(lap.get("avgGradeAdjustedSpeed"))),
        "FC media": {"number": _num(lap.get("averageHR"), zero_is_empty=True)},
        "FC máx": {"number": _num(lap.get("maxHR"), zero_is_empty=True)},
        "Potencia media": {"number": _num(lap.get("averagePower"), zero_is_empty=True)},
        "Potencia máx": {"number": _num(lap.get("maxPower"), zero_is_empty=True)},
        "Potencia normalizada": {"number": _num(lap.get("normalizedPower"), zero_is_empty=True)},
        "Cadencia": {"number": _num(lap.get("averageRunCadence"), zero_is_empty=True)},
        "Desnivel + (m)": {"number": _num(lap.get("elevationGain"))},
        "Desnivel − (m)": {"number": _num(lap.get("elevationLoss"))},
        "Cinta": {"checkbox": (activity.get("activityType") or {}).get("typeKey") in TREADMILL_TYPE_KEYS},
    }
    if activity_page_id and activity_page_id != "dry-run":
        props["Actividad"] = {"relation": [{"id": activity_page_id}]}
    return props


def existing_laps(client, laps_db_id, activity_id):
    """{Nº vuelta: página} de las vueltas ya guardadas de una actividad."""
    rows = query_all(
        client, get_data_source_id(client, laps_db_id),
        filter={"property": "Activity Id", "number": {"equals": round(activity_id)}},
    )
    return {int(r["properties"]["Nº vuelta"]["number"]): r
            for r in rows if (r["properties"].get("Nº vuelta") or {}).get("number") is not None}


def sync_activity_laps(garmin, client, laps_db_id, activity, activity_page_id=None, force=False):
    """
    Guarda las vueltas de una actividad de carrera. Devuelve (creadas, actualizadas, omitidas).
    Sin force, si la actividad ya tiene vueltas en Notion no se llama a Garmin (las vueltas
    de una actividad ya subida no cambian); --force las reescribe.
    """
    if not is_run(activity):
        return 0, 0, 0
    activity_id = activity["activityId"]
    existing = existing_laps(client, laps_db_id, activity_id)
    if existing and not force:
        return 0, 0, len(existing)

    time.sleep(GARMIN_PAUSE)
    laps = garmin.get_activity_splits(str(activity_id)).get("lapDTOs") or []
    created = updated = 0
    for lap in laps:
        props = lap_properties(activity, lap, activity_page_id)
        page = existing.get(int(lap["lapIndex"]))
        if page:
            client.pages.update(page_id=page["id"], properties=props)
            updated += 1
        else:
            client.pages.create(parent={"database_id": laps_db_id}, properties=props)
            created += 1
    return created, updated, 0
