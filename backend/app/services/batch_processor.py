"""
Batch processor — full 24-step processing order.
Single transaction boundary. Upsert logic for all tables.
Extension table routing. asset_type change detection.
"""
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, text

from backend.app.models import (
    HoldingCompany, BillingProfile, Customer, Org, Project,
    Address, Site, SiteLocation, Building, Floor, Rack,
    ProductModel, TaxonomyTower, TaxonomyCategory, TaxonomySubCategory, NameMapping,
    Asset,
    AssetSwitch, AssetRouter, AssetWifi, AssetFwa, AssetSecurity,
    AssetMobile, AssetIot, AssetEdgeCompute, Das, DeviceGeneric,
    AssetInterface, Circuit, CircuitEndpoint, NetworkLink,
    IngestionRun,
)
from backend.app.services.validation import (
    check_mandatory, check_asset_upsert_key,
    detect_intra_batch_duplicates, coerce_row,
)
from backend.app.services.ai_classifier import classify_asset, detect_asset_type_conflict


# ---------------------------------------------------------------------------
# Extension table map: asset_type → (Model, column_set)
# ---------------------------------------------------------------------------
EXTENSION_MAP: dict[str, tuple] = {
    "switch":        (AssetSwitch,       {"port_count","number_of_ports","l3_switch","managed_switch","slot_id","number_of_vlans","switch_placement","switching_capacity_gbps","firmware_version"}),
    "router":        (AssetRouter,       {"slot_id","protocols_configured","routing_capacity_gbps","bgp_session_count","sdwan_support_flag","router_role","number_of_vrf","firmware_version","tunnels"}),
    "wifi":          (AssetWifi,         {"ssid","coverage_area_sqft","max_clients_supported","wifi_technology","wifi_type","mac_id","wips_enabled","coverage_area","firmware_version"}),
    "fwa":           (AssetFwa,          {"carrier_name","radio_sim_type","antenna_placement","antenna_type","frequency_band","radio_tower_id","number_of_wan_ports","number_lan_ports","wan_bandwidth","provider_managed","throughput_mbps","firmware_version"}),
    "security":      (AssetSecurity,     {"appliance_type","appliance_category","inspection_throughput_gbps","license_expiry_date","firmware_version"}),
    "mobile":        (AssetMobile,       {"imei","meid","os_type","phone_no","sim_type","rate_plan","plan_billing_type","mdm_enrollment_flag","last_mdm_sync_date"}),
    "iot":           (AssetIot,          {"connectivity_type","telemetry_frequency","edge_processing_flag","imei","meid","os_type","phone_no","sim_type","rate_plan","plan_billing_type","mdm_enrollment_flag","last_mdm_sync_date"}),
    "edge_compute":  (AssetEdgeCompute,  {"gpu_enabled_flag","inference_capacity","workload_type","cpu_type","memory_type","os_type","cloud_provider"}),
    "das":           (Das,               {"number_of_radios","inference_capacity","mocn_radio","neutral_host","number_of_providers","provider_names"}),
    "device_generic":(DeviceGeneric,     set()),
}


from backend.app.schemas.upload import PendingScope


