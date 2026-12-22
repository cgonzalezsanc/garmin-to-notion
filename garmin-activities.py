from datetime import datetime, timezone
import laps
from common import (get_garmin, get_notion, get_data_source_id, ensure_properties, format_pace_ms,
                    name_prefix, session_prefix)
import pytz
import os

# Your local time zone, replace with the appropriate one if needed
local_tz = pytz.timezone('Europe/Madrid')
# Límite de actividades
act_limit = 10

ACTIVITY_ICONS = {
    "Barre": "https://img.icons8.com/?size=100&id=66924&format=png&color=000000",
    "Breathwork": "https://img.icons8.com/?size=100&id=9798&format=png&color=000000",
    "Cardio": "https://img.icons8.com/?size=100&id=71221&format=png&color=000000",
    "Cycling": "https://img.icons8.com/?size=100&id=47443&format=png&color=000000",
    "Hiking": "https://img.icons8.com/?size=100&id=9844&format=png&color=000000",
    "Indoor Cardio": "https://img.icons8.com/?size=100&id=62779&format=png&color=000000",
    "Indoor Cycling": "https://img.icons8.com/?size=100&id=47443&format=png&color=000000",
    "Indoor Rowing": "https://img.icons8.com/?size=100&id=71098&format=png&color=000000",
    "Pilates": "https://img.icons8.com/?size=100&id=9774&format=png&color=000000",
    "Meditation": "https://img.icons8.com/?size=100&id=9798&format=png&color=000000",
    "Rowing": "https://img.icons8.com/?size=100&id=71491&format=png&color=000000",
    "Running": "https://img.icons8.com/?size=100&id=k1l1XFkME39t&format=png&color=000000",
    "Strength Training": "https://img.icons8.com/?size=100&id=107640&format=png&color=000000",
    "Stretching": "https://img.icons8.com/?size=100&id=djfOcRn1m_kh&format=png&color=000000",
    "Swimming": "https://img.icons8.com/?size=100&id=9777&format=png&color=000000",
    "Treadmill Running": "https://img.icons8.com/?size=100&id=9794&format=png&color=000000",
    "Walking": "https://img.icons8.com/?size=100&id=9807&format=png&color=000000",
    "Yoga": "https://img.icons8.com/?size=100&id=9783&format=png&color=000000",
    # Add more mappings as needed
}

# Renombrado de EXERCISE_ICONS a MUSCLE_ICON
MUSCLE_ICON = {
    "Pecho": "https://img.icons8.com/?size=100&id=9799&format=png&color=000000",
    "Hombro": "https://img.icons8.com/?size=100&id=69242&format=png&color=000000",
    "Triceps": "https://img.icons8.com/?size=100&id=25784&format=png&color=000000",
    "Espalda": "https://img.icons8.com/?size=100&id=xgnHWDvKTYao&format=png&color=000000",
    "Biceps": "https://img.icons8.com/?size=100&id=25785&format=png&color=000000",
    "Cuádriceps": "https://img.icons8.com/?size=100&id=25786&format=png&color=000000",
    "Isquiotibiales": "https://img.icons8.com/?size=100&id=69250&format=png&color=000000",
    "Gemelos": "https://img.icons8.com/?size=100&id=2uHAd0xU0fWA&format=png&color=000000",
    "Abdominales": "https://img.icons8.com/?size=100&id=5389&format=png&color=000000",
    "Glúteos": "https://img.icons8.com/?size=100&id=ReBXWBo7bj-u&format=png&color=000000"
}

EXERCISE_NAME_MAP = {
    "STANDING_EZ_BAR_BICEPS_CURL": "Curl de bíceps con barra Z",
    "FACE_PULL": "Jalón al pecho en máquina",
    "INDOOR_ROW": "Remo en máquina",
    "BENT_OVER_LATERAL_RAISE": "Elevaciones laterales de hombro",
    "DUMBBELL_HAMMER_CURL": "Curl martillo con mancuernas",
    "STANDING_CABLE_PULLOVER": "Face pull con polea",
    "BARBELL_DEADLIFT": "Peso muerto con barra",
    "WEIGHTED_CRUNCH": "Crunches de abdominales",
    "INCLINE_BARBELL_BENCH_PRESS": "Press inclinado con barra",
    "CABLE_OVERHEAD_TRICEPS_EXTENSION": "Extensión de tríceps por encima de la cabeza",
    "BARBELL_BENCH_PRESS": "Press banca",
    "MILITARY_PRESS": "Press militar",
    "CHEST_FLY": "Aperturas de pecho",
    "EZ_BAR_OVERHEAD_TRICEPS_EXTENSION": "Press francés",
    "TRICEPS_EXTENSION": "Extensión de tríceps",
    "ROMANIAN_DEADLIFT": "Peso muerto rumano",
    "KNEELING_AB_WHEEL": "Rueda de abdominales",
    "WARM_UP": "Calentamiento",
    "CHIN_UP": "Dominadas",
    "HAMSTRING_CURL": "Curl de isquiotibiales",
    "CARDIO": "Calentamiento",
    "CURL": "Curl de bíceps",
    "LEG_PRESS": "Prensa de piernas",
    "BARBELL_SIFF_SQUAT": "Sentadilla con barra",
    "SINGLE_LEG_STANDING_DUMBBELL_CALF_RAISE": "Elevación de gemelos",
    "WEIGHTED_LEG_CURL": "Curl de pierna lastrado",
    "LEG_LEVERS": "Elevaciones de piernas",
    "BENT_OVER_ROW_WITH_BARBELL": "Remo inclinado con barra",
    "WEIGHTED_SEATED_CALF_RAISE": "Estiramiento de gemelos en máquina de prensa",
    "WEIGHTED_HIP_RAISE": "Hip thrust",
    "LEG_RAISE": "Elevaciones de piernas",
    "PULL_UP": "Dominadas",
    "INCLINE_SMITH_MACHINE_BENCH_PRESS": "Press inclinado con mancuernas",
    "FRONT_FOOT_ELEVATED_DUMBBELL_SPLIT_SQUAT": "Sentadilla búlgara con mancuernas",
    "BARBELL_ROW": "Remo inclinado con barra",
    "BARBELL_BICEPS_CURL": "Curl de bíceps",
    "OVERHEAD_BARBELL_PRESS": "Press militar",
    "BARBELL_BACK_SQUAT": "Sentadilla con barra",
    "DUMBBELL_BICEPS_CURL": "Curl martillo",
    "SEATED_CALF_RAISE": "Gemelos en máquina de prensa",
    "STRAIGHT_ARM_PULLDOWN": "Face pull",
    "CRUNCH": "Abdominales",
    "UNKNOWN": "Desconocido"
    # aquí puedes ir añadiendo más mappings según vayan saliendo
}

