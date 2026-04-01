from sqlalchemy import Integer, String, Boolean, Numeric, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.db import Base


class AssetSwitch(Base):
    __tablename__ = "asset_switch"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    port_count: Mapped[int | None] = mapped_column(Integer)
    number_of_ports: Mapped[int | None] = mapped_column(Integer)
    l3_switch: Mapped[bool | None] = mapped_column(Boolean)
    managed_switch: Mapped[bool | None] = mapped_column(Boolean)
    slot_id: Mapped[str | None] = mapped_column(String(50))
    number_of_vlans: Mapped[int | None] = mapped_column(Integer)
    switch_placement: Mapped[str | None] = mapped_column(String(100))
    switching_capacity_gbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    firmware_version: Mapped[str | None] = mapped_column(String(100))


class AssetRouter(Base):
    __tablename__ = "asset_router"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    slot_id: Mapped[str | None] = mapped_column(String(50))
    protocols_configured: Mapped[str | None] = mapped_column(Text)
    routing_capacity_gbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    bgp_session_count: Mapped[int | None] = mapped_column(Integer)
    sdwan_support_flag: Mapped[bool | None] = mapped_column(Boolean)
    router_role: Mapped[str | None] = mapped_column(String(100))
    number_of_vrf: Mapped[int | None] = mapped_column(Integer)
    firmware_version: Mapped[str | None] = mapped_column(String(100))
    tunnels: Mapped[int | None] = mapped_column(Integer)


class AssetWifi(Base):
    __tablename__ = "asset_wifi"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    ssid: Mapped[str | None] = mapped_column(String(100))
    coverage_area_sqft: Mapped[float | None] = mapped_column(Numeric(10, 2))
    max_clients_supported: Mapped[int | None] = mapped_column(Integer)
    wifi_technology: Mapped[str | None] = mapped_column(String(50))
    wifi_type: Mapped[str | None] = mapped_column(String(50))
    mac_id: Mapped[str | None] = mapped_column(String(50))
    wips_enabled: Mapped[bool | None] = mapped_column(Boolean)
    coverage_area: Mapped[str | None] = mapped_column(String(100))
    firmware_version: Mapped[str | None] = mapped_column(String(100))


class AssetFwa(Base):
    __tablename__ = "asset_fwa"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    carrier_name: Mapped[str | None] = mapped_column(String(100))
    radio_sim_type: Mapped[str | None] = mapped_column(String(50))
    antenna_placement: Mapped[str | None] = mapped_column(String(100))
    antenna_type: Mapped[str | None] = mapped_column(String(100))
    frequency_band: Mapped[str | None] = mapped_column(String(50))
    radio_tower_id: Mapped[str | None] = mapped_column(String(100))
    number_of_wan_ports: Mapped[int | None] = mapped_column(Integer)
    number_lan_ports: Mapped[int | None] = mapped_column(Integer)
    wan_bandwidth: Mapped[str | None] = mapped_column(String(50))
    provider_managed: Mapped[bool | None] = mapped_column(Boolean)
    throughput_mbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    firmware_version: Mapped[str | None] = mapped_column(String(100))


class AssetSecurity(Base):
    __tablename__ = "asset_security"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    appliance_type: Mapped[str | None] = mapped_column(String(100))
    appliance_category: Mapped[str | None] = mapped_column(String(100))
    inspection_throughput_gbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    license_expiry_date: Mapped[Date | None] = mapped_column(Date)
    firmware_version: Mapped[str | None] = mapped_column(String(100))


class AssetMobile(Base):
    __tablename__ = "asset_mobile"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    imei: Mapped[str | None] = mapped_column(String(50))
    meid: Mapped[str | None] = mapped_column(String(50))
    os_type: Mapped[str | None] = mapped_column(String(50))
    phone_no: Mapped[str | None] = mapped_column(String(20))
    sim_type: Mapped[str | None] = mapped_column(String(50))
    rate_plan: Mapped[str | None] = mapped_column(String(100))
    plan_billing_type: Mapped[str | None] = mapped_column(String(50))
    mdm_enrollment_flag: Mapped[bool | None] = mapped_column(Boolean)
    last_mdm_sync_date: Mapped[Date | None] = mapped_column(Date)


class AssetIot(Base):
    __tablename__ = "asset_iot"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    connectivity_type: Mapped[str | None] = mapped_column(String(100))
    telemetry_frequency: Mapped[str | None] = mapped_column(String(50))
    edge_processing_flag: Mapped[bool | None] = mapped_column(Boolean)
    imei: Mapped[str | None] = mapped_column(String(50))
    meid: Mapped[str | None] = mapped_column(String(50))
    os_type: Mapped[str | None] = mapped_column(String(50))
    phone_no: Mapped[str | None] = mapped_column(String(20))
    sim_type: Mapped[str | None] = mapped_column(String(50))
    rate_plan: Mapped[str | None] = mapped_column(String(100))
    plan_billing_type: Mapped[str | None] = mapped_column(String(50))
    mdm_enrollment_flag: Mapped[bool | None] = mapped_column(Boolean)
    last_mdm_sync_date: Mapped[Date | None] = mapped_column(Date)


class AssetEdgeCompute(Base):
    __tablename__ = "asset_edge_compute"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    gpu_enabled_flag: Mapped[bool | None] = mapped_column(Boolean)
    inference_capacity: Mapped[str | None] = mapped_column(String(100))
    workload_type: Mapped[str | None] = mapped_column(String(100))
    cpu_type: Mapped[str | None] = mapped_column(String(100))
    memory_type: Mapped[str | None] = mapped_column(String(100))
    os_type: Mapped[str | None] = mapped_column(String(50))
    cloud_provider: Mapped[str | None] = mapped_column(String(100))


class Das(Base):
    __tablename__ = "das"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
    number_of_radios: Mapped[int | None] = mapped_column(Integer)
    inference_capacity: Mapped[str | None] = mapped_column(String(100))
    mocn_radio: Mapped[bool | None] = mapped_column(Boolean)
    neutral_host: Mapped[bool | None] = mapped_column(Boolean)
    number_of_providers: Mapped[int | None] = mapped_column(Integer)
    provider_names: Mapped[str | None] = mapped_column(String)


class DeviceGeneric(Base):
    __tablename__ = "device_generic"
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.asset_id"), primary_key=True)
