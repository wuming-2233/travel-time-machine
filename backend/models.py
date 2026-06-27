"""Pydantic 数据模型"""
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ── 用户认证 ──

class RegisterRequest(BaseModel):
    email: str
    password: str  # 明文，后端哈希


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    token: str
    user: dict


# ── 行程生成请求 ──

class PlanRequest(BaseModel):
    mode: str                    # "quick" | "deep"
    city: str                    # 目的地城市
    days: Optional[int] = None   # quick 模式用
    start_date: Optional[str] = None  # deep 模式
    end_date: Optional[str] = None
    budget: Optional[float] = None
    preferences: Optional[List[str]] = None  # ["美食","人文","打卡","亲子"]
    must_see: Optional[str] = None           # 用户指定想去的景点（逗号分隔）


# ── 进度响应 ──

class ProgressEvent(BaseModel):
    step: int
    message: str
    pct: int


class StatusResponse(BaseModel):
    plan_id: int
    status: str          # "processing" | "done" | "failed"
    progress: Optional[ProgressEvent] = None
    completed_steps: List[int] = []


# ── 历史列表 ──

class TripSummary(BaseModel):
    id: int
    city: str
    days: int
    budget: Optional[float]
    mode: str
    created_at: str
    report_url: str