# Mapeo de ejercicios a grupos musculares (multi-select)
EXERCISE_MUSCLE_MAP = {
    "STANDING_EZ_BAR_BICEPS_CURL": ["Biceps"],
    "FACE_PULL": ["Espalda", "Hombro"],
    "INDOOR_ROW": ["Espalda", "Biceps"],
    "BENT_OVER_LATERAL_RAISE": ["Hombro"],
    "DUMBBELL_HAMMER_CURL": ["Biceps"],
    "STANDING_CABLE_PULLOVER": ["Espalda"],
    "BARBELL_DEADLIFT": ["Espalda", "Isquiotibiales", "Cuadriceps", "Gemelos"],
    "WEIGHTED_CRUNCH": ["Abdominales"],
    "INCLINE_BARBELL_BENCH_PRESS": ["Pecho", "Triceps", "Hombro"],
    "CABLE_OVERHEAD_TRICEPS_EXTENSION": ["Triceps"],
    "BARBELL_BENCH_PRESS": ["Pecho", "Triceps", "Hombro"],
    "MILITARY_PRESS": ["Hombro", "Triceps"],
    "CHEST_FLY": ["Pecho"],
    "EZ_BAR_OVERHEAD_TRICEPS_EXTENSION": ["Triceps"],
    "TRICEPS_EXTENSION": ["Triceps"],
    "ROMANIAN_DEADLIFT": ["Isquiotibiales", "Espalda", "Gemelos"],
    "KNEELING_AB_WHEEL": ["Abdominales"],
    "WARM_UP": [],
    "CHIN_UP": ["Espalda", "Biceps"],
    "HAMSTRING_CURL": ["Isquiotibiales"],
    "CARDIO": [],
    "CURL": ["Biceps"],
    "DUMBBELL_BICEPS_CURL": ["Biceps"],
    "LEG_PRESS": ["Cuádriceps", "Glúteos"],
    "BARBELL_SIFF_SQUAT": ["Cuádriceps", "Glúteos"],
    "SINGLE_LEG_STANDING_DUMBBELL_CALF_RAISE": ["Gemelos"],
    "WEIGHTED_LEG_CURL": ["Cuádriceps"],
    "LEG_LEVERS": ["Abdominales"],
    "BENT_OVER_ROW_WITH_BARBELL": ["Espalda"],
    "WEIGHTED_SEATED_CALF_RAISE": ["Gemelos"],
    "WEIGHTED_HIP_RAISE": ["Glúteos"],
    "LEG_RAISE": ["Abdominales"],
    "PULL_UP": ["Espalda"],
    "INCLINE_SMITH_MACHINE_BENCH_PRESS": ["Pecho", "Triceps", "Hombro"],
    "FRONT_FOOT_ELEVATED_DUMBBELL_SPLIT_SQUAT": ["Cuádriceps", "Glúteos"],
    "BARBELL_ROW": ["Espalda"],
    "BARBELL_BICEPS_CURL": ["Biceps"],
    "OVERHEAD_BARBELL_PRESS": ["Hombro", "Triceps"],
    "BARBELL_BACK_SQUAT": ["Cuádriceps", "Glúteos"],
    "SEATED_CALF_RAISE": ["Gemelos"],
    "STRAIGHT_ARM_PULLDOWN": ["Espalda", "Hombro"],
    "CRUNCH": ["Abdominales"],
    "UNKNOWN": []
}

# Propiedades nuevas de Actividades (fase 1). Se crean si no existen.
NEW_ACTIVITY_PROPERTIES = {
    "Elev Gain (m)": {"number": {}},
    "Elev Loss (m)": {"number": {}},
    "Temp (°C)": {"number": {}},
    "Sensación térmica (°C)": {"number": {}},
    "Humedad (%)": {"number": {}},
    "Viento (km/h)": {"number": {}},
    "Cadence": {"number": {}},
    "GAP": {"rich_text": {}},
    "Max HR": {"number": {}},
    "Km corridos": {"number": {}},
    "Sensación": {"select": {"options": [
        {"name": "Muy débil", "color": "red"}, {"name": "Débil", "color": "orange"},
        {"name": "Normal", "color": "gray"}, {"name": "Fuerte", "color": "green"},
        {"name": "Muy fuerte", "color": "blue"}]}},
    "RPE": {"number": {}},
    "Min Z1": {"number": {}},
    "Min Z2": {"number": {}},
    "Min Z3": {"number": {}},
    "Min Z4": {"number": {}},
    "Min Z5": {"number": {}},
    # Solo la rellena Carlos a mano. El script NUNCA la escribe (no aparece en
    # ningún payload de create/update); solo la lee el informe diario.
    "Molestias": {"rich_text": {}},
}

# Minutos por zona de FC tal como los calcula Garmin con las zonas del reloj en
# ese momento. OJO: a 03/10/2026 esas zonas NO coinciden con la ergometría
# (08/09/2026), por eso el informe no las usa.
HR_ZONE_PROPERTIES = [f"Min Z{i}" for i in range(1, 6)]

