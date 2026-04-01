"""
AI asset classifier — IT-infrastructure-aware classification.
Uses domain knowledge first, product_models lookup second, LLM fallback third.
"""
import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from rapidfuzz import fuzz, process

from backend.app.models.catalog import ProductModel, NameMapping
from backend.app.core.settings import settings

# ---------------------------------------------------------------------------
# Domain knowledge: well-known model patterns → asset_type
# ---------------------------------------------------------------------------
DOMAIN_RULES: list[tuple[re.Pattern, str]] = [
    # Cisco switches
    (re.compile(r"catalyst\s*\d|c\d{4}[a-z]?-[a-z]|nexus\s*\d|ws-c\d", re.I), "switch"),
    # Cisco routers
    (re.compile(r"\basr\s*\d|\bisr\s*\d|\bcrs\b|\bncs\s*\d|asr\d{4}", re.I), "router"),
    # Meraki / wifi APs
    (re.compile(r"meraki\s*mr|meraki\s*cw|aironet|ap\s*\d{3,4}|aruba\s*\d{3}", re.I), "wifi"),
    # Cradlepoint / FWA
    (re.compile(r"cradlepoint|ibr\d{3,4}|e\d{3}-\d|r\d{3,4}-[a-z]", re.I), "fwa"),
    # Palo Alto / Fortinet / Check Point — security
    (re.compile(r"palo\s*alto|pa-\d{3,4}|fortinet|fortigate|fg-\d|checkpoint|cp-\d", re.I), "security"),
    # Mobile / handsets
    (re.compile(r"\biphone\b|\bipad\b|\bandroid\b|\bsamsung\s*galaxy\b|\bpixel\s*\d", re.I), "mobile"),
    # IoT
    (re.compile(r"\biot\b|\bsensor\b|\bbeacon\b|\btracker\b|\bgateway.*iot", re.I), "iot"),
    # Edge compute
    (re.compile(r"edge\s*compute|nvidia\s*jetson|intel\s*nuc|raspberry\s*pi", re.I), "edge_compute"),
    # DAS
    (re.compile(r"\bdas\b|distributed\s*antenna|neutral\s*host", re.I), "das"),
    # Juniper routers/switches
    (re.compile(r"juniper\s*mx|juniper\s*ex|juniper\s*qfx|juniper\s*srx", re.I), "router"),
    (re.compile(r"\bex\d{4}\b|\bqfx\d{4}\b", re.I), "switch"),
    (re.compile(r"\bmx\d{3,4}\b|\bsrx\d{3,4}\b", re.I), "router"),
]


def _domain_classify(text: str) -> str | None:
    """Apply domain rules to free text. Returns asset_type or None."""
    for pattern, asset_type in DOMAIN_RULES:
        if pattern.search(text):
            return asset_type
    return None


async def _lookup_product_model(
    text: str, session: AsyncSession
) -> tuple[ProductModel | None, float]:
    """Fuzzy search product_models. Returns (model, confidence)."""
    result = await session.execute(select(ProductModel))
    models = result.scalars().all()
    if not models:
        return None, 0.0

    candidates = {m.model_key: m for m in models}
    # Also index by canonical_name and model
    for m in models:
        if m.canonical_name:
            candidates[m.canonical_name] = m
        if m.model:
            candidates[m.model] = m

    match = process.extractOne(text, list(candidates.keys()), scorer=fuzz.token_set_ratio)
    if match and match[1] >= 70:
        confidence = match[1] / 100.0
        return candidates[match[0]], confidence
    return None, 0.0


async def _llm_classify(text: str) -> tuple[str | None, float, str]:
    """
    Call OpenAI to classify the asset type.
    Returns (asset_type, confidence, explanation).
    """
    if not settings.openai_api_key:
        return None, 0.0, "OpenAI API key not configured"

    from openai import AsyncOpenAI
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    valid_types = (
        "switch, router, wifi, fwa, security, mobile, iot, edge_compute, das, device_generic"
    )
    prompt = (
        f"You are an expert IT infrastructure engineer. "
        f"Classify the following device into exactly one of these asset types: {valid_types}.\n"
        f"Device description: {text}\n"
        f"Respond with JSON: {{\"asset_type\": \"<type>\", \"confidence\": <0.0-1.0>, "
        f"\"explanation\": \"<one sentence>\"}}"
    )

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"},
        )
        import json
        data = json.loads(response.choices[0].message.content)
        return (
            data.get("asset_type"),
            float(data.get("confidence", 0.0)),
            data.get("explanation", ""),
        )
    except Exception as e:
        return None, 0.0, f"LLM error: {e}"


