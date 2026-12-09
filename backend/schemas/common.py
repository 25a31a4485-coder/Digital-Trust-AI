"""Shared Pydantic schemas for all Digital Trust AI API endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field

SupportedLang = Literal["en", "te", "hi", "ta", "kn", "ml"]
RiskLevel = Literal["Low Risk", "Medium Risk", "High Risk", "Critical Risk", "Inconclusive"]


# --- Auth ---
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: SupportedLang = "en"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    preferred_language: SupportedLang
    created_at: Optional[datetime] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserProfileResponse


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    preferred_language: Optional[SupportedLang] = None


# --- Shared Explanation / Evidence / Risk ---
class FeatureContribution(BaseModel):
    feature: str
    impact: float
    direction: Literal["increases_risk", "decreases_risk", "neutral"]
    description: str


class ExplanationBlock(BaseModel):
    method: str
    summary: str
    feature_contributions: List[FeatureContribution] = Field(default_factory=list)
    highlighted_segments: List[Dict[str, Any]] = Field(default_factory=list)
    limitations: str


class EvidenceItem(BaseModel):
    source_name: str
    source_url: Optional[str] = None
    publication_date: Optional[str] = None
    stance: Literal["supporting", "contradicting", "neutral"]
    excerpt: str
    similarity_score: Optional[float] = None


class UnifiedRiskAssessment(BaseModel):
    risk_level: RiskLevel
    risk_score: Optional[float] = None
    calibrated_confidence: Optional[float] = None
    prediction_label: str
    summary: str
    safety_recommendations: List[str]
    module_signals: Dict[str, Any] = Field(default_factory=dict)
    rule_trace: List[str] = Field(default_factory=list)


# --- Module Requests ---
class NewsAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=20000)
    output_language: SupportedLang = "en"
    override_input_language: Optional[SupportedLang] = None


class LinkAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=2048)
    output_language: SupportedLang = "en"


class FactCheckRequest(BaseModel):
    claim: str = Field(..., min_length=8, max_length=5000)
    output_language: SupportedLang = "en"
    override_input_language: Optional[SupportedLang] = None


class StudentShieldRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=20000)
    output_language: SupportedLang = "en"
    override_input_language: Optional[SupportedLang] = None


class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_key: Optional[str] = Field(default=None, max_length=64)
    output_language: SupportedLang = "en"


class CommunityReportRequest(BaseModel):
    category: Literal[
        "phishing_link",
        "fake_internship",
        "scholarship_scam",
        "fake_news",
        "deepfake_media",
        "voice_cloning_scam",
        "financial_upi_scam",
        "other",
    ]
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=15, max_length=5000)
    suspected_url_or_entity: Optional[str] = Field(default=None, max_length=1024)
    report_language: SupportedLang = "en"


class AdminReportUpdateRequest(BaseModel):
    status: Literal["Pending review", "Under investigation", "Confirmed", "Rejected", "Resolved"]
    reviewer_notes: Optional[str] = Field(default=None, max_length=2000)


class FeedbackRequest(BaseModel):
    scan_id: int
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    is_accurate: Optional[bool] = None
    comments: Optional[str] = Field(default=None, max_length=1000)