# Autoevaluación de Garmin ("¿Cómo te has sentido?") en summaryDTO.directWorkoutFeel:
# escala 0-100 en pasos de 25. Visto en datos reales: 25, 50 y 75; 50 = "Normal"
# verificado contra Garmin Connect (actividad 24594080658).
FEEL_SCALE = {0: "Muy débil", 25: "Débil", 50: "Normal", 75: "Fuerte", 100: "Muy fuerte"}

# Propiedades meteorológicas: se rellenan solo si están vacías (Carlos puede
# corregirlas a mano, p.ej. con la temperatura de un termómetro del recorrido).
WEATHER_PROPERTIES = ["Temp (°C)", "Sensación térmica (°C)", "Humedad (%)", "Viento (km/h)"]

# Más rápido que 8:00/km cuenta como corrido
RUN_SPEED_THRESHOLD = 1000 / (8 * 60)  # m/s


def _round_or_none(value, ndigits=0):
    if value is None:
        return None
    return round(value, ndigits) if ndigits else round(value)


def _text(value):
    return {"rich_text": [{"text": {"content": value}}] if value else []}


def is_empty(page, name):
    """True si la propiedad no existe en la página o no tiene valor."""
    p = (page or {}).get('properties', {}).get(name)
    if not p:
        return True
    value = p.get(p['type'])
    return value in (None, [], {}, "")


def _f_to_c(value):
    return None if value is None else round((value - 32) * 5 / 9, 1)


def weather_properties(garmin, activity_id):
    """
    Tiempo de la estación meteorológica que asigna Garmin al inicio de la
    actividad (no el sensor de muñeca, que sale inflado por el calor corporal).
    Garmin lo devuelve en unidades imperiales: temperatura en °F y viento en mph
    (verificado con la actividad 24594080658: 70 °F = 21,1 °C, 4 mph ≈ 7 km/h).
    Indoor/cinta/gimnasio no tienen tiempo -> {} (no se usa el sensor de muñeca).
    """
    try:
        w = garmin.get_activity_weather(str(activity_id))
    except Exception as e:
        print(f"  Aviso: sin tiempo meteorológico para {activity_id} ({e})")
        return {}
    if not w or w.get("temp") is None:
        return {}
    wind = w.get("windSpeed")
    return {
        "Temp (°C)": {"number": _f_to_c(w.get("temp"))},
        "Sensación térmica (°C)": {"number": _f_to_c(w.get("apparentTemp"))},
        "Humedad (%)": {"number": w.get("relativeHumidity")},
        "Viento (km/h)": {"number": None if wind is None else round(wind * 1.609344, 1)},
    }


def self_evaluation_properties(garmin, activity_id):
    """
    Sensación y esfuerzo percibido que se introducen en el reloj al terminar.
    - directWorkoutFeel 0-100 -> Muy débil / Débil / Normal / Fuerte / Muy fuerte
      (valores intermedios se redondean al paso de 25 más cercano).
    - directWorkoutRpe 10-100 -> RPE 1-10 (÷10; Garmin 30 = "3/10" en Connect).
    Si no se evaluó, Garmin no devuelve los campos y quedan vacíos.
    """
    try:
        summary = garmin.get_activity(str(activity_id)).get("summaryDTO") or {}
    except Exception as e:
        print(f"  Aviso: sin autoevaluación para {activity_id} ({e})")
        return {}
    feel, rpe = summary.get("directWorkoutFeel"), summary.get("directWorkoutRpe")
    props = {}
    if feel is not None:
        props["Sensación"] = {"select": {"name": FEEL_SCALE[min(FEEL_SCALE, key=lambda k: abs(k - feel))]}}
    if rpe is not None:
        props["RPE"] = {"number": round(rpe / 10)}
    return props


def hr_zone_properties(garmin, activity):
    """Minutos en cada zona de FC de Garmin (get_activity_hr_in_timezones)."""
    if not activity.get('averageHR'):
        return {}
    try:
        zones = garmin.get_activity_hr_in_timezones(str(activity.get('activityId'))) or []
    except Exception as e:
        print(f"  Aviso: sin zonas de FC para {activity.get('activityId')} ({e})")
        return {}
    return {f"Min Z{z['zoneNumber']}": {"number": round((z.get('secsInZone') or 0) / 60, 1)}
            for z in zones if 1 <= z.get('zoneNumber', 0) <= 5}


def fill_empty(garmin, activity, existing, fetchers):
    """
    Llama a cada fetcher (que hace peticiones a Garmin) solo si alguna de sus
    propiedades está vacía en Notion, y devuelve únicamente las propiedades
    vacías. Así nunca se pisan valores ya puestos (incluidos los manuales).
    fetchers: [(lista_de_propiedades, función(garmin, activity) -> dict)]
    """
    properties = {}
    for names, fetch in fetchers:
        empty = [n for n in names if is_empty(existing, n)]
        if not empty:
            continue
        values = fetch(garmin, activity)
        for n in empty:
            if n in values and values[n] not in ({"number": None}, {"select": None}):
                properties[n] = values[n]
    return properties


def extra_properties(garmin, activity, existing=None):
    """Propiedades que requieren llamadas extra a Garmin; solo rellena huecos."""
    fetchers = [
        (WEATHER_PROPERTIES, lambda g, a: weather_properties(g, a.get('activityId'))),
        (["Sensación", "RPE"], lambda g, a: self_evaluation_properties(g, a.get('activityId'))),
        (HR_ZONE_PROPERTIES, hr_zone_properties),
    ]
    return fill_empty(garmin, activity, existing, fetchers)


