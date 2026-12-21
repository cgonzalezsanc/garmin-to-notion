"""
Backfill único de `Vueltas`: las últimas N actividades de carrera (por defecto 100).
Se puede relanzar sin duplicar (clave Activity Id + Nº vuelta).

Uso:
    python backfill_laps.py --create-db --dry-run   # muestra cómo se crearía la base de datos
    python backfill_laps.py --create-db             # la crea en Deporte (imprime los IDs)
    python backfill_laps.py --limit 5 --dry-run     # 5 actividades, sin escribir
    python backfill_laps.py --limit 100             # backfill completo
    python backfill_laps.py --limit 5 --force       # reescribe aunque ya tengan vueltas
Requiere NOTION_LAPS_DB_ID (salvo --create-db).
"""
import argparse
import importlib.util
import os
import time

from common import get_data_source_id, get_garmin, get_notion
import laps

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("garmin_activities", os.path.join(HERE, "garmin-activities.py"))
ga = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ga)


def latest_runs(garmin, limit):
    """Las últimas `limit` actividades de carrera, de más reciente a más antigua."""
    runs, start, page = [], 0, 50
    while len(runs) < limit:
        batch = garmin.get_activities(start, page)
        if not batch:
            break
        runs.extend(a for a in batch if laps.is_run(a))
        start += page
        time.sleep(laps.GARMIN_PAUSE)
    return runs[:limit]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100, help="Nº de actividades de carrera")
    parser.add_argument("--force", action="store_true", help="Reescribe también las actividades que ya tienen vueltas")
    parser.add_argument("--create-db", action="store_true", help="Crea la base de datos Vueltas y termina")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    client = get_notion()
    if args.create_db:
        db = laps.create_laps_database(client)
        if db.get("id") != "dry-run":
            print(f"Base de datos Vueltas creada: {db['id']}")
            print(f"Data source: {get_data_source_id(client, db['id'])}")
            print("Añade NOTION_LAPS_DB_ID con ese ID de base de datos (.env y secret del repositorio).")
        return

    laps_db_id = os.getenv("NOTION_LAPS_DB_ID")
    if not laps_db_id:
        raise SystemExit("Falta NOTION_LAPS_DB_ID (crea la base con --create-db)")

    garmin = get_garmin()
    runs = latest_runs(garmin, args.limit)
    print(f"{len(runs)} actividades de carrera")
    totals = [0, 0, 0]
    for i, activity in enumerate(runs, 1):
        name = activity.get("activityName")
        day = activity.get("startTimeGMT", "")[:10]
        page = ga.activity_exists(client, os.getenv("NOTION_DB_ID"), activity.get("activityId"),
                                  activity.get("startTimeGMT"), "Running", name or "")
        page_id = (page or {}).get("id")
        if not page_id:
            print(f"  Aviso: {day} {name} no está en Actividades; sus vueltas se guardan sin relación")
        try:
            result = laps.sync_activity_laps(garmin, client, laps_db_id, activity, page_id, args.force)
        except Exception as e:
            print(f"[{i}/{len(runs)}] ERROR {day} {name}: {e}")
            continue
        totals = [t + r for t, r in zip(totals, result)]
        print(f"[{i}/{len(runs)}] {day} {name}: creadas {result[0]}, actualizadas {result[1]}, ya existentes {result[2]}")
    print(f"\nCreadas: {totals[0]} · Actualizadas: {totals[1]} · Omitidas (ya existían): {totals[2]}")


if __name__ == "__main__":
    main()