async def _resolve_pending_scope(
    pending: PendingScope,
    scope_ids: dict,
    session: AsyncSession,
) -> tuple[dict, list[str]]:
    """
    Insert any pending scope entities (holding company → customer → org → project)
    within the current transaction. Returns updated scope_ids dict and any errors.
    """
    errors = []

    if pending.holding_company:
        hc, _ = await _upsert_simple(
            session, HoldingCompany, ["holding_company_name"],
            {k: v for k, v in pending.holding_company.model_dump().items() if v is not None},
        )
        scope_ids["holding_company_id"] = hc.holding_company_id

    if pending.customer:
        data = {k: v for k, v in pending.customer.model_dump().items() if v is not None}
        if scope_ids.get("holding_company_id"):
            data["holding_company_id"] = scope_ids["holding_company_id"]
        cust, _ = await _upsert_simple(session, Customer, ["customer_name"], data)
        scope_ids["customer_id"] = cust.customer_id

    if pending.org:
        data = {k: v for k, v in pending.org.model_dump().items() if v is not None}
        if scope_ids.get("customer_id"):
            data["customer_id"] = scope_ids["customer_id"]
        org, _ = await _upsert_simple(session, Org, ["org_name", "customer_id"], data)
        scope_ids["org_id"] = org.org_id

    if pending.project:
        data = {k: v for k, v in pending.project.model_dump().items() if v is not None}
        if scope_ids.get("org_id"):
            data["org_id"] = scope_ids["org_id"]
        if scope_ids.get("customer_id"):
            data["customer_id"] = scope_ids["customer_id"]
        proj, _ = await _upsert_simple(session, Project, ["project_name", "org_id"], data)
        scope_ids["project_id"] = proj.project_id

    if not scope_ids.get("project_id"):
        errors.append("project_id could not be resolved from pending scope")

    return scope_ids, errors
    return f"site-{site_id}-addr-{address_id if address_id is not None else 'null'}"


def _pick(row: dict, cols: set) -> dict:
    return {k: v for k, v in row.items() if k in cols and v is not None}


def _compute_location_key(site_id: int, address_id: int | None) -> str:
    return f"site-{site_id}-addr-{address_id if address_id is not None else 'null'}"


async def _upsert_simple(session: AsyncSession, model, unique_cols: list[str], data: dict):
    """Generic upsert: look up by unique_cols, update or insert."""
    filters = [getattr(model, c) == data[c] for c in unique_cols if c in data]
    if not filters:
        obj = model(**data)
        session.add(obj)
        await session.flush()
        return obj, "inserted"

    result = await session.execute(select(model).where(*filters))
    existing = result.scalars().first()
    if existing:
        for k, v in data.items():
            setattr(existing, k, v)
        await session.flush()
        return existing, "upserted"
    else:
        obj = model(**data)
        session.add(obj)
        await session.flush()
        return obj, "inserted"


async def _get_or_create(session: AsyncSession, model, unique_cols: list[str], data: dict):
    obj, action = await _upsert_simple(session, model, unique_cols, data)
    return obj, action