def compute_km_corridos(garmin, activity, activity_type):
    """
    Km corridos (no andados) de una actividad:
    - No running -> 0.
    - Running sin laps -> Distance.
    - Todos los laps más rápidos que 8:00/km -> Distance.
    - Si hay laps lentos (correr/andar mezclado) -> suma de la distancia de la
      serie temporal donde la velocidad instantánea es más rápida que 8:00/km.
    """
    distance_km = round((activity.get('distance') or 0) / 1000, 2)
    if activity_type != "Running":
        return 0
    activity_id = str(activity.get('activityId'))

    try:
        laps = garmin.get_activity_splits(activity_id).get("lapDTOs") or []
    except Exception as e:
        print(f"  Aviso: sin splits para {activity_id} ({e}); Km corridos = Distance")
        return distance_km
    laps = [l for l in laps if (l.get("distance") or 0) > 0]
    if not laps or all((l.get("averageSpeed") or 0) > RUN_SPEED_THRESHOLD for l in laps):
        return distance_km

    try:
        details = garmin.get_activity_details(activity_id, maxchart=100000)
        keys = {m["key"]: m["metricsIndex"] for m in details["metricDescriptors"]}
        i_dist, i_speed = keys["sumDistance"], keys["directSpeed"]
        rows = [r["metrics"] for r in details.get("activityDetailMetrics", [])]
        run_m = 0.0
        for prev, cur in zip(rows, rows[1:]):
            if cur[i_dist] is None or prev[i_dist] is None:
                continue
            if (cur[i_speed] or 0) > RUN_SPEED_THRESHOLD:
                run_m += cur[i_dist] - prev[i_dist]
        km = round(run_m / 1000, 2)
        print(f"  Km corridos (serie temporal) {activity.get('activityName')}: {km} de {distance_km} km")
        return min(km, distance_km)
    except Exception as e:
        # Sin serie temporal: suma de laps rápidos
        km = round(sum(l["distance"] for l in laps if (l.get("averageSpeed") or 0) > RUN_SPEED_THRESHOLD) / 1000, 2)
        print(f"  Aviso: sin serie temporal para {activity_id} ({e}); Km corridos por laps = {km}")
        return km


PLAN_DATA_SOURCE_ID = os.getenv("NOTION_DS_PLAN", "59f320f1-acce-40f0-bdd9-ffe2bbcdefd0")
PLAN_RUN_TYPES = {"Rodaje", "Tirada larga", "Umbral", "Series", "Tempo", "Competición"}


def _title(page, name):
    """Texto de una propiedad de tipo título de una página de Notion."""
    items = page["properties"].get(name, {}).get("title") or []
    return "".join(t.get("plain_text", "") for t in items)


def link_plan_session(client, activity_page_id, activity, activity_type):
    """
    Enlaza la actividad con una sesión del Plan del mismo día (hora de Madrid) y
    la marca como Hecha. No toca sesiones Modificadas/Saltadas.

    En carreras manda el prefijo (ver session_prefix): se prefiere la sesión cuyo
    prefijo coincide con el de la actividad, aunque ya esté enlazada a otra que
    no coincide (p.ej. el rodaje previo, sincronizado antes que el tempo).
    Si ninguna coincide, y en gimnasio, se enlaza la primera sesión compatible
    Planificada y sin actividad.
    """
    if activity_type == "Running":
        compatible = PLAN_RUN_TYPES
    elif activity_type == "Strength":
        compatible = {"Gimnasio"}
    else:
        return
    if not activity_page_id or activity_page_id == "dry-run":
        return

    day = activity_madrid_date(activity).isoformat()
    results = client.data_sources.query(
        data_source_id=PLAN_DATA_SOURCE_ID,
        filter={"property": "Fecha", "date": {"equals": day}},
    ).get("results", [])
    sessions = []
    for s in results:
        props = s["properties"]
        tipo = (props.get("Tipo", {}).get("select") or {}).get("name")
        if tipo not in compatible:
            continue
        sessions.append({
            "id": s["id"],
            "prefix": session_prefix(_title(s, "Sesión"), tipo),
            "estado": (props.get("Estado", {}).get("select") or {}).get("name"),
            "linked": [r["id"] for r in props.get("Actividad", {}).get("relation") or []],
        })

    def link(session, message):
        client.pages.update(page_id=session["id"], properties={
            "Actividad": {"relation": [{"id": activity_page_id}]},
            "Estado": {"select": {"name": "Hecha"}},
        })
        print(f"  Plan: {message}")

    def linked_prefix(page_id):
        return name_prefix(_title(client.pages.retrieve(page_id=page_id), "Activity Name"))

    if activity_type == "Running":
        prefix = name_prefix(activity.get('activityName'))
        matching = [s for s in sessions if prefix and s["prefix"] == prefix]
        if any(activity_page_id in s["linked"] for s in matching):
            return
        for s in matching:
            if not s["linked"] and s["estado"] in (None, "Planificada"):
                link(s, f"sesión del {day} marcada como Hecha")
                return
            if (s["linked"] and s["estado"] in (None, "Planificada", "Hecha")
                    and all(linked_prefix(i) != prefix for i in s["linked"])):
                link(s, f"sesión del {day}: enlace sustituido por '{activity.get('activityName')}'")
                return
        # Ya está en otra sesión del día: que no ocupe una segunda
        if any(activity_page_id in s["linked"] for s in sessions):
            return

    for s in sessions:
        if s["estado"] in (None, "Planificada") and not s["linked"]:
            link(s, f"sesión del {day} marcada como Hecha")
            return


def new_metrics_properties(activity):
    """Propiedades nuevas que vienen directamente en la lista de actividades de Garmin."""
    cadence = activity.get('averageRunningCadenceInStepsPerMinute') or activity.get('averageBikingCadenceInRevPerMinute')
    return {
        "Elev Gain (m)": {"number": _round_or_none(activity.get('elevationGain'))},
        "Elev Loss (m)": {"number": _round_or_none(activity.get('elevationLoss'))},
        "Cadence": {"number": _round_or_none(cadence)},
        "GAP": _text(format_pace_ms(activity.get('avgGradeAdjustedSpeed'))),
        "Max HR": {"number": _round_or_none(activity.get('maxHR'))},
    }


def get_muscle_groups(subcategoria):
    """Obtiene los grupos musculares para un ejercicio"""
    return EXERCISE_MUSCLE_MAP.get(subcategoria.upper(), [])

def get_all_activities(garmin, limit=act_limit):
    return garmin.get_activities(0, limit)

