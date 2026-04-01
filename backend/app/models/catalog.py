from sqlalchemy import Integer, String, DateTime, Numeric, Date, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.db import Base


class ProductModel(Base):
    __tablename__ = "product_models"

    model_key: Mapped[str] = mapped_column(String(255), primary_key=True)
    vendor: Mapped[str | None] = mapped_column(String(100))
    product_family: Mapped[str | None] = mapped_column(String(100))
    model: Mapped[str | None] = mapped_column(String(100))
    canonical_name: Mapped[str | None] = mapped_column(String(255))
    os_family: Mapped[str | None] = mapped_column(String(100))
    end_of_sale_date: Mapped[Date | None] = mapped_column(Date)
    end_of_support_date: Mapped[Date | None] = mapped_column(Date)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class TaxonomyTower(Base):
    __tablename__ = "taxonomy_towers"

    tower_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.project_id"))
    tower_name: Mapped[str] = mapped_column(String(255), nullable=False)


class TaxonomyCategory(Base):
    __tablename__ = "taxonomy_categories"

    category_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tower_id: Mapped[int | None] = mapped_column(ForeignKey("taxonomy_towers.tower_id"))
    category_name: Mapped[str] = mapped_column(String(255), nullable=False)


class TaxonomySubCategory(Base):
    __tablename__ = "taxonomy_sub_categories"

    sub_category_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("taxonomy_categories.category_id"))
    sub_category_name: Mapped[str] = mapped_column(String(255), nullable=False)


class NameMapping(Base):
    __tablename__ = "name_mappings"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.project_id"), primary_key=True)
    raw_asset_text: Mapped[str] = mapped_column(String(500), primary_key=True)
    normalized_text: Mapped[str | None] = mapped_column(String(500))
    model_key: Mapped[str | None] = mapped_column(ForeignKey("product_models.model_key"))
    confidence: Mapped[float | None] = mapped_column(Numeric(3, 2))
    notes: Mapped[str | None] = mapped_column(String)