async def process_batch(
    rows: list[dict],
    project_id: int,
    session: AsyncSession,
    run_id: str,
    dry_run: bool = False,
    pending_scope: PendingScope | None = None,
) -> dict:
    """
    Process all rows in dependency order within a single transaction.
    pending_scope entities are inserted first within the same transaction.
    dry_run=True → validate only, no DB writes.
    Returns summary dict.
    """
    inserted = upserted = skipped = 0
    errors: list[dict] = []
    warnings: list[dict] = []

    # ── Resolve pending scope entities (same transaction) ───────────────────
    if pending_scope and not dry_run:
        scope_ids = {"project_id": project_id}
        scope_ids, scope_errors = await _resolve_pending_scope(pending_scope, scope_ids, session)
        if scope_errors:
            return {"run_id": run_id, "inserted": 0, "upserted": 0, "skipped": len(rows),
                    "errors": [{"row": 0, "reason": e} for e in scope_errors],
                    "warnings": [], "table_impact": {}}
        project_id = scope_ids["project_id"]

    # Per-table impact tracking: {table_name: {inserted, upserted, samples: [...]}}
    TABLE_ICONS = {
        "holding_companies": "🏢", "customers": "👤", "orgs": "🏗️", "projects": "📋",
        "billing_profiles": "💳", "addresses": "📍", "sites": "🏭", "site_locations": "📌",
        "buildings": "🏠", "floors": "🪜", "racks": "🗄️",
        "taxonomy_towers": "🗼", "taxonomy_categories": "📂", "taxonomy_sub_categories": "📁",
        "product_models": "📦", "name_mappings": "🔤",
        "assets": "💻", "asset_switch": "🔀", "asset_router": "🌐", "asset_wifi": "📶",
        "asset_fwa": "📡", "asset_security": "🔒", "asset_mobile": "📱", "asset_iot": "🔌",
        "asset_edge_compute": "⚡", "das": "📻", "device_generic": "🖥️",
        "asset_interfaces": "🔗", "circuits": "⚡", "circuit_endpoints": "🔌",
        "network_links": "🕸️",
    }
    table_impact: dict[str, dict] = {}

    def _track(table: str, action: str, sample: dict):
        if table not in table_impact:
            table_impact[table] = {
                "icon": TABLE_ICONS.get(table, "📋"),
                "inserted": 0, "upserted": 0, "samples": []
            }
        table_impact[table][action] += 1
        # Keep up to 5 sample rows per table
        if len(table_impact[table]["samples"]) < 3:
            # Only keep human-readable fields, drop IDs
            clean = {k: v for k, v in sample.items()
                     if v is not None and not k.endswith("_id") and k != "project_id"}
            if clean:
                table_impact[table]["samples"].append(clean)

    # Track IDs resolved in this batch (for FK cross-referencing)
    batch_ids: dict[str, dict] = {
        "addresses": {},      # normalized_key → address_id
        "sites": {},          # (project_id, facility_name) → site_id
        "site_locations": {}, # (site_id, location_key) → site_location_id
        "buildings": {},      # (site_location_id, building_label) → building_id
        "floors": {},         # (building_id, floor_number) → floor_id
        "racks": {},          # (floor_id, rack_label) → rack_id
        "assets": {},         # upsert_key → asset_id
        "circuits": {},       # row_index → circuit_id
        "interfaces": {},     # row_index → interface_id
        "failed_addresses": set(),  # normalized_keys that failed
    }

    def _err(row_num, row, reason):
        nonlocal skipped
        skipped += 1
        errors.append({
            "row": row_num,
            "legacy_row_id": row.get("legacy_row_id"),
            "serial_number": row.get("serial_number"),
            "facility_name": row.get("facility_name"),
            "reason": reason,
        })

    def _warn(row_num, msg):
        warnings.append({"row": row_num, "message": msg})

    # -----------------------------------------------------------------------
    # Intra-batch duplicate detection
    # -----------------------------------------------------------------------
    rows, dup_errors = detect_intra_batch_duplicates(rows, project_id)
    for e in dup_errors:
        errors.append({"row": 0, "legacy_row_id": None, "serial_number": None,
                       "facility_name": None, "reason": e})

    # -----------------------------------------------------------------------
    # Process each row through all 24 table stages
    # -----------------------------------------------------------------------
    for row_num, raw_row in enumerate(rows, start=1):
        row, coerce_errs, coerce_warns = coerce_row(raw_row, row_num)
        for w in coerce_warns:
            _warn(row_num, w)
        if coerce_errs:
            for e in coerce_errs:
                _err(row_num, row, e)
            continue

        # Inject resolved project_id
        row["project_id"] = project_id

        if dry_run:
            # Validate mandatory fields only
            asset_errs = check_asset_upsert_key(row, row_num)
            for e in asset_errs:
                _err(row_num, row, e)
            continue

        # --- 1. holding_companies ---
        if row.get("holding_company_name"):
            hc_data = _pick(row, {"holding_company_name","holding_company_type","type","region"})
            hc, action = await _upsert_simple(session, HoldingCompany, ["holding_company_name"], hc_data)
            row["holding_company_id"] = hc.holding_company_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("holding_companies", action, hc_data)

        # --- 2. billing_profiles ---
        if row.get("default_currency") or row.get("payment_terms"):
            bp_data = _pick(row, {"default_currency","payment_terms"})
            bp, action = await _upsert_simple(session, BillingProfile, ["default_currency","payment_terms"], bp_data)
            row["billing_profile_id"] = bp.billing_profile_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("billing_profiles", action, bp_data)

        # --- 3. customers ---
        if row.get("customer_name"):
            cust_data = _pick(row, {"customer_name","industry","customer_segment",
                                    "vertical_classification","revenue_band"})
            cust, action = await _upsert_simple(
                session, Customer, ["customer_name"],
                _pick(row, {"customer_name","holding_company_id","industry",
                            "customer_segment","vertical_classification","revenue_band","billing_profile_id"}),
            )
            row["customer_id"] = cust.customer_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("customers", action, cust_data)

        # --- 4. orgs ---
        if row.get("org_name"):
            org_data = _pick(row, {"org_name","org_type","fcc_frn","regulatory_id","country","region"})
            org, action = await _upsert_simple(
                session, Org, ["org_name","customer_id"],
                _pick(row, {"org_name","customer_id","org_type","fcc_frn",
                            "regulatory_id","country","region"}),
            )
            row["org_id"] = org.org_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("orgs", action, org_data)

        # --- 5. projects ---
        if row.get("project_name"):
            proj_data = _pick(row, {"project_name","status","created_by"})
            proj, action = await _upsert_simple(
                session, Project, ["project_name","org_id"],
                _pick(row, {"project_name","org_id","customer_id","status","created_by"}),
            )
            row["project_id"] = proj.project_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("projects", action, proj_data)

        # --- 8. addresses ---
        address_id = None
        normalized_key = None
        if row.get("street_line1") and row.get("city") and row.get("country"):
            normalized_key = "-".join([
                str(row.get("street_line1","")).lower().strip(),
                str(row.get("city","")).lower().strip(),
                str(row.get("country","")).lower().strip(),
                str(row.get("zip_code","")).lower().strip(),
            ])
            if normalized_key in batch_ids["failed_addresses"]:
                _err(row_num, row, f"Skipped — parent address insert failed (normalized_key={normalized_key})")
                continue
            if normalized_key in batch_ids["addresses"]:
                address_id = batch_ids["addresses"][normalized_key]
            else:
                try:
                    addr_data = _pick(row, {"street_line1","street_line2","city","state",
                                            "zip_code","country","geo_latitude","geo_longitude",
                                            "validation_score"})
                    addr_data["normalized_key"] = normalized_key
                    addr, action = await _upsert_simple(session, Address, ["normalized_key"], addr_data)
                    address_id = addr.address_id
                    batch_ids["addresses"][normalized_key] = address_id
                    inserted += (action == "inserted")
                    upserted += (action == "upserted")
                    track_addr = {k: v for k, v in addr_data.items() if k != "normalized_key"}
                    _track("addresses", action, track_addr)
                except Exception as e:
                    batch_ids["failed_addresses"].add(normalized_key)
                    _err(row_num, row, f"Address insert failed: {e}")
                    continue

        # --- 9-11. taxonomy ---
        if row.get("tower_name"):
            tower_data = _pick(row, {"tower_name"})
            tower, action = await _upsert_simple(
                session, TaxonomyTower, ["tower_name","project_id"],
                _pick(row, {"tower_name","project_id"}),
            )
            row["tower_id"] = tower.tower_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("taxonomy_towers", action, tower_data)

        if row.get("category_name") and row.get("tower_id"):
            cat_data = _pick(row, {"category_name"})
            cat, action = await _upsert_simple(
                session, TaxonomyCategory, ["category_name","tower_id"],
                _pick(row, {"category_name","tower_id"}),
            )
            row["category_id"] = cat.category_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("taxonomy_categories", action, cat_data)

        if row.get("sub_category_name") and row.get("category_id"):
            sub_data = _pick(row, {"sub_category_name"})
            sub, action = await _upsert_simple(
                session, TaxonomySubCategory, ["sub_category_name","category_id"],
                _pick(row, {"sub_category_name","category_id"}),
            )
            row["sub_category_id"] = sub.sub_category_id
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("taxonomy_sub_categories", action, sub_data)

        # --- 12. product_models ---
        if row.get("model_key"):
            pm_data = _pick(row, {"model_key","vendor","product_family","model","canonical_name",
                                  "os_family","end_of_sale_date","end_of_support_date"})
            pm, action = await _upsert_simple(session, ProductModel, ["model_key"], pm_data)
            inserted += (action == "inserted")
            upserted += (action == "upserted")
            _track("product_models", action, pm_data)

        # --- 14. sites ---
        site_id = None
        if row.get("facility_name"):
            site_key = (row["project_id"], row["facility_name"])
            if site_key in batch_ids["sites"]:
                site_id = batch_ids["sites"][site_key]
            else:
                site, action = await _upsert_simple(
                    session, Site, ["facility_name","project_id"],
                    _pick(row, {"facility_name","project_id","external_site_id","site_name",
                                "site_type","ownership_type","transformation_state",
                                "updated_by","validated_by"}),
                )
                site_id = site.site_id
                batch_ids["sites"][site_key] = site_id
                inserted += (action == "inserted")
                upserted += (action == "upserted")
                _track("sites", action, _pick(row, {"facility_name","external_site_id",
                                                    "site_name","site_type","ownership_type",
                                                    "transformation_state"}))
            row["site_id"] = site_id

        # --- 15. site_locations ---
        site_location_id = None
        if site_id is not None:
            location_key = _compute_location_key(site_id, address_id)
            sl_key = (site_id, location_key)
            if sl_key in batch_ids["site_locations"]:
                site_location_id = batch_ids["site_locations"][sl_key]
            else:
                sl, action = await _upsert_simple(
                    session, SiteLocation, ["site_id","location_key"],
                    {"site_id": site_id, "address_id": address_id,
                     "location_key": location_key,
                     "address_validated": row.get("address_validated", False),
                     "updated_by": row.get("updated_by")},
                )
                site_location_id = sl.site_location_id
                batch_ids["site_locations"][sl_key] = site_location_id
                inserted += (action == "inserted")
                upserted += (action == "upserted")
                _track("site_locations", action, {k: v for k, v in {
                    "facility_name": row.get("facility_name"),
                    "street_line1": row.get("street_line1"),
                    "city": row.get("city"),
                    "state": row.get("state"),
                    "zip_code": row.get("zip_code"),
                    "country": row.get("country"),
                    "address_validated": row.get("address_validated", False),
                }.items() if v is not None})
            row["site_location_id"] = site_location_id

        # --- 16. buildings ---
        building_id = None
        if site_location_id and row.get("building_label"):
            b_key = (site_location_id, row["building_label"])
            if b_key in batch_ids["buildings"]:
                building_id = batch_ids["buildings"][b_key]
            else:
                bld, action = await _upsert_simple(
                    session, Building, ["site_location_id","building_label"],
                    _pick(row, {"site_location_id","building_label","floor_count","total_area_sqft"}),
                )
                building_id = bld.building_id
                batch_ids["buildings"][b_key] = building_id
                inserted += (action == "inserted")
                upserted += (action == "upserted")
                _track("buildings", action, _pick(row, {"facility_name","building_label",
                                                        "floor_count","total_area_sqft"}))
            row["building_id"] = building_id

        # --- 17. floors ---
        floor_id = None
        if building_id and row.get("floor_number") is not None:
            f_key = (building_id, row["floor_number"])
            if f_key in batch_ids["floors"]:
                floor_id = batch_ids["floors"][f_key]
            else:
                fl, action = await _upsert_simple(
                    session, Floor, ["building_id","floor_number"],
                    _pick(row, {"building_id","floor_number","usable_area_sqft"}),
                )
                floor_id = fl.floor_id
                batch_ids["floors"][f_key] = floor_id
                inserted += (action == "inserted")
                upserted += (action == "upserted")
                _track("floors", action, _pick(row, {"facility_name","building_label",
                                                     "floor_number","usable_area_sqft"}))
            row["floor_id"] = floor_id

        # --- 18. racks ---
        rack_id = None
        if floor_id and row.get("rack_label"):
            r_key = (floor_id, row["rack_label"])
            if r_key in batch_ids["racks"]:
                rack_id = batch_ids["racks"][r_key]
            else:
                rack, action = await _upsert_simple(
                    session, Rack, ["floor_id","rack_label"],
                    _pick(row, {"floor_id","rack_label","rack_type",
                                "power_capacity_kw","cooling_system_type"}),
                )
                rack_id = rack.rack_id
                batch_ids["racks"][r_key] = rack_id
                inserted += (action == "inserted")
                upserted += (action == "upserted")
                _track("racks", action, _pick(row, {"facility_name","building_label",
                                                    "floor_number","rack_label","rack_type",
                                                    "power_capacity_kw","cooling_system_type"}))
            row["rack_id"] = rack_id

        # --- 19. assets ---
        asset_errs = check_asset_upsert_key(row, row_num)
        if asset_errs:
            for e in asset_errs:
                _err(row_num, row, e)
            continue

        # AI classification if needed
        asset_type = row.get("asset_type", "").lower().strip() if row.get("asset_type") else ""
        if not asset_type or asset_type not in EXTENSION_MAP:
            classification = await classify_asset(row, session, project_id)
            if classification["action"] == "prompt_user":
                # Surface as warning — caller (upload router) handles user confirmation
                _warn(row_num, f"AI classification: {classification['asset_type']} "
                               f"(confidence={classification['confidence']:.2f}) — {classification['explanation']}")
            asset_type = classification.get("asset_type", "device_generic")
            row["asset_type"] = asset_type
            if classification.get("model_key"):
                row.setdefault("model_key", classification["model_key"])
            if classification.get("vendor_name"):
                row.setdefault("vendor_name", classification["vendor_name"])
            if classification.get("model"):
                row.setdefault("model", classification["model"])

        # Conflict detection
        has_conflict, conflict_msg = await detect_asset_type_conflict(row)
        if has_conflict:
            _warn(row_num, f"asset_type conflict: {conflict_msg} — AI resolution required")

        # Determine upsert key
        legacy = row.get("legacy_row_id", "")
        serial = row.get("serial_number", "")
        if legacy and str(legacy).strip():
            upsert_key = ("legacy", project_id, str(legacy).strip())
        else:
            upsert_key = ("serial", str(serial).strip())

        # Check for asset_type change
        if upsert_key in batch_ids["assets"]:
            existing_asset_id = batch_ids["assets"][upsert_key]
        else:
            # Check DB
            existing_asset_id = None
            if legacy:
                res = await session.execute(
                    select(Asset).where(
                        Asset.project_id == project_id,
                        Asset.legacy_row_id == str(legacy).strip(),
                    )
                )
                existing = res.scalars().first()
                if existing:
                    existing_asset_id = existing.asset_id
                    if existing.asset_type and existing.asset_type != asset_type:
                        _warn(row_num,
                              f"asset_type changed from '{existing.asset_type}' to '{asset_type}' "
                              f"for asset legacy_row_id='{legacy}' — user confirmation required")
            elif serial:
                res = await session.execute(
                    select(Asset).where(Asset.serial_number == str(serial).strip())
                )
                existing = res.scalars().first()
                if existing:
                    existing_asset_id = existing.asset_id

        asset_data = _pick(row, {
            "project_id","site_id","site_location_id","rack_id","legacy_row_id",
            "tower_id","category_id","sub_category_id","asset_type","vendor_name",
            "make","model","model_key","serial_number","lifecycle_state",
            "support_status","transformation_flag","updated_by",
        })

        if existing_asset_id:
            res = await session.execute(select(Asset).where(Asset.asset_id == existing_asset_id))
            asset_obj = res.scalars().first()
            for k, v in asset_data.items():
                setattr(asset_obj, k, v)
            await session.flush()
            asset_id = existing_asset_id
            upserted += 1
            _track("assets", "upserted", {"asset_type": asset_type, "vendor_name": row.get("vendor_name"), "model": row.get("model"), "serial_number": row.get("serial_number"), "facility_name": row.get("facility_name")})
        else:
            asset_obj = Asset(**asset_data)
            session.add(asset_obj)
            await session.flush()
            asset_id = asset_obj.asset_id
            inserted += 1
            _track("assets", "inserted", {"asset_type": asset_type, "vendor_name": row.get("vendor_name"), "model": row.get("model"), "serial_number": row.get("serial_number"), "facility_name": row.get("facility_name")})

        batch_ids["assets"][upsert_key] = asset_id

        # --- 20. extension tables ---
        if asset_type in EXTENSION_MAP:
            ExtModel, ext_cols = EXTENSION_MAP[asset_type]
            ext_data = _pick(row, ext_cols)
            ext_data["asset_id"] = asset_id
            res = await session.execute(
                select(ExtModel).where(ExtModel.asset_id == asset_id)
            )
            existing_ext = res.scalars().first()
            # Build a rich sample combining asset identity + extension fields
            ext_sample = {
                "vendor": row.get("vendor_name") or row.get("make"),
                "model": row.get("model"),
                "serial_number": row.get("serial_number"),
            }
            ext_sample.update({k: v for k, v in ext_data.items() if k != "asset_id"})
            ext_sample = {k: v for k, v in ext_sample.items() if v is not None}
            if existing_ext:
                for k, v in ext_data.items():
                    setattr(existing_ext, k, v)
                _track(f"asset_{asset_type}", "upserted", ext_sample)
            else:
                session.add(ExtModel(**ext_data))
                _track(f"asset_{asset_type}", "inserted", ext_sample)
            await session.flush()

        # --- 13. name_mappings (after asset) ---
        if row.get("raw_asset_text"):
            nm_data = _pick(row, {"project_id","raw_asset_text","normalized_text",
                                  "model_key","confidence","notes"})
            await _upsert_simple(session, NameMapping, ["project_id","raw_asset_text"], nm_data)

        # --- 21. asset_interfaces ---
        if row.get("port_name") or row.get("mac_address"):
            iface_data = _pick(row, {"port_name","mac_address","mtu_size",
                                     "admin_state","oper_state","speed_mbps"})
            iface_data["asset_id"] = asset_id
            iface = AssetInterface(**iface_data)
            session.add(iface)
            await session.flush()
            batch_ids["interfaces"][row_num] = iface.interface_id
            _track("asset_interfaces", "inserted", {"port_name": iface_data.get("port_name"), "mac_address": iface_data.get("mac_address")})

        # --- 23. circuits ---
        if row.get("provider_name") or row.get("transport_type"):
            circ_data = _pick(row, {"project_id","provider_name","transport_type",
                                    "bandwidth_mbps","upload_mbps","download_mbps",
                                    "sla_class","status"})
            circ = Circuit(**circ_data)
            session.add(circ)
            await session.flush()
            batch_ids["circuits"][row_num] = circ.circuit_id
            inserted += 1
            _track("circuits", "inserted", {"provider_name": circ_data.get("provider_name"), "transport_type": circ_data.get("transport_type"), "bandwidth_mbps": circ_data.get("bandwidth_mbps")})

            # --- 24. circuit_endpoints ---
            if row_num in batch_ids["circuits"]:
                ce_data = {
                    "circuit_id": batch_ids["circuits"][row_num],
                    "site_location_id": site_location_id,
                    "asset_id": asset_id,
                    "endpoint_role": row.get("endpoint_role"),
                }
                session.add(CircuitEndpoint(**ce_data))
                await session.flush()

    return {
        "run_id": run_id,
        "inserted": inserted,
        "upserted": upserted,
        "skipped": skipped,
        "errors": errors,
        "warnings": warnings,
        "table_impact": table_impact,
    }