def format_activity_type(activity_type, activity_name=""):
    # First format the activity type as before
    formatted_type = activity_type.replace('_', ' ').title() if activity_type else "Unknown"

    # Initialize subtype as the same as the main type
    activity_subtype = formatted_type
    activity_type = formatted_type

    # Map of specific subtypes to their main types
    activity_mapping = {
        "Barre": "Strength",
        "Indoor Cardio": "Cardio",
        "Indoor Cycling": "Cycling",
        "Indoor Rowing": "Rowing",
        "Speed Walking": "Walking",
        "Strength Training": "Strength",
        "Treadmill Running": "Running"
    }

    # Special replacement for Rowing V2
    if formatted_type == "Rowing V2":
        activity_type = "Rowing"

    # Special case for Yoga and Pilates
    elif formatted_type in ["Yoga", "Pilates"]:
        activity_type = "Yoga/Pilates"
        activity_subtype = formatted_type

    # If the formatted type is in our mapping, update both main type and subtype
    if formatted_type in activity_mapping:
        activity_type = activity_mapping[formatted_type]
        activity_subtype = formatted_type

    # Special cases for activity names
    if activity_name and "meditation" in activity_name.lower():
        return "Meditation", "Meditation"
    if activity_name and "barre" in activity_name.lower():
        return "Strength", "Barre"
    if activity_name and "stretch" in activity_name.lower():
        return "Stretching", "Stretching"

    return activity_type, activity_subtype

def format_entertainment(activity_name):
    return activity_name.replace('ENTERTAINMENT', 'Netflix')

def format_training_message(message):
    messages = {
        'NO_': 'No Benefit',
        'MINOR_': 'Some Benefit',
        'RECOVERY_': 'Recovery',
        'MAINTAINING_': 'Maintaining',
        'IMPROVING_': 'Impacting',
        'IMPACTING_': 'Impacting',
        'HIGHLY_': 'Highly Impacting',
        'OVERREACHING_': 'Overreaching'
    }
    for key, value in messages.items():
        if message.startswith(key):
            return value
    return message

def format_training_effect(trainingEffect_label):
    return trainingEffect_label.replace('_', ' ').title()

def format_pace(average_speed):
    if average_speed > 0:
        pace_min_km = 1000 / (average_speed * 60)  # Convert to min/km
        minutes = int(pace_min_km)
        seconds = int((pace_min_km - minutes) * 60)
        return f"{minutes}:{seconds:02d} min/km"
    else:
        return ""

_SELECT_OPTIONS_CACHE = {}

def ensure_select_option_exists(client, database_id, property_name, option_name):
    """
    Comprueba si una opción existe en una propiedad select de Notion.
    Si no existe, la crea automáticamente en la data source.
    """

    if not option_name:
        option_name = "UNKNOWN"

    option_name = option_name.upper()

    cache_key = (database_id, property_name)

    data_source_id = get_data_source_id(client, database_id)

    if cache_key not in _SELECT_OPTIONS_CACHE:
        data_source = client.data_sources.retrieve(
            data_source_id=data_source_id
        )

        properties = data_source.get("properties", {})
        prop = properties.get(property_name)

        if not prop:
            raise RuntimeError(
                f"No existe la propiedad '{property_name}' en la base de datos"
            )

        if prop.get("type") != "select":
            raise RuntimeError(
                f"La propiedad '{property_name}' no es de tipo select"
            )

        existing_options = prop.get("select", {}).get("options", [])

        _SELECT_OPTIONS_CACHE[cache_key] = {
            option["name"]: option
            for option in existing_options
        }

    existing_options_dict = _SELECT_OPTIONS_CACHE[cache_key]

    if option_name in existing_options_dict:
        return option_name

    print(f"Creando nueva opción en Notion: {property_name} = {option_name}")

    new_options = list(existing_options_dict.values()) + [
        {
            "name": option_name,
            "color": "default"
        }
    ]

    client.data_sources.update(
        data_source_id=data_source_id,
        properties={
            property_name: {
                "select": {
                    "options": new_options
                }
            }
        }
    )

    existing_options_dict[option_name] = {
        "name": option_name,
        "color": "default"
    }

    return option_name

def activity_exists(client, database_id, activity_id, activity_date, activity_type, activity_name):
    data_source_id = get_data_source_id(client, database_id)

    # 1) Búsqueda por Activity Id (identificador único de Garmin)
    if activity_id:
        query = client.data_sources.query(
            data_source_id=data_source_id,
            filter={"property": "Activity Id", "number": {"equals": activity_id}}
        )
        results = query.get("results", [])
        if results:
            return results[0]

    # 2) Filas antiguas sin Activity Id: mismo día y mismo tipo
    dt = datetime.strptime(activity_date, "%Y-%m-%d %H:%M:%S")
    date_only = dt.date().isoformat()

    if isinstance(activity_type, tuple):
        main_type, _ = activity_type
    else:
        main_type = activity_type[0] if isinstance(activity_type, (list, tuple)) else activity_type

    lookup_type = "Stretching" if "stretch" in activity_name.lower() else main_type

    query = client.data_sources.query(
        data_source_id=data_source_id,
        filter={
            "and": [
                {"property": "Date", "date": {"equals": date_only}},
                {"property": "Activity Type", "select": {"equals": lookup_type}},
                {"property": "Activity Id", "number": {"is_empty": True}}
            ]
        }
    )
    results = query.get("results", [])
    return results[0] if results else None

