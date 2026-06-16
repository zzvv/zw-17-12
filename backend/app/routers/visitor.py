from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import Visitor, VisitorStatus, UserRole
from app.schemas.schemas import VisitorOut, VisitorCreate, VisitorReject, VisitorResubmit
from app.routers.auth import get_current_user, require_role

router = APIRouter()

@router.get("", response_model=List[VisitorOut])
def list_visitors(
    status: Optional[str] = None,
    community_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    q = db.query(Visitor).order_by(Visitor.visit_date.desc())
    if current_user.role == UserRole.OWNER:
        q = q.filter(Visitor.applicant_id == current_user.id)
    if status:
        q = q.filter(Visitor.status == status)
    if community_id:
        q = q.filter(Visitor.community_id == community_id)
    return q.all()

@router.post("", response_model=VisitorOut)
def create_visitor(
    data: VisitorCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    v = Visitor(**data.dict())
    v.applicant_id = current_user.id
    db.add(v)
    db.commit()
    db.refresh(v)
    return v

@router.post("/{vid}/approve")
def approve_visitor(
    vid: int,
    db: Session = Depends(get_db),
    _ = require_role("admin", "manager", "staff")
):
    v = db.query(Visitor).filter(Visitor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="访客记录不存在")
    if v.status not in [VisitorStatus.PENDING, VisitorStatus.REJECTED]:
        raise HTTPException(status_code=400, detail="当前状态不允许批准")
    v.status = VisitorStatus.APPROVED
    v.rejection_reason = None
    db.commit()
    return {"message": "已批准"}

@router.post("/{vid}/reject")
def reject_visitor(
    vid: int,
    data: VisitorReject,
    db: Session = Depends(get_db),
    _ = require_role("admin", "manager", "staff")
):
    v = db.query(Visitor).filter(Visitor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="访客记录不存在")
    if v.status != VisitorStatus.PENDING:
        raise HTTPException(status_code=400, detail="当前状态不允许拒绝")
    if not data.rejection_reason or not data.rejection_reason.strip():
        raise HTTPException(status_code=400, detail="拒绝原因不能为空")
    v.status = VisitorStatus.REJECTED
    v.rejection_reason = data.rejection_reason
    db.commit()
    return {"message": "已拒绝"}

@router.post("/{vid}/resubmit", response_model=VisitorOut)
def resubmit_visitor(
    vid: int,
    data: VisitorResubmit,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    v = db.query(Visitor).filter(Visitor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="访客记录不存在")
    if v.status != VisitorStatus.REJECTED:
        raise HTTPException(status_code=400, detail="只有已拒绝的申请才能重新提交")
    if v.applicant_id != current_user.id and current_user.role not in [UserRole.ADMIN, UserRole.MANAGER, UserRole.STAFF]:
        raise HTTPException(status_code=403, detail="无权修改他人的申请")
    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(v, key, value)
    v.status = VisitorStatus.PENDING
    v.rejection_reason = None
    db.commit()
    db.refresh(v)
    return v

@router.post("/{vid}/cancel")
def cancel_visitor(
    vid: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    v = db.query(Visitor).filter(Visitor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="访客记录不存在")
    if v.status not in [VisitorStatus.PENDING, VisitorStatus.REJECTED]:
        raise HTTPException(status_code=400, detail="当前状态不允许撤销")
    if v.applicant_id != current_user.id and current_user.role not in [UserRole.ADMIN, UserRole.MANAGER, UserRole.STAFF]:
        raise HTTPException(status_code=403, detail="无权撤销他人的申请")
    v.status = VisitorStatus.CANCELLED
    db.commit()
    return {"message": "已撤销"}

@router.post("/{vid}/checkin")
def checkin_visitor(
    vid: int,
    db: Session = Depends(get_db),
    _ = require_role("admin", "manager", "staff")
):
    v = db.query(Visitor).filter(Visitor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="访客记录不存在")
    if v.status != VisitorStatus.APPROVED:
        raise HTTPException(status_code=400, detail=f"预约状态为【{v.status}】，不允许签到，请先确保预约已批准")
    v.status = VisitorStatus.CHECKED_IN
    v.checked_in_at = datetime.now()
    db.commit()
    return {"message": "已签到"}

@router.post("/{vid}/checkout")
def checkout_visitor(
    vid: int,
    db: Session = Depends(get_db),
    _ = require_role("admin", "manager", "staff")
):
    v = db.query(Visitor).filter(Visitor.id == vid).first()
    if not v:
        raise HTTPException(status_code=404, detail="访客记录不存在")
    if v.status != VisitorStatus.CHECKED_IN:
        raise HTTPException(status_code=400, detail="当前状态不允许签离")
    v.status = VisitorStatus.CHECKED_OUT
    v.checked_out_at = datetime.now()
    db.commit()
    return {"message": "已签离"}
