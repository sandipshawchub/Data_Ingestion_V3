from pydantic import BaseModel


class HoldingCompanyOut(BaseModel):
    holding_company_id: int
    holding_company_name: str
    holding_company_type: str | None = None
    region: str | None = None

    model_config = {"from_attributes": True}


class CustomerOut(BaseModel):
    customer_id: int
    customer_name: str
    industry: str | None = None
    customer_segment: str | None = None

    model_config = {"from_attributes": True}


class OrgOut(BaseModel):
    org_id: int
    org_name: str
    org_type: str | None = None

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    project_id: int
    project_name: str
    status: str | None = None

    model_config = {"from_attributes": True}