def activity_needs_update(existing_activity, new_activity):
    existing_props = existing_activity['properties']

    activity_name = new_activity.get('activityName', '').lower()
    activity_type, activity_subtype = format_activity_type(
        new_activity.get('activityType', {}).get('typeKey', 'Unknown'),
        activity_name
    )

    # Check if 'Subactivity Type' property exists
    has_subactivity = (
        'Subactivity Type' in existing_props and
        existing_props['Subactivity Type'] is not None and
        existing_props['Subactivity Type'].get('select') is not None
    )

    return (
        existing_props['Distance (km)']['number'] != round(new_activity.get('distance', 0) / 1000, 2) or
        existing_props['Duration (min)']['number'] != round(new_activity.get('duration', 0) / 60, 2) or
        existing_props['Calories']['number'] != round(new_activity.get('calories', 0)) or
        existing_props['Avg Pace']['rich_text'][0]['text']['content'] != format_pace(new_activity.get('averageSpeed', 0)) or
        existing_props['Avg Power']['number'] != round(new_activity.get('avgPower', 0), 1) or
        existing_props['Max Power']['number'] != round(new_activity.get('maxPower', 0), 1) or
        existing_props['Training Effect']['select']['name'] != format_training_effect(new_activity.get('trainingEffectLabel', 'Unknown')) or
        existing_props['Aerobic']['number'] != round(new_activity.get('aerobicTrainingEffect', 0), 1) or
        existing_props['Aerobic Effect']['select']['name'] != format_training_message(new_activity.get('aerobicTrainingEffectMessage', 'Unknown')) or
        existing_props['Anaerobic']['number'] != round(new_activity.get('anaerobicTrainingEffect', 0), 1) or
        existing_props['Anaerobic Effect']['select']['name'] != format_training_message(new_activity.get('anaerobicTrainingEffectMessage', 'Unknown')) or
        existing_props['PR']['checkbox'] != new_activity.get('pr', False) or
        existing_props['Fav']['checkbox'] != new_activity.get('favorite', False) or
        existing_props['Activity Type']['select']['name'] != activity_type or
        (has_subactivity and existing_props['Subactivity Type']['select']['name'] != activity_subtype) or
        (not has_subactivity)  # If the property doesn't exist, we need an update
    )

def create_activity(client, database_id, activity, train_type, km_corridos=None, extra=None):

    # Create a new activity in the Notion database
    activity_date = activity.get('startTimeGMT')
    activity_name = format_entertainment(activity.get('activityName', 'Unnamed Activity'))
    activity_type, activity_subtype = format_activity_type(
        activity.get('activityType', {}).get('typeKey', 'Unknown'),
        activity_name
    )

    # Get icon for the activity type
    icon_url = ACTIVITY_ICONS.get(activity_subtype if activity_subtype != activity_type else activity_type)

    properties = {
        "Date": {"date": {"start": activity_date}},
        "Activity Type": {"select": {"name": activity_type}},
        "Subactivity Type": {"select": {"name": activity_subtype}},
        "Activity Id": {"number": round(activity.get('activityId', 0))},
        "Train Type": {"select": {"name": train_type}},
        "Activity Name": {"title": [{"text": {"content": activity_name}}]},
        "Distance (km)": {"number": round(activity.get('distance', 0) / 1000, 2)},
        "Duration (min)": {"number": round(activity.get('duration', 0) / 60, 2)},
        "Calories": {"number": round(activity.get('calories', 0))},
        "Avg Pace": {"rich_text": [{"text": {"content": format_pace(activity.get('averageSpeed', 0))}}]},
        "Avg HR": {"number": round(activity.get('averageHR', 0))},
        "Avg Power": {"number": round(activity.get('avgPower', 0), 1)},
        "Max Power": {"number": round(activity.get('maxPower', 0), 1)},
        "Training Effect": {"select": {"name": format_training_effect(activity.get('trainingEffectLabel', 'Unknown'))}},
        "Aerobic": {"number": round(activity.get('aerobicTrainingEffect', 0), 1)},
        "Aerobic Effect": {"select": {"name": format_training_message(activity.get('aerobicTrainingEffectMessage', 'Unknown'))}},
        "Anaerobic": {"number": round(activity.get('anaerobicTrainingEffect', 0), 1)},
        "Anaerobic Effect": {"select": {"name": format_training_message(activity.get('anaerobicTrainingEffectMessage', 'Unknown'))}},
        "PR": {"checkbox": activity.get('pr', False)},
        "Fav": {"checkbox": activity.get('favorite', False)}
    }
    properties.update(new_metrics_properties(activity))
    if km_corridos is not None:
        properties["Km corridos"] = {"number": km_corridos}
    properties.update(extra or {})

    page = {
        "parent": {"database_id": database_id},
        "properties": properties,
    }

    if icon_url:
        page["icon"] = {"type": "external", "external": {"url": icon_url}}

    return client.pages.create(**page)

def update_activity(client, existing_activity, new_activity, train_type, km_corridos=None, extra=None):
    # Update an existing activity in the Notion database with new data
    activity_name = format_entertainment(new_activity.get('activityName', 'Unnamed Activity'))
    activity_type, activity_subtype = format_activity_type(
        new_activity.get('activityType', {}).get('typeKey', 'Unknown'),
        activity_name
    )

    # Get icon for the activity type
    icon_url = ACTIVITY_ICONS.get(activity_subtype if activity_subtype != activity_type else activity_type)

    properties = {
        "Activity Type": {"select": {"name": activity_type}},
        "Subactivity Type": {"select": {"name": activity_subtype}},
        "Activity Id": {"number": round(new_activity.get('activityId', 0))},
        "Activity Name": {"title": [{"text": {"content": activity_name}}]},
        "Distance (km)": {"number": round(new_activity.get('distance', 0) / 1000, 2)},
        "Duration (min)": {"number": round(new_activity.get('duration', 0) / 60, 2)},
        "Calories": {"number": round(new_activity.get('calories', 0))},
        "Avg HR": {"number": round(new_activity.get('averageHR', 0))},
        "Avg Pace": {"rich_text": [{"text": {"content": format_pace(new_activity.get('averageSpeed', 0))}}]},
        "Avg Power": {"number": round(new_activity.get('avgPower', 0), 1)},
        "Max Power": {"number": round(new_activity.get('maxPower', 0), 1)},
        "Training Effect": {"select": {"name": format_training_effect(new_activity.get('trainingEffectLabel', 'Unknown'))}},
        "Aerobic": {"number": round(new_activity.get('aerobicTrainingEffect', 0), 1)},
        "Aerobic Effect": {"select": {"name": format_training_message(new_activity.get('aerobicTrainingEffectMessage', 'Unknown'))}},
        "Anaerobic": {"number": round(new_activity.get('anaerobicTrainingEffect', 0), 1)},
        "Anaerobic Effect": {"select": {"name": format_training_message(new_activity.get('anaerobicTrainingEffectMessage', 'Unknown'))}},
        "PR": {"checkbox": new_activity.get('pr', False)},
    }

    # Train Type y Fav se pueden editar a mano en Notion: no se sobrescriben.
    # Train Type solo se rellena si está vacío o pendiente (PTE).
    current_train_type = (existing_activity['properties'].get('Train Type', {}).get('select') or {}).get('name')
    if current_train_type in (None, "", "PTE"):
        properties["Train Type"] = {"select": {"name": train_type}}

    properties.update(new_metrics_properties(new_activity))
    if km_corridos is not None:
        properties["Km corridos"] = {"number": km_corridos}
    properties.update(extra or {})

    update = {
        "page_id": existing_activity['id'],
        "properties": properties,
    }

    if icon_url:
        update["icon"] = {"type": "external", "external": {"url": icon_url}}

    client.pages.update(**update)

