# Gaps & Edge Cases

A systematic analysis of scenarios that could break or produce incorrect results in the upload pipeline.
Organised by layer: Data Quality → Project Resolution → Ingestion Pipeline → Schema → UI.

---

## 1. Data Quality Gaps

No open gaps in this layer.

---

## 2. Project Resolution Gaps

No open gaps in this layer.

---

## 3. Ingestion Pipeline Gaps

No open gaps in this layer.

---

## 4. Schema / DDL Gaps

### 4.2 A site can have multiple addresses
- `site_locations` is the join table between `sites` and `addresses`. A single site can have multiple `site_locations` rows, each pointing to a different `address_id`.
- This is supported by design — no schema change needed.
- **Implication for uploads:** When a file contains multiple address rows for the same site, each address produces a separate `site_locations` row with its own `location_key`.

---

## 5. UI / Interface Gaps

No open gaps in this layer.

---

## 6. Messy File / Real-World Data Gaps

No open gaps in this layer.

---

## Summary Table

| # | Gap | Severity | Layer |
|---|---|---|---|
| 4.2 | Site with multiple addresses — supported by design via `site_locations` | Info | Schema |
