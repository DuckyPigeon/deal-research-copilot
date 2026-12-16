
from pydantic import BaseModel, Field
from typing import Optional


class Source(BaseModel):
    url: str
    title: Optional[str] = None
    retrieved_at: Optional[str] = None


class ResearchClaim(BaseModel):
    claim: str
    source_urls: list[str] = Field(default_factory=list)
    verification_status: str = "unverified"


class CompanyProfile(BaseModel):
    company_name: str
    website: Optional[str] = None

    industry: Optional[str] = None
    headquarters: Optional[str] = None
    business_model: Optional[str] = None

    products_services: list[str] = Field(
        default_factory=list
    )

    ownership: Optional[str] = None

    financial_information: list[str] = Field(
        default_factory=list
    )

    competitive_positioning: Optional[str] = None

    research_gaps: list[str] = Field(
        default_factory=list
    )

    claims: list[ResearchClaim] = Field(
        default_factory=list
    )

    sources: list[Source] = Field(
        default_factory=list
    )