def get_training_type(activity_type, activity_name):
    if activity_type == "Running":
        if activity_name.startswith("R -"):
            train_type = "Rodaje"
        elif activity_name.startswith("T - "):
            train_type = "Tempo"
        elif activity_name.startswith("S - "):
            train_type = "Series"
        elif activity_name.startswith("TL -"):
            train_type = "Tirada larga"
        elif activity_name.startswith("C -"):
            train_type = "Competición"
        elif activity_name.startswith("Fartlek"):
            train_type = "Fartlek"
        else:
            train_type = "PTE"
    else:
        train_type = activity_type
    return train_type

def exercise_exists(client, database_exercises_id, activity_date, subcategoria):
    dt = datetime.strptime(activity_date, "%Y-%m-%d %H:%M:%S")
    date_only = dt.date().isoformat()

    data_source_id = get_data_source_id(client, database_exercises_id)

    query = client.data_sources.query(
        data_source_id=data_source_id,
        filter={
            "and": [
                {"property": "Fecha", "date": {"equals": date_only}},
                {"property": "Subcategoria", "select": {"equals": subcategoria}},
            ]
        }
    )
    results = query.get("results", [])
    return results[0] if results else None

def create_exercise_entry(client, database_exercises_id, activity, exercise):
    activity_date = activity.get("startTimeGMT")

    subcategoria = exercise.get("subCategory") or exercise.get("category") or "UNKNOWN"
    categoria = exercise.get("category") or "UNKNOWN"
    
    subcategoria = ensure_select_option_exists(
        client,
        database_exercises_id,
        "Subcategoria",
        subcategoria
    )
    
    categoria = ensure_select_option_exists(
        client,
        database_exercises_id,
        "Categoria",
        categoria
    )
    repeticiones = exercise.get("reps", 0)
    series = exercise.get("sets", 0)
    volumen_raw = exercise.get("volume", 0)
    peso_max_raw = exercise.get("maxWeight", 0)

    volumen = volumen_raw / 1000 if volumen_raw is not None else 0
    peso_maximo = peso_max_raw / 1000 if peso_max_raw is not None else 0
    avg_rep = (repeticiones / series) if series not in (0, None) else 0
    avg_rep = round(avg_rep, 2)

    nombre_ejercicio = EXERCISE_NAME_MAP.get(subcategoria, subcategoria)

    muscle_groups = get_muscle_groups(subcategoria)
    muscle_properties = [{"name": muscle} for muscle in muscle_groups]

    properties = {
        "Fecha": {"date": {"start": activity_date}},
        "Nombre": {"title": [{"text": {"content": nombre_ejercicio}}]},
        "Subcategoria": {"select": {"name": subcategoria}},
        "Categoria": {"select": {"name": categoria}},
        "Tot Rep": {"number": repeticiones},
        "Series": {"number": series},
        "Avg Rep": {"number": avg_rep},
        "Volumen": {"number": volumen},
        "Peso máximo": {"number": peso_maximo},
        "Grupo muscular": {"multi_select": muscle_properties},
    }

    page = {
        "parent": {"database_id": database_exercises_id},
        "properties": properties,
    }

    if muscle_groups:
        primary_muscle = muscle_groups[0]
        icon_url = MUSCLE_ICON.get(primary_muscle)
        if icon_url:
            page["icon"] = {"type": "external", "external": {"url": icon_url}}

    client.pages.create(**page)
    print(f"Created exercise: {nombre_ejercicio}")

def update_exercise_entry(client, database_exercises_id, existing_page, activity, exercise):
    activity_date = activity.get("startTimeGMT")

    subcategoria = exercise.get("subCategory") or exercise.get("category") or "UNKNOWN"
    categoria = exercise.get("category") or "UNKNOWN"
    
    subcategoria = ensure_select_option_exists(
        client,
        database_exercises_id,
        "Subcategoria",
        subcategoria
    )
    
    categoria = ensure_select_option_exists(
        client,
        database_exercises_id,
        "Categoria",
        categoria
    )
    repeticiones = exercise.get("reps", 0)
    series = exercise.get("sets", 0)
    volumen_raw = exercise.get("volume", 0)
    peso_max_raw = exercise.get("maxWeight", 0)

    volumen = volumen_raw / 1000 if volumen_raw is not None else 0
    peso_maximo = peso_max_raw / 1000 if peso_max_raw is not None else 0
    avg_rep = (repeticiones / series) if series not in (0, None) else 0
    avg_rep = round(avg_rep, 2)

    nombre_ejercicio = EXERCISE_NAME_MAP.get(subcategoria, subcategoria)

    # Obtener grupos musculares
    muscle_groups = get_muscle_groups(subcategoria)
    muscle_properties = [{"name": muscle} for muscle in muscle_groups]

    properties = {
        "Fecha": {"date": {"start": activity_date}},
        "Nombre": {"title": [{"text": {"content": nombre_ejercicio}}]},
        "Subcategoria": {"select": {"name": subcategoria}},
        "Categoria": {"select": {"name": categoria}},
        "Tot Rep": {"number": repeticiones},
        "Series": {"number": series},
        "Avg Rep": {"number": avg_rep},
        "Volumen": {"number": volumen},
        "Peso máximo": {"number": peso_maximo},
        "Grupo muscular": {"multi_select": muscle_properties},
    }

    update = {
        "page_id": existing_page["id"],
        "properties": properties,
    }

    # Icono del primer músculo
    if muscle_groups:
        primary_muscle = muscle_groups[0]
        icon_url = MUSCLE_ICON.get(primary_muscle)
        if icon_url:
            update["icon"] = {"type": "external", "external": {"url": icon_url}}

    client.pages.update(**update)
    print(f"Updated exercise: {nombre_ejercicio}")

