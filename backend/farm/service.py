"""Farm CRUD and dashboard aggregation on SQLite."""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from typing import Any

from backend.farm import catalog, db


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> date:
    return date.today()


def _area_totals(fields: list[dict[str, Any]]) -> dict[str, Any]:
    acres = 0.0
    by_unit: dict[str, float] = {}
    for field in fields:
        if field.get("area") is None:
            continue
        unit = (field.get("area_unit") or "acres").lower()
        by_unit[unit] = round(by_unit.get(unit, 0.0) + float(field["area"]), 4)
        acres += catalog.area_in_acres(field["area"], unit) or 0.0
    return {
        "acres": round(acres, 3),
        "hectares": round(acres / catalog.AREA_TO_ACRES["hectares"], 3),
        "by_unit": by_unit,
    }


class FarmService:
    def __init__(self, path: str | None = None) -> None:
        self.path = path
        db.init_db(path)

    def _conn(self):
        return db.connect(self.path)

    # ---------------- farmers / farms / fields ----------------

    def create_farmer(self, name: str, phone: str | None, language: str, location_name: str | None,
                      latitude: float | None, longitude: float | None) -> dict[str, Any]:
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Farmer name is required.")
        with self._conn() as conn:
            phone_value = (phone or "").strip() or None
            if phone_value:
                existing = db.one(conn, "SELECT * FROM farmers WHERE phone = ?", (phone_value,))
                if existing:
                    return existing
            cur = conn.execute(
                "INSERT INTO farmers (name, phone, language, location_name, latitude, longitude, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (clean_name, phone_value, language or "en", (location_name or "").strip() or None,
                 latitude, longitude, now_iso()),
            )
            return db.one(conn, "SELECT * FROM farmers WHERE id = ?", (cur.lastrowid,)) or {}

    def get_farmer(self, farmer_id: int) -> dict[str, Any] | None:
        with self._conn() as conn:
            return db.one(conn, "SELECT * FROM farmers WHERE id = ?", (farmer_id,))

    def list_farmers(self) -> list[dict[str, Any]]:
        with self._conn() as conn:
            return db.rows(conn, "SELECT * FROM farmers ORDER BY id")

    def create_farm(self, farmer_id: int, name: str, location_name: str | None,
                    latitude: float | None, longitude: float | None) -> dict[str, Any]:
        if not self.get_farmer(farmer_id):
            raise ValueError("Farmer not found.")
        if not (name or "").strip():
            raise ValueError("Farm name is required.")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO farms (farmer_id, name, location_name, latitude, longitude, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (farmer_id, name.strip(), (location_name or "").strip() or None,
                 latitude, longitude, now_iso()),
            )
            farm = db.one(conn, "SELECT * FROM farms WHERE id = ?", (cur.lastrowid,))
        # Keep the farmer profile location aligned with the first farm location.
        farmer = self.get_farmer(farmer_id) or {}
        if not farmer.get("location_name") and location_name:
            with self._conn() as conn:
                conn.execute(
                    "UPDATE farmers SET location_name = ?, latitude = COALESCE(?, latitude),"
                    " longitude = COALESCE(?, longitude) WHERE id = ?",
                    (location_name.strip(), latitude, longitude, farmer_id),
                )
        return farm or {}

    def list_farms(self, farmer_id: int) -> list[dict[str, Any]]:
        with self._conn() as conn:
            return db.rows(conn, "SELECT * FROM farms WHERE farmer_id = ? ORDER BY id", (farmer_id,))

    def update_farm(self, farm_id: int, **changes: Any) -> dict[str, Any]:
        allowed = {"name", "location_name", "latitude", "longitude"}
        fields = {k: v for k, v in changes.items() if k in allowed and v is not None}
        if not fields:
            return self._require("farms", farm_id)
        with self._conn() as conn:
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(f"UPDATE farms SET {sets} WHERE id = ?", (*fields.values(), farm_id))
        return self._require("farms", farm_id)

    def create_field(self, farm_id: int, name: str, area: float | None, area_unit: str,
                     soil_type: str | None, irrigation_method: str | None) -> dict[str, Any]:
        farm = self._require("farms", farm_id)
        if not (name or "").strip():
            raise ValueError("Field name is required.")
        if area is not None and area <= 0:
            raise ValueError("Field area must be positive.")
        if area_unit not in {"acres", "hectares", "guntas"}:
            raise ValueError("Area unit must be acres, hectares or guntas.")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO fields (farm_id, name, area, area_unit, soil_type, irrigation_method, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (farm["id"], name.strip(), area, area_unit,
                 (soil_type or "").strip() or None, (irrigation_method or "").strip() or None, now_iso()),
            )
            return db.one(conn, "SELECT * FROM fields WHERE id = ?", (cur.lastrowid,)) or {}

    def update_field(self, field_id: int, **changes: Any) -> dict[str, Any]:
        allowed = {"name", "area", "area_unit", "soil_type", "irrigation_method"}
        fields = {k: v for k, v in changes.items() if k in allowed and v is not None}
        if "area" in fields and fields["area"] is not None and float(fields["area"]) <= 0:
            raise ValueError("Field area must be positive.")
        self._require("fields", field_id)
        if fields:
            with self._conn() as conn:
                sets = ", ".join(f"{k} = ?" for k in fields)
                conn.execute(f"UPDATE fields SET {sets} WHERE id = ?", (*fields.values(), field_id))
        return self._require("fields", field_id)

    def list_fields(self, farmer_id: int) -> list[dict[str, Any]]:
        with self._conn() as conn:
            return db.rows(
                conn,
                "SELECT f.*, fa.name AS farm_name, fa.farmer_id AS farmer_id, fa.location_name AS farm_location"
                " FROM fields f JOIN farms fa ON fa.id = f.farm_id"
                " WHERE fa.farmer_id = ? ORDER BY f.id",
                (farmer_id,),
            )

    # ---------------- crop cycles ----------------

    def create_cycle(self, field_id: int, crop_name: str, variety: str | None, area: float | None,
                     area_unit: str | None, sowing_date: str, stage: str | None,
                     irrigation_method: str | None) -> dict[str, Any]:
        field = self._require("fields", field_id)
        crop = catalog.find_crop(crop_name)
        if not crop and not (crop_name or "").strip():
            raise ValueError("Crop name is required.")
        try:
            sowing = date.fromisoformat(sowing_date)
        except ValueError:
            raise ValueError("Sowing date must be YYYY-MM-DD.")
        if sowing > today():
            raise ValueError("Sowing date cannot be in the future.")
        chosen_stage = stage or "sowing"
        if chosen_stage not in catalog.stage_keys(crop["id"] if crop else None):
            chosen_stage = "sowing"
        unit = area_unit or field.get("area_unit") or "acres"
        if unit not in {"acres", "hectares", "guntas"}:
            raise ValueError("Area unit must be acres, hectares or guntas.")
        if area is not None and area <= 0:
            raise ValueError("Crop area must be positive.")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO crop_cycles (field_id, crop_name, crop_key, variety, area, area_unit,"
                " sowing_date, stage, irrigation_method, status, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)",
                (field_id, crop["name"] if crop else crop_name.strip(), crop["id"] if crop else None,
                 (variety or "").strip() or None, area, unit, sowing.isoformat(), chosen_stage,
                 (irrigation_method or field.get("irrigation_method") or "").strip() or None,
                 now_iso(), now_iso()),
            )
            cycle_id = cur.lastrowid
            conn.execute(
                "INSERT INTO stage_history (cycle_id, stage, observed_at, source, note, created_at)"
                " VALUES (?, ?, ?, 'registration', 'Initial stage at crop registration', ?)",
                (cycle_id, chosen_stage, sowing.isoformat(), now_iso()),
            )
            return db.one(conn, "SELECT * FROM crop_cycles WHERE id = ?", (cycle_id,)) or {}

    def update_cycle(self, cycle_id: int, **changes: Any) -> dict[str, Any]:
        allowed = {"variety", "area", "area_unit", "irrigation_method", "sowing_date"}
        fields = {k: v for k, v in changes.items() if k in allowed and v is not None}
        self._require("crop_cycles", cycle_id)
        if fields:
            fields["updated_at"] = now_iso()
            with self._conn() as conn:
                sets = ", ".join(f"{k} = ?" for k in fields)
                conn.execute(f"UPDATE crop_cycles SET {sets} WHERE id = ?", (*fields.values(), cycle_id))
        return self.get_cycle(cycle_id) or {}

    def archive_cycle(self, cycle_id: int) -> dict[str, Any]:
        self._require("crop_cycles", cycle_id)
        with self._conn() as conn:
            conn.execute(
                "UPDATE crop_cycles SET status = 'archived', updated_at = ? WHERE id = ?",
                (now_iso(), cycle_id),
            )
        return self.get_cycle(cycle_id) or {}

    def update_stage(self, cycle_id: int, stage: str, source: str = "manual",
                     note: str | None = None, observed_at: str | None = None) -> dict[str, Any]:
        cycle = self.get_cycle(cycle_id)
        if not cycle:
            raise ValueError("Crop not found.")
        if stage not in catalog.stage_keys(cycle.get("crop_key")):
            raise ValueError(f"Unknown stage '{stage}' for {cycle['crop_name']}.")
        observed = observed_at or today().isoformat()
        with self._conn() as conn:
            changed = conn.execute(
                "UPDATE crop_cycles SET stage = ?, updated_at = ? WHERE id = ?",
                (stage, now_iso(), cycle_id),
            ).rowcount
            if changed:
                conn.execute(
                    "INSERT INTO stage_history (cycle_id, stage, observed_at, source, note, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (cycle_id, stage, observed, source, note, now_iso()),
                )
        return self.get_cycle(cycle_id) or {}

    def get_cycle(self, cycle_id: int) -> dict[str, Any] | None:
        with self._conn() as conn:
            return db.one(
                conn,
                "SELECT c.*, f.name AS field_name, f.farm_id, f.area AS field_area,"
                " f.area_unit AS field_area_unit, f.soil_type, f.irrigation_method AS field_irrigation,"
                " fa.farmer_id, fa.name AS farm_name, fa.location_name AS farm_location,"
                " fa.latitude, fa.longitude, fm.language AS farmer_language"
                " FROM crop_cycles c JOIN fields f ON f.id = c.field_id"
                " JOIN farms fa ON fa.id = f.farm_id JOIN farmers fm ON fm.id = fa.farmer_id"
                " WHERE c.id = ?",
                (cycle_id,),
            )

    def list_cycles(self, farmer_id: int, include_archived: bool = False) -> list[dict[str, Any]]:
        where = "fa.farmer_id = ?" + ("" if include_archived else " AND c.status = 'active'")
        with self._conn() as conn:
            return db.rows(
                conn,
                "SELECT c.*, f.name AS field_name, f.farm_id, f.area AS field_area,"
                " f.area_unit AS field_area_unit, f.soil_type, f.irrigation_method AS field_irrigation,"
                " fa.name AS farm_name, fa.location_name AS farm_location, fa.latitude, fa.longitude,"
                " fa.farmer_id AS farmer_id, fm.language AS farmer_language"
                " FROM crop_cycles c JOIN fields f ON f.id = c.field_id"
                " JOIN farms fa ON fa.id = f.farm_id JOIN farmers fm ON fm.id = fa.farmer_id"
                f" WHERE {where} ORDER BY c.status, c.sowing_date DESC, c.id",
                (farmer_id,),
            )

    def stage_history(self, cycle_id: int) -> list[dict[str, Any]]:
        with self._conn() as conn:
            return db.rows(
                conn,
                "SELECT * FROM stage_history WHERE cycle_id = ? ORDER BY observed_at, id",
                (cycle_id,),
            )

    # ---------------- soil / observations ----------------

    def add_soil_record(self, field_id: int, soil_type: str | None, ph: float | None,
                        organic_carbon: float | None, nitrogen: float | None, phosphorus: float | None,
                        potassium: float | None, source: str, verification_status: str,
                        measured_at: str | None = None) -> dict[str, Any]:
        self._require("fields", field_id)
        if verification_status not in {"verified_lab", "farmer_reported", "estimated_geospatial"}:
            raise ValueError("verification_status must be verified_lab, farmer_reported or estimated_geospatial.")
        if ph is not None and not 0 <= ph <= 14:
            raise ValueError("Soil pH must be between 0 and 14.")
        if not (source or "").strip():
            raise ValueError("Soil record source is required.")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO soil_records (field_id, soil_type, ph, organic_carbon, nitrogen, phosphorus,"
                " potassium, source, verification_status, measured_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (field_id, soil_type, ph, organic_carbon, nitrogen, phosphorus, potassium,
                 source.strip(), verification_status, measured_at, now_iso()),
            )
            record = db.one(conn, "SELECT * FROM soil_records WHERE id = ?", (cur.lastrowid,)) or {}
        if soil_type:
            with self._conn() as conn:
                conn.execute(
                    "UPDATE fields SET soil_type = COALESCE(soil_type, ?) WHERE id = ?",
                    (soil_type, field_id),
                )
        return record

    def list_soil_records(self, field_id: int) -> list[dict[str, Any]]:
        with self._conn() as conn:
            return db.rows(
                conn,
                "SELECT * FROM soil_records WHERE field_id = ? ORDER BY COALESCE(measured_at, created_at) DESC",
                (field_id,),
            )

    def add_observation(self, farmer_id: int, field_id: int | None, cycle_id: int | None,
                        kind: str, note: str | None, image_path: str | None,
                        confidence: float | None, limitations: str | None,
                        language: str) -> dict[str, Any]:
        if cycle_id is not None and not self.get_cycle(cycle_id):
            raise ValueError("Crop not found.")
        if not (kind or "").strip():
            raise ValueError("Observation type is required.")
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO observations (farmer_id, field_id, cycle_id, kind, note, image_path,"
                " confidence, limitations, language, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (farmer_id, field_id, cycle_id, kind.strip(), note, image_path, confidence,
                 limitations, language or "en", now_iso()),
            )
            return db.one(conn, "SELECT * FROM observations WHERE id = ?", (cur.lastrowid,)) or {}

    def list_observations(self, farmer_id: int) -> list[dict[str, Any]]:
        with self._conn() as conn:
            return db.rows(
                conn,
                "SELECT * FROM observations WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 50",
                (farmer_id,),
            )

    # ---------------- recommendations / notifications ----------------

    def save_recommendation(self, farmer_id: int, field_id: int | None, cycle_id: int | None,
                            data: dict[str, Any], dedupe_key: str) -> dict[str, Any]:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO recommendations (farmer_id, field_id, cycle_id, category, title,"
                " action, reason, stage, weather_context, source_urls, confidence, valid_until,"
                " requires_confirmation, dedupe_key, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (farmer_id, field_id, cycle_id, data["category"], data["title"], data["action"],
                 data["reason"], data.get("stage"), data.get("weather_context"),
                 json.dumps(data.get("source_urls") or []), float(data.get("confidence", 0.5)),
                 data.get("valid_until"), 1 if data.get("requires_confirmation", True) else 0,
                 dedupe_key, now_iso()),
            )
            row = db.one(conn, "SELECT * FROM recommendations WHERE dedupe_key = ?", (dedupe_key,))
        if row:
            row["source_urls"] = json.loads(row["source_urls"] or "[]")
            row["requires_confirmation"] = bool(row["requires_confirmation"])
        return row or {}

    def list_recommendations(self, farmer_id: int, cycle_id: int | None = None,
                             limit: int = 50) -> list[dict[str, Any]]:
        sql = "SELECT * FROM recommendations WHERE farmer_id = ?"
        params: list[Any] = [farmer_id]
        if cycle_id is not None:
            sql += " AND cycle_id = ?"
            params.append(cycle_id)
        sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            result = db.rows(conn, sql, tuple(params))
        for row in result:
            row["source_urls"] = json.loads(row["source_urls"] or "[]")
            row["requires_confirmation"] = bool(row["requires_confirmation"])
        return result

    # ---------------- dashboard ----------------

    def overview(self, farmer_id: int) -> dict[str, Any]:
        farmer = self.get_farmer(farmer_id)
        if not farmer:
            raise ValueError("Farmer not found.")
        fields = self.list_fields(farmer_id)
        cycles = self.list_cycles(farmer_id)
        farms = self.list_farms(farmer_id)
        from backend.farm import intelligence

        cards = [intelligence.cycle_summary(cycle, fields) for cycle in cycles]
        upcoming = []
        for card in cards:
            upcoming.extend(card.get("upcoming_activities") or [])
        upcoming.sort(key=lambda item: item.get("date") or "9999-12-31")
        with self._conn() as conn:
            notifications = db.rows(
                conn,
                "SELECT * FROM notifications WHERE farmer_id = ? AND dismissed_at IS NULL"
                " ORDER BY created_at DESC LIMIT 50",
                (farmer_id,),
            )
        for item in notifications:
            item["source_urls"] = json.loads(item["source_urls"] or "[]")
        return {
            "farmer": farmer,
            "farms": farms,
            "fields": fields,
            "crops": cards,
            "total_area": _area_totals(fields),
            "upcoming_activities": upcoming[:12],
            "notifications": notifications,
            "recommendations": self.list_recommendations(farmer_id, limit=12),
        }

    def _require(self, table: str, row_id: int) -> dict[str, Any]:
        if table not in {"farmers", "farms", "fields", "crop_cycles"}:
            raise ValueError("Unknown table.")
        with self._conn() as conn:
            row = db.one(conn, f"SELECT * FROM {table} WHERE id = ?", (row_id,))
        if not row:
            raise ValueError(f"{table.replace('_', ' ').title()} not found.")
        return row


_service: FarmService | None = None
_service_path: str | None = None


def get_service() -> FarmService:
    global _service, _service_path
    path = str(db.db_path())
    if _service is None or _service_path != path:
        _service = FarmService(path)
        _service_path = path
    return _service


def new_notification_id() -> str:
    return "ntf_" + uuid.uuid4().hex[:12]
