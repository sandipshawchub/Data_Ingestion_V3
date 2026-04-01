from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.app.db import get_db
from backend.app.models.governance import HoldingCompany, Customer, Org, Project
from backend.app.schemas.scope import HoldingCompanyOut, CustomerOut, OrgOut, ProjectOut

router = APIRouter()


@router.get("/holding-companies", response_model=list[HoldingCompanyOut])
async def get_holding_companies(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(HoldingCompany).order_by(HoldingCompany.holding_company_name)
    )
    return result.scalars().all()


@router.get("/customers", response_model=list[CustomerOut])
async def get_customers(
    holding_company_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    q = select(Customer).order_by(Customer.customer_name)
    if holding_company_id is not None:
        q = q.where(Customer.holding_company_id == holding_company_id)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/orgs", response_model=list[OrgOut])
async def get_orgs(
    customer_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    q = select(Org).order_by(Org.org_name)
    if customer_id is not None:
        q = q.where(Org.customer_id == customer_id)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/projects", response_model=list[ProjectOut])
async def get_projects(
    org_id: int | None = Query(None),
    customer_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    q = select(Project).order_by(Project.project_name)
    if org_id is not None:
        q = q.where(Project.org_id == org_id)
    elif customer_id is not None:
        q = q.where(Project.customer_id == customer_id)
    result = await db.execute(q)
    return result.scalars().all()


# ── Create endpoints (used by scope resolution UI) ───────────────────────────
from fastapi import HTTPException
from pydantic import BaseModel


class HoldingCompanyCreate(BaseModel):
    holding_company_name: str
    holding_company_type: str | None = None
    region: str | None = None


class CustomerCreate(BaseModel):
    customer_name: str
    holding_company_id: int | None = None
    industry: str | None = None
    customer_segment: str | None = None


class OrgCreate(BaseModel):
    org_name: str
    customer_id: int | None = None
    org_type: str | None = None


class ProjectCreate(BaseModel):
    project_name: str
    org_id: int | None = None
    customer_id: int | None = None
    status: str = "active"


@router.post("/holding-companies", response_model=HoldingCompanyOut, status_code=201)
async def create_holding_company(body: HoldingCompanyCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(HoldingCompany).where(HoldingCompany.holding_company_name == body.holding_company_name)
    )
    if existing.scalars().first():
        raise HTTPException(status_code=409, detail=f"Holding company '{body.holding_company_name}' already exists")
    hc = HoldingCompany(**body.model_dump())
    db.add(hc)
    await db.commit()
    await db.refresh(hc)
    return hc


@router.post("/customers", response_model=CustomerOut, status_code=201)
async def create_customer(body: CustomerCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(Customer).where(Customer.customer_name == body.customer_name)
    )
    if existing.scalars().first():
        raise HTTPException(status_code=409, detail=f"Customer '{body.customer_name}' already exists")
    cust = Customer(**body.model_dump())
    db.add(cust)
    await db.commit()
    await db.refresh(cust)
    return cust


@router.post("/orgs", response_model=OrgOut, status_code=201)
async def create_org(body: OrgCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(Org).where(Org.org_name == body.org_name, Org.customer_id == body.customer_id)
    )
    if existing.scalars().first():
        raise HTTPException(status_code=409, detail=f"Org '{body.org_name}' already exists under this customer")
    org = Org(**body.model_dump())
    db.add(org)
    await db.commit()
    await db.refresh(org)
    return org


@router.post("/projects", response_model=ProjectOut, status_code=201)
async def create_project(body: ProjectCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(Project).where(Project.project_name == body.project_name, Project.org_id == body.org_id)
    )
    if existing.scalars().first():
        raise HTTPException(status_code=409, detail=f"Project '{body.project_name}' already exists under this org")
    proj = Project(**body.model_dump())
    db.add(proj)
    await db.commit()
    await db.refresh(proj)
    return proj
