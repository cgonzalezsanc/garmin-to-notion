"""
Enlace de actividades con las sesiones del Plan, con un Notion simulado.

Uso: python -m unittest
"""
import importlib.util
import os
import unittest
from datetime import date

from daily_report import plan_session_for

_spec = importlib.util.spec_from_file_location(
    "garmin_activities", os.path.join(os.path.dirname(os.path.abspath(__file__)), "garmin-activities.py"))
ga = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ga)

DAY = date(2026, 12, 22)


def title(text):
    return {"type": "title", "title": [{"plain_text": text}]}


def select(name):
    return {"type": "select", "select": {"name": name} if name else None}


def session(page_id="s1", name="Tempo 25'", tipo="Tempo", estado="Planificada", linked=()):
    return {"id": page_id, "properties": {
        "Sesión": title(name), "Tipo": select(tipo), "Estado": select(estado),
        "Fecha": {"type": "date", "date": {"start": DAY.isoformat()}},
        "Actividad": {"type": "relation", "relation": [{"id": i} for i in linked]},
    }}


def activity_page(page_id, name):
    return {"id": page_id, "properties": {"Activity Name": title(name)}}


class FakeNotion:
    def __init__(self, sessions, activities):
        self._sessions = {s["id"]: s for s in sessions}
        self._activities = activities  # id de página -> nombre
        self.data_sources = self
        self.pages = self

    def query(self, **kwargs):
        return {"results": list(self._sessions.values())}

    def retrieve(self, page_id):
        return activity_page(page_id, self._activities[page_id])

    def update(self, page_id, properties):
        props = self._sessions[page_id]["properties"]
        props["Actividad"]["relation"] = properties["Actividad"]["relation"]
        props["Estado"]["select"] = properties["Estado"]["select"]

    def linked(self, page_id="s1"):
        return [r["id"] for r in self._sessions[page_id]["properties"]["Actividad"]["relation"]]

    def estado(self, page_id="s1"):
        return self._sessions[page_id]["properties"]["Estado"]["select"]["name"]


NAMES = {"rodaje": "R - 4km Z0", "tempo": "T - 25' Z3", "libre": "Madrid Running", "gym": "Fuerza"}


def sync(client, page_id, activity_type="Running"):
    activity = {"activityName": NAMES[page_id], "startTimeGMT": "2026-12-22 07:00:00"}
    ga.link_plan_session(client, page_id, activity, activity_type)


class LinkPlanSessionTest(unittest.TestCase):
    def test_22_12_primero_el_rodaje_y_despues_el_tempo(self):
        client = FakeNotion([session()], NAMES)
        sync(client, "rodaje")
        self.assertEqual(client.linked(), ["rodaje"])  # aún no hay otra: como antes
        sync(client, "tempo")
        self.assertEqual(client.linked(), ["tempo"])
        self.assertEqual(client.estado(), "Hecha")
        sync(client, "rodaje")  # las siguientes sincronizaciones no lo deshacen
        sync(client, "tempo")
        self.assertEqual(client.linked(), ["tempo"])

    def test_manda_el_prefijo_de_la_sesion_sobre_su_tipo(self):
        client = FakeNotion([session(name="R - Activación", tipo="Tempo", linked=["tempo"], estado="Hecha")], NAMES)
        sync(client, "rodaje")
        self.assertEqual(client.linked(), ["rodaje"])

    def test_varias_sesiones_el_mismo_dia(self):
        client = FakeNotion([session(), session("s2", "R - Suave", "Rodaje")], NAMES)
        sync(client, "rodaje")
        self.assertEqual((client.linked("s1"), client.linked("s2")), ([], ["rodaje"]))
        sync(client, "rodaje")
        self.assertEqual(client.linked("s1"), [])
        sync(client, "tempo")
        self.assertEqual(client.linked("s1"), ["tempo"])

    def test_no_toca_modificada_ni_saltada(self):
        for estado in ("Modificada", "Saltada"):
            for linked in ([], ["rodaje"]):
                client = FakeNotion([session(estado=estado, linked=linked)], NAMES)
                sync(client, "tempo")
                self.assertEqual((client.linked(), client.estado()), (linked, estado))

    def test_no_toca_un_enlace_que_ya_coincide(self):
        client = FakeNotion([session(estado="Hecha", linked=["otro"])], {**NAMES, "otro": "T - 20' Z3"})
        sync(client, "tempo")
        self.assertEqual(client.linked(), ["otro"])

    def test_sin_coincidencia_se_enlaza_la_primera_que_llega(self):
        client = FakeNotion([session()], NAMES)
        sync(client, "libre")
        sync(client, "rodaje")
        self.assertEqual(client.linked(), ["libre"])

    def test_gimnasio(self):
        client = FakeNotion([session(name="Pierna", tipo="Gimnasio")], NAMES)
        sync(client, "tempo")
        self.assertEqual(client.linked(), [])
        sync(client, "gym", "Strength")
        self.assertEqual(client.linked(), ["gym"])


class PlanSessionForTest(unittest.TestCase):
    rodaje = activity_page("rodaje", NAMES["rodaje"])
    tempo = activity_page("tempo", NAMES["tempo"])

    def find(self, plan, page, runs):
        found, enlazada = plan_session_for(plan, page, DAY, runs)
        return (found or {}).get("id"), enlazada

    def test_el_rodaje_previo_no_usa_la_sesion_del_tempo(self):
        runs = [self.rodaje, self.tempo]
        for linked in (["tempo"], []):
            plan = [session(linked=linked)]
            self.assertEqual(self.find(plan, self.rodaje, runs), (None, False))
            self.assertEqual(self.find(plan, self.tempo, runs), ("s1", bool(linked)))

    def test_una_carrera_sola_se_compara_con_la_sesion_libre_del_dia(self):
        self.assertEqual(self.find([session(estado="Modificada")], self.rodaje, [self.rodaje]), ("s1", False))


if __name__ == "__main__":
    unittest.main()