async def classify_asset(
    row: dict,
    session: AsyncSession,
    project_id: int | None = None,
) -> dict:
    """
    Classify a single asset row.
    Returns:
    {
        asset_type, confidence, source, explanation,
        model_key, vendor_name, make, model,
        action: "auto_accept" | "prompt_user" | "device_generic"
    }
    """
    # Build identifying text from available columns
    parts = [
        row.get("vendor_name", ""),
        row.get("make", ""),
        row.get("model", ""),
        row.get("serial_number", ""),
    ]
    text = " ".join(p for p in parts if p and str(p).strip()).strip()

    if not text:
        return {
            "asset_type": "device_generic",
            "confidence": 0.0,
            "source": "fallback",
            "explanation": "No identifying text available",
            "action": "device_generic",
        }

    # Check name_mappings cache first
    if project_id:
        cached = await session.execute(
            select(NameMapping).where(
                NameMapping.project_id == project_id,
                func.lower(NameMapping.raw_asset_text) == text.lower(),
            )
        )
        cached_row = cached.scalars().first()
        if cached_row and cached_row.confidence is not None:
            confidence = float(cached_row.confidence)
            asset_type = row.get("asset_type") or "device_generic"
            return {
                "asset_type": asset_type,
                "confidence": confidence,
                "source": "cache",
                "explanation": cached_row.notes or "Cached result",
                "model_key": cached_row.model_key,
                "action": _action(confidence),
            }

    # Step 1: domain knowledge
    domain_type = _domain_classify(text)
    if domain_type:
        return {
            "asset_type": domain_type,
            "confidence": 0.95,
            "source": "domain_knowledge",
            "explanation": f"Matched domain rule for '{text}'",
            "action": "auto_accept",
        }

    # Step 2: product_models lookup
    pm, pm_confidence = await _lookup_product_model(text, session)
    if pm and pm_confidence >= 0.70:
        # Infer asset_type from product family name using domain rules
        inferred = _domain_classify(f"{pm.vendor or ''} {pm.product_family or ''} {pm.model or ''}")
        asset_type = inferred or "device_generic"
        return {
            "asset_type": asset_type,
            "confidence": pm_confidence,
            "source": "product_models",
            "explanation": f"Matched product model '{pm.canonical_name or pm.model_key}'",
            "model_key": pm.model_key,
            "vendor_name": pm.vendor,
            "model": pm.model,
            "action": _action(pm_confidence),
        }

    # Step 3: LLM fallback
    llm_type, llm_confidence, explanation = await _llm_classify(text)
    if llm_type:
        return {
            "asset_type": llm_type,
            "confidence": llm_confidence,
            "source": "llm",
            "explanation": explanation,
            "action": _action(llm_confidence),
        }

    # Final fallback
    return {
        "asset_type": "device_generic",
        "confidence": 0.0,
        "source": "fallback",
        "explanation": "Could not classify — routed to device_generic",
        "action": "device_generic",
    }


def _action(confidence: float) -> str:
    if confidence >= settings.ai_confidence_auto:
        return "auto_accept"
    if confidence >= settings.ai_confidence_prompt:
        return "prompt_user"
    return "device_generic"


async def detect_asset_type_conflict(row: dict) -> tuple[bool, str]:
    """
    Check if asset_type in row conflicts with the extension columns present.
    Returns (has_conflict, explanation).
    """
    asset_type = row.get("asset_type", "").lower() if row.get("asset_type") else ""
    if not asset_type:
        return False, ""

    # Map asset_type → its extension columns
    EXTENSION_COLS: dict[str, set[str]] = {
        "switch": {"port_count", "number_of_ports", "l3_switch", "managed_switch",
                   "number_of_vlans", "switch_placement", "switching_capacity_gbps"},
        "router": {"protocols_configured", "routing_capacity_gbps", "bgp_session_count",
                   "sdwan_support_flag", "router_role", "number_of_vrf", "tunnels"},
        "wifi": {"ssid", "coverage_area_sqft", "max_clients_supported",
                 "wifi_technology", "wifi_type", "wips_enabled"},
        "fwa": {"carrier_name", "radio_sim_type", "antenna_placement", "antenna_type",
                "frequency_band", "radio_tower_id", "throughput_mbps"},
        "security": {"appliance_type", "appliance_category", "inspection_throughput_gbps",
                     "license_expiry_date"},
        "mobile": {"imei", "meid", "phone_no", "mdm_enrollment_flag", "last_mdm_sync_date"},
        "iot": {"connectivity_type", "telemetry_frequency", "edge_processing_flag"},
        "edge_compute": {"gpu_enabled_flag", "inference_capacity", "workload_type",
                         "cpu_type", "memory_type", "cloud_provider"},
        "das": {"number_of_radios", "mocn_radio", "neutral_host", "number_of_providers"},
    }

    present_cols = {k for k, v in row.items() if v is not None and str(v).strip()}
    declared_cols = EXTENSION_COLS.get(asset_type, set())

    # Check if columns from a DIFFERENT extension type are present
    for other_type, other_cols in EXTENSION_COLS.items():
        if other_type == asset_type:
            continue
        overlap = present_cols & other_cols
        if overlap:
            return True, (
                f"asset_type is '{asset_type}' but columns from '{other_type}' "
                f"are also present: {overlap}"
            )

    return False, ""
