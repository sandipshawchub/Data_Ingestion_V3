from sqlalchemy import Integer, String, Numeric, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.db import Base


class AssetInterface(Base):
    __tablename__ = "asset_interfaces"

    interface_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.asset_id"))
    port_name: Mapped[str | None] = mapped_column(String(100))
    mac_address: Mapped[str | None] = mapped_column(String(50))
    mtu_size: Mapped[int | None] = mapped_column(Integer)
    admin_state: Mapped[str | None] = mapped_column(String(20))
    oper_state: Mapped[str | None] = mapped_column(String(20))
    speed_mbps: Mapped[float | None] = mapped_column(Numeric(8, 2))


class Circuit(Base):
    __tablename__ = "circuits"

    circuit_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.project_id"))
    provider_name: Mapped[str | None] = mapped_column(String(100))
    transport_type: Mapped[str | None] = mapped_column(String(100))
    bandwidth_mbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    upload_mbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    download_mbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    sla_class: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class CircuitEndpoint(Base):
    __tablename__ = "circuit_endpoints"

    circuit_endpoint_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    circuit_id: Mapped[int | None] = mapped_column(ForeignKey("circuits.circuit_id"))
    site_location_id: Mapped[int | None] = mapped_column(ForeignKey("site_locations.site_location_id"))
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.asset_id"))
    endpoint_role: Mapped[str | None] = mapped_column(String(50))


class NetworkLink(Base):
    __tablename__ = "network_links"

    link_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    a_interface_id: Mapped[int | None] = mapped_column(ForeignKey("asset_interfaces.interface_id"))
    b_interface_id: Mapped[int | None] = mapped_column(ForeignKey("asset_interfaces.interface_id"))
    link_capacity_mbps: Mapped[float | None] = mapped_column(Numeric(8, 2))
    protocol_type: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
