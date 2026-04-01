from sqlalchemy import Integer, String, DateTime, func, CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db import Base


class HoldingCompany(Base):
    __tablename__ = "holding_companies"

    holding_company_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    holding_company_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    holding_company_type: Mapped[str | None] = mapped_column(String(100))
    type: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class BillingProfile(Base):
    __tablename__ = "billing_profiles"

    billing_profile_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    default_currency: Mapped[str | None] = mapped_column(String(10), default="USD")
    payment_terms: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    holding_company_id: Mapped[int | None] = mapped_column(ForeignKey("holding_companies.holding_company_id"))
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[str | None] = mapped_column(String(100))
    customer_segment: Mapped[str | None] = mapped_column(String(100))
    vertical_classification: Mapped[str | None] = mapped_column(String(100))
    revenue_band: Mapped[str | None] = mapped_column(String(50))
    billing_profile_id: Mapped[int | None] = mapped_column(ForeignKey("billing_profiles.billing_profile_id"))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Org(Base):
    __tablename__ = "orgs"

    org_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.customer_id"))
    org_name: Mapped[str] = mapped_column(String(255), nullable=False)
    org_type: Mapped[str | None] = mapped_column(String(100))
    fcc_frn: Mapped[str | None] = mapped_column(String(50))
    regulatory_id: Mapped[str | None] = mapped_column(String(100))
    country: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("status IN ('active','inactive','archived','draft')", name="projects_status_check"),
    )

    project_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("orgs.org_id"))
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.customer_id"))
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str | None] = mapped_column(String(50), default="active")
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    created_by: Mapped[str | None] = mapped_column(String(255))


class ProjectPlan(Base):
    __tablename__ = "project_plan"

    project_plan_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_task: Mapped[str | None] = mapped_column(String(500))
    task_start_date: Mapped[DateTime | None] = mapped_column(DateTime)
    task_end_date: Mapped[DateTime | None] = mapped_column(DateTime)
    task_complete_percentage: Mapped[int | None] = mapped_column(Integer, default=0)
    rag_status: Mapped[str | None] = mapped_column(String(20))
    task_owner: Mapped[str | None] = mapped_column(String(255))


class ProjectAI(Base):
    __tablename__ = "projects_ai"

    project_ai_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.project_id"))
    project_objectives: Mapped[str | None] = mapped_column(String)
    project_manager_name: Mapped[str | None] = mapped_column(String(255))
    project_plan_id: Mapped[int | None] = mapped_column(ForeignKey("project_plan.project_plan_id"))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    created_by: Mapped[str | None] = mapped_column(String(255))
