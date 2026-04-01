from sqlalchemy import Integer, String, DateTime, Boolean, CheckConstraint, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.db import Base

ASSET_TYPES = ('switch', 'router', 'wifi', 'fwa', 'security',
               'mobile', 'iot', 'edge_compute', 'das', 'device_generic')


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint(
            "asset_type IN ('switch','router','wifi','fwa','security',"
            "'mobile','iot','edge_compute','das','device_generic')",
            name="assets_asset_type_check",
        ),
    )

    asset_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.project_id"))
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.site_id"))
    site_location_id: Mapped[int | None] = mapped_column(ForeignKey("site_locations.site_location_id"))
    rack_id: Mapped[int | None] = mapped_column(ForeignKey("racks.rack_id"))
    legacy_row_id: Mapped[str | None] = mapped_column(String(100))
    tower_id: Mapped[int | None] = mapped_column(ForeignKey("taxonomy_towers.tower_id"))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("taxonomy_categories.category_id"))
    sub_category_id: Mapped[int | None] = mapped_column(ForeignKey("taxonomy_sub_categories.sub_category_id"))
    asset_type: Mapped[str | None] = mapped_column(String(100))
    vendor_name: Mapped[str | None] = mapped_column(String(100))
    make: Mapped[str | None] = mapped_column(String(100))
    model: Mapped[str | None] = mapped_column(String(100))
    model_key: Mapped[str | None] = mapped_column(ForeignKey("product_models.model_key"))
    serial_number: Mapped[str | None] = mapped_column(String(100))
    lifecycle_state: Mapped[str | None] = mapped_column(String(50))
    support_status: Mapped[str | None] = mapped_column(String(50))
    transformation_flag: Mapped[bool | None] = mapped_column(Boolean, default=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_by: Mapped[str | None] = mapped_column(String(255))
