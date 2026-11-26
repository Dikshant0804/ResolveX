import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    Escalation, Ticket, Refund, Message, User, UserRole,
    EscalationDecision, RefundStatus, TicketStatus, SenderType
)
from app.schemas import EscalationResponse, EscalationDecisionRequest
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/escalations", tags=["Escalations"])

@router.get("", response_model=List[EscalationResponse])
def list_escalations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.SUPPORT_AGENT.value, UserRole.ADMIN.value]))
):
    """Staff only: list all escalations requiring review"""
    return db.query(Escalation).order_by(Escalation.created_at.desc()).all()

@router.get("/{escalation_id}", response_model=EscalationResponse)
def get_escalation(
    escalation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.SUPPORT_AGENT.value, UserRole.ADMIN.value]))
):
    esc = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    if not esc:
        raise HTTPException(status_code=404, detail="Escalation not found")
    return esc

@router.post("/{escalation_id}/decision", response_model=EscalationResponse)
def submit_escalation_decision(
    escalation_id: str,
    decision_in: EscalationDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.SUPPORT_AGENT.value, UserRole.ADMIN.value]))
):
    esc = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    if not esc:
        raise HTTPException(status_code=404, detail="Escalation not found")

    if esc.decision in [EscalationDecision.APPROVED.value, EscalationDecision.REJECTED.value]:
        raise HTTPException(
            status_code=409,
            detail=f"Escalation '{escalation_id}' has already been finalized with decision '{esc.decision}'."
        )

    decision_val = decision_in.decision.lower()
    if decision_val not in [EscalationDecision.APPROVED.value, EscalationDecision.REJECTED.value, EscalationDecision.INFO_REQUESTED.value]:
        raise HTTPException(status_code=400, detail="Decision must be 'approved', 'rejected', or 'info_requested'")

    esc.decision = decision_val
    esc.assigned_to = current_user.id
    if decision_in.internal_note:
        esc.internal_note = decision_in.internal_note
    esc.updated_at = datetime.datetime.utcnow()

    # Update associated refund and ticket
    ticket = db.query(Ticket).filter(Ticket.id == esc.ticket_id).first()
    refund = (
        db.query(Refund)
        .filter(Refund.ticket_id == esc.ticket_id)
        .order_by(Refund.created_at.desc())
        .first()
    )

    note_suffix = f"\nStaff Note: {decision_in.internal_note}" if decision_in.internal_note else ""
    staff_msg_content = None

    if decision_val == EscalationDecision.APPROVED.value:
        if refund:
            refund.status = RefundStatus.APPROVED.value
            refund.reviewed_by = current_user.id
        if ticket:
            ticket.status = TicketStatus.RESOLVED.value
            staff_msg_content = f"Support Review Update ({esc.id}): Your escalated refund request has been APPROVED by {current_user.name}.{note_suffix}"
    elif decision_val == EscalationDecision.REJECTED.value:
        if refund:
            refund.status = RefundStatus.REJECTED.value
            refund.reviewed_by = current_user.id
        if ticket:
            ticket.status = TicketStatus.CLOSED.value
            staff_msg_content = f"Support Review Update ({esc.id}): Your escalated request has been REJECTED by {current_user.name}.{note_suffix}"
    elif decision_val == EscalationDecision.INFO_REQUESTED.value:
        if ticket:
            ticket.status = TicketStatus.IN_PROGRESS.value
            staff_msg_content = f"Support Review Update ({esc.id}): {current_user.name} requested additional information before finalizing your request.{note_suffix}"

    if ticket and staff_msg_content:
        db.add(Message(
            ticket_id=ticket.id,
            sender_type=SenderType.SUPPORT_AGENT.value,
            content=staff_msg_content
        ))
        ticket.updated_at = datetime.datetime.utcnow()

    db.commit()
    db.refresh(esc)
    return esc
