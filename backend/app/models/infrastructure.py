from sqlalchemy import Integer, String, DateTime, Boolean, Numeric, UniqueConstraint, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.db import Base


class Address(Base):
    __tablename__ = "addresses"

    address_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    street_line1: Mapped[str | None] = mapped_column(String(255))
    street_line2: Mapped[str | None] = mapped_column(String(255))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(100))
    zip_code: Mapped[str | None] = mapped_column(String(20))
    country: Mapped[str | None] = mapped_column(String(100))
    geo_latitude: Mapped[float | None] = mapped_column(Numeric(10, 8))
    geo_longitude: Mapped[float | None] = mapped_column(Numeric(11, 8))
    normalized_key: Mapped[str | None] = mapped_column(String(500), unique=True)
    validation_score: Mapped[float | None] = mapped_column(Numeric(3, 2))
    validated_at: Mapped[DateTime | None] = mapped_column(DateTime)
    validated_by: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Site(Base):
    __tablename__ = "sites"
    __table_args__ = (UniqueConstraint("project_id", "facility_name"),)

    site_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.project_id"))
    external_site_id: Mapped[str | None] = mapped_column(String(100))
    facility_name: Mapped[str] = mapped_column(String(255), nullable=False)
    site_name: Mapped[str | None] = mapped_column(String(255))
    site_type: Mapped[str | None] = mapped_column(String(100))
    ownership_type: Mapped[str | None] = mapped_column(String(100))
    transformation_state: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_by: Mapped[str | None] = mapped_column(String(255))
    validated_by: Mapped[str | None] = mapped_column(String(255))


class SiteLocation(Base):
    __tablename__ = "site_locations"
    __table_args__ = (UniqueConstraint("site_id", "location_key"),)

    site_location_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.site_id"))
    address_id: Mapped[int | None] = mapped_column(ForeignKey("addresses.address_id"))
    location_key: Mapped[str] = mapped_column(String(255), nullable=False)
    address_validated: Mapped[bool | None] = mapped_column(Boolean, default=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_by: Mapped[str | None] = mapped_column(String(255))


class Building(Base):
    __tablename__ = "buildings"

    building_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_location_id: Mapped[int | None] = mapped_column(ForeignKey("site_locations.site_location_id"))
    building_label: Mapped[str | None] = mapped_column(String(100))
    floor_count: Mapped[int | None] = mapped_column(Integer)
    total_area_sqft: Mapped[float | None] = mapped_column(Numeric(10, 2))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Floor(Base):
    __tablename__ = "floors"

    floor_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[int | None] = mapped_column(ForeignKey("buildings.building_id"))
    floor_number: Mapped[int | None] = mapped_column(Integer)
    usable_area_sqft: Mapped[float | None] = mapped_column(Numeric(10, 2))


class Rack(Base):
    __tablename__ = "racks"

    rack_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    floor_id: Mapped[int | None] = mapped_column(ForeignKey("floors.floor_id"))
    rack_label: Mapped[str | None] = mapped_column(String(100))
    rack_type: Mapped[str | None] = mapped_column(String(100))
    power_capacity_kw: Mapped[float | None] = mapped_column(Numeric(8, 2))
    cooling_system_type: Mapped[str | None] = mapped_column(String(100))