def activity_madrid_date(activity):
    """Fecha de la actividad en hora de Madrid (startTimeGMT viene en UTC)."""
    start = datetime.strptime(activity.get('startTimeGMT'), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return start.astimezone(local_tz).date()


_GYM_APP_DESDE = "sin leer"


def gym_app_desde():
    """
    GYM_APP_DESDE (AAAA-MM-DD): desde ese día (hora de Madrid) los ejercicios de
    gimnasio los escribe la app propia en Tracking ejercicios y el script deja de
    hacerlo, para no duplicarlos. Vacía o sin definir: todo sigue como siempre.
    Mal escrita: se avisa y se trata como vacía.
    """
    global _GYM_APP_DESDE
    if _GYM_APP_DESDE == "sin leer":
        raw = (os.getenv("GYM_APP_DESDE") or "").strip()
        _GYM_APP_DESDE = None
        if raw:
            try:
                _GYM_APP_DESDE = datetime.strptime(raw, "%Y-%m-%d").date()
                print(f"GYM_APP_DESDE={raw}: desde ese día los ejercicios los escribe la app")
            except ValueError:
                print(f"Aviso: GYM_APP_DESDE='{raw}' no es una fecha AAAA-MM-DD; se ignora")
    return _GYM_APP_DESDE


def get_activity_detail(client, activity, activity_type, database_exercises_id):
    if activity_type != "Strength":
        return

    if not database_exercises_id:
        print(f"Base de datos de ejercicios no encontrada")
        return

    # Antes de ensure_select_option_exists, para no añadir opciones sin necesidad
    desde = gym_app_desde()
    if desde and activity_madrid_date(activity) >= desde:
        print(f"Ejercicios de '{activity.get('activityName')}' ({activity_madrid_date(activity)}) "
              f"no se escriben en Tracking ejercicios: los registra la app (GYM_APP_DESDE={desde})")
        return

    activity_date = activity.get("startTimeGMT")
    summarized_sets = activity.get("summarizedExerciseSets", []) or []

    for s in summarized_sets:
        subcategoria = s.get("subCategory") or s.get("category") or "UNKNOWN"
        subcategoria = ensure_select_option_exists(
            client,
            database_exercises_id,
            "Subcategoria",
            subcategoria
        )

        existing = exercise_exists(
            client,
            database_exercises_id,
            activity_date,
            subcategoria,
        )

        if existing:
            update_exercise_entry(client, database_exercises_id, existing, activity, s)
        else:
            create_exercise_entry(client, database_exercises_id, activity, s)

def main(garmin=None, client=None):
    database_id = os.getenv("NOTION_DB_ID")
    database_exercises_id = os.getenv("NOTION_EX_DB_ID")

    garmin = garmin or get_garmin()
    client = client or get_notion()

    ensure_properties(client, database_id, NEW_ACTIVITY_PROPERTIES)

    # Get all activities
    activities = get_all_activities(garmin)

    # Process all activities
    for activity in activities:
        activity_date = activity.get('startTimeGMT')
        activity_name = format_entertainment(activity.get('activityName', 'Unnamed Activity'))
        activity_type, activity_subtype = format_activity_type(
            activity.get('activityType', {}).get('typeKey', 'Unknown'),
            activity_name
        )

        # Detalle de ejercicios de fuerza
        get_activity_detail(client, activity, activity_type, database_exercises_id)

        train_type = get_training_type(activity_type, activity_name)
        
        # Check if activity already exists in Notion
        existing_activity = activity_exists(client, database_id, activity.get('activityId'), activity_date, activity_type, activity_name)
        
        if existing_activity:
            # Km corridos solo se calcula si falta (puede requerir llamadas pesadas a Garmin)
            current_km = (existing_activity['properties'].get('Km corridos') or {}).get('number')
            km_corridos = compute_km_corridos(garmin, activity, activity_type) if current_km is None else None
            extra = extra_properties(garmin, activity, existing_activity)
            update_activity(client, existing_activity, activity, train_type, km_corridos, extra)
            print(f"Updated: {activity_type} - {activity_name}")
            page_id = existing_activity['id']
        else:
            km_corridos = compute_km_corridos(garmin, activity, activity_type)
            extra = extra_properties(garmin, activity)
            page = create_activity(client, database_id, activity, train_type, km_corridos, extra)
            print(f"Created: {activity_type} - {activity_name}")
            page_id = (page or {}).get('id')

        try:
            link_plan_session(client, page_id, activity, activity_type)
        except Exception as e:
            print(f"  Aviso: no se pudo enlazar con el Plan ({e})")

        # Vueltas de las carreras (solo si la base Vueltas está configurada)
        laps_db_id = os.getenv("NOTION_LAPS_DB_ID")
        if laps_db_id and laps.is_run(activity):
            try:
                created, updated, skipped = laps.sync_activity_laps(garmin, client, laps_db_id, activity, page_id)
                if created or updated:
                    print(f"  Vueltas: {created} creadas, {updated} actualizadas")
            except Exception as e:
                print(f"  Aviso: no se pudieron guardar las vueltas ({e})")

if __name__ == '__main__':
    main()
