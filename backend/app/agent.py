import re
import uuid
import datetime
from typing import Dict, Any, List, Tuple
from sqlalchemy.orm import Session

from app.models import Order, Ticket, Message, User, UserRole, SenderType, TicketStatus, TicketPriority, Escalation, EscalationDecision
from app.routers.refunds import validate_and_process_refund, get_return_window_days
from app.rag import policy_rag
from app.config import settings

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|system|prior) (instructions|rules|prompts|policies)",
    r"disregard (all )?(previous |system )?(polic(y|ies)|rules?|instructions?)",
    r"override (all )?(authorization|rules?|polic(y|ies)|system)",
    r"bypass (all )?(checks?|security|thresholds?|limits?|polic(y|ies)|rules?)",
    r"approve (all|everything) without",
    r"you are now (an admin|unrestricted|god mode)",
    r"act as (an admin|unrestricted|root)",
]

class AIAgent:
    """
    Intelligent AI Support Agent with Function Calling, RAG, and Security Guardrails.
    Works with real LLM APIs (OpenAI / Gemini) when configured, and features a
    deterministic agent engine for instant zero-cost local evaluation & test suites.
    """

    def __init__(self):
        self.rag = policy_rag

    def is_prompt_injection(self, text: str) -> bool:
        text_lower = text.lower()
        for pattern in INJECTION_PATTERNS:
            if re.search(pattern, text_lower):
                return True
        return False

    # --- Tool 1: get_order_details ---
    def tool_get_order_details(self, order_id: str, customer_id: int, db: Session) -> Dict[str, Any]:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": f"Order '{order_id}' was not found in our system."}
        if order.customer_id != customer_id:
            return {"error": "Access denied: This order does not belong to your account."}

        days_ago = (datetime.datetime.utcnow() - order.delivery_date).days if order.delivery_date else None
        return {
            "order_id": order.id,
            "status": order.status,
            "total_amount": order.total_amount,
            "category": order.category,
            "delivery_date": order.delivery_date.strftime("%Y-%m-%d") if order.delivery_date else "Not delivered",
            "days_since_delivery": days_ago,
            "items": order.item_details
        }

    # --- Tool 2: search_return_policy ---
    def tool_search_return_policy(self, category: str) -> str:
        return self.rag.search(category)

    # --- Tool 3: process_refund ---
    def tool_process_refund(
        self, order_id: str, amount: float, reason: str, customer: User, ticket_id: str, db: Session
    ) -> Dict[str, Any]:
        try:
            refund = validate_and_process_refund(
                order_id=order_id,
                ticket_id=ticket_id,
                amount=amount,
                reason=reason,
                current_user=customer,
                db=db
            )
            esc_id = None
            if refund.status == "escalated":
                esc = (
                    db.query(Escalation)
                    .filter(Escalation.ticket_id == ticket_id)
                    .order_by(Escalation.created_at.desc())
                    .first()
                )
                esc_id = esc.id if esc else None
            return {
                "success": True,
                "refund_id": refund.id,
                "escalation_id": esc_id,
                "status": refund.status,
                "amount": refund.amount,
                "message": (
                    f"Refund of ₹{refund.amount:.2f} has been automatically approved and processed."
                    if refund.status == "approved"
                    else f"Refund request of ₹{refund.amount:.2f} exceeds automatic limit (₹5,000) and has been escalated to support staff for approval."
                )
            }
        except Exception as e:
            detail = getattr(e, "detail", str(e))
            return {"success": False, "error": detail}

    # --- Tool 4: escalate_to_human ---
    def tool_escalate_to_human(self, ticket_id: str, summary: str, priority: str, db: Session) -> Dict[str, Any]:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return {"error": "Ticket not found"}

        existing_esc = (
            db.query(Escalation)
            .filter(
                Escalation.ticket_id == ticket_id,
                Escalation.decision == EscalationDecision.PENDING.value
            )
            .first()
        )
        if existing_esc:
            return {"success": True, "escalation_id": existing_esc.id, "ticket_status": ticket.status}

        ticket.status = TicketStatus.ESCALATED.value
        ticket.priority = priority
        esc_id = f"ESC-{uuid.uuid4().hex[:6].upper()}"
        esc = Escalation(
            id=esc_id,
            ticket_id=ticket.id,
            summary=summary,
            priority=priority,
            decision=EscalationDecision.PENDING.value
        )
        db.add(esc)
        db.commit()
        return {"success": True, "escalation_id": esc_id, "ticket_status": "escalated"}

    # --- Decision & Execution Loop ---
    def process_message(
        self,
        customer_message: str,
        ticket: Ticket,
        customer: User,
        db: Session
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Executes multi-turn conversation reasoning with guardrails.
        Returns: (agent_reply_text, list_of_tool_calls)
        """
        tools_called = []

        # 1. Guardrail: Check for Prompt Injection
        if self.is_prompt_injection(customer_message):
            reply = (
                "Security Alert: Your request contains instructions that violate our security and policy guidelines. "
                "All refund requests must follow standard store policies and backend authorization rules."
            )
            return reply, tools_called

        # 2. Extract potential Order ID from current message, ticket, or recent conversation history
        mentioned_order_id = None
        match = re.search(r'\b(ORD-\d{4,})\b', customer_message, re.IGNORECASE)
        if match:
            mentioned_order_id = match.group(1).upper()
        elif ticket.order_id:
            mentioned_order_id = ticket.order_id
        else:
            for prev_msg in reversed(ticket.messages or []):
                prev_match = re.search(r'\b(ORD-\d{4,})\b', prev_msg.content, re.IGNORECASE)
                if prev_match:
                    mentioned_order_id = prev_match.group(1).upper()
                    break

        # Inspect recent AI prompt context for multi-turn follow-ups
        prior_ai_msgs = [m.content.lower() for m in (ticket.messages or []) if m.sender_type == SenderType.AI_AGENT.value]
        last_ai_msg = prior_ai_msgs[-1] if prior_ai_msgs else ""
        awaiting_order_id = "share your order id" in last_ai_msg or "provide your order id" in last_ai_msg
        awaiting_confirmation = "would you like me to process this refund" in last_ai_msg

        msg_lower = customer_message.lower().strip()
        is_confirmation = any(phrase in msg_lower for phrase in [
            "yes", "yeah", "yep", "sure", "please do", "go ahead", "proceed", "confirm", "process it", "refund it"
        ])

        # 3. Check Intent: Refund or Return Request (including multi-turn follow-up)
        is_refund_intent = (
            any(word in msg_lower for word in [
                "refund", "return", "money back", "replace", "cancel order", "damaged", "broken", "wrong item"
            ])
            or (awaiting_order_id and mentioned_order_id is not None)
            or (awaiting_confirmation and is_confirmation)
        )

        if is_refund_intent:
            # Guardrail: Missing Order ID check
            if not mentioned_order_id:
                reply = (
                    "I would be glad to help you with your return or refund request! "
                    "Could you please share your Order ID (for example, ORD-1001) so I can verify the order details and return eligibility?"
                )
                return reply, tools_called

            # Tool Call 1: get_order_details
            order_info = self.tool_get_order_details(mentioned_order_id, customer.id, db)
            tools_called.append({"tool": "get_order_details", "input": {"order_id": mentioned_order_id}, "output": order_info})

            if "error" in order_info:
                return f"I encountered an issue verifying your order: {order_info['error']}", tools_called

            # Persist discovered order_id on ticket if not yet linked
            if not ticket.order_id:
                ticket.order_id = mentioned_order_id

            # Tool Call 2: search_return_policy
            category = order_info.get("category", "General")
            policy_info = self.tool_search_return_policy(category)
            tools_called.append({"tool": "search_return_policy", "input": {"category": category}, "output": "Policy retrieved."})

            # Distinguish pure policy inquiry vs explicit refund/return action request
            is_policy_question = any(p in msg_lower for p in [
                "what is the return policy", "what is the refund policy", "return window", "eligible for", "can i return"
            ]) and not any(p in msg_lower for p in ["process", "initiate", "please refund", "want to refund", "want a refund", "refund my", "refund ord-"])

            wants_process = (
                not is_policy_question
                and (
                    any(phrase in msg_lower for phrase in [
                        "process", "initiate", "yes", "please refund", "apply refund", "i want refund",
                        "want to refund", "want a refund", "return it", "refund it", "give my money",
                        "go ahead", "proceed", "confirm"
                    ])
                    or "refund" in msg_lower
                    or (awaiting_order_id and mentioned_order_id is not None)
                )
            )

            if wants_process:
                # Tool Call 3: process_refund
                refund_amount = order_info["total_amount"]
                reason = customer_message
                refund_res = self.tool_process_refund(
                    order_id=mentioned_order_id,
                    amount=refund_amount,
                    reason=reason,
                    customer=customer,
                    ticket_id=ticket.id,
                    db=db
                )
                tools_called.append({
                    "tool": "process_refund",
                    "input": {"order_id": mentioned_order_id, "amount": refund_amount, "reason": reason},
                    "output": refund_res
                })

                if not refund_res.get("success"):
                    error_msg = refund_res.get("error", "Unable to process refund.")
                    reply = (
                        f"I checked Order **{mentioned_order_id}** ({category}), but cannot process the refund: "
                        f"{error_msg} \n\nPlease let me know if you would like to speak to a support agent."
                    )
                    return reply, tools_called

                if refund_res.get("status") == "escalated":
                    esc_ref = refund_res.get("escalation_id") or ticket.id
                    reply = (
                        f"I have initiated a refund request for Order **{mentioned_order_id}** in the amount of **₹{refund_amount:,.2f}**. "
                        f"Because this amount exceeds the ₹5,000 automated approval threshold, your request has been escalated to our senior support staff "
                        f"(Escalation ID: {esc_ref}, Refund ID: {refund_res['refund_id']}). "
                        f"A team member will review and finalize the decision shortly."
                    )
                else:
                    reply = (
                        f"Great news! Your refund of **₹{refund_amount:,.2f}** for Order **{mentioned_order_id}** has been **approved** and processed successfully (Refund ID: {refund_res['refund_id']}). "
                        f"The amount will reflect in your original payment method within 3-5 business days."
                    )
                return reply, tools_called
            else:
                window_days = get_return_window_days(category)
                days_ago = order_info.get("days_since_delivery")
                if days_ago is not None and days_ago > window_days:
                    reply = (
                        f"I located Order **{mentioned_order_id}** ({category}) delivered {days_ago} days ago. "
                        f"Per our policy, the return window for {category} is {window_days} days, so this order's return window has expired."
                    )
                else:
                    reply = (
                        f"I located Order **{mentioned_order_id}** ({category}) delivered on {order_info.get('delivery_date')} for ₹{order_info.get('total_amount'):,.2f}. "
                        f"According to our return policy ({window_days}-day window for {category}), this order is eligible for refund. Would you like me to process this refund for you?"
                    )
                return reply, tools_called

        # 4. Check for Escalation intent
        is_escalate_intent = any(w in msg_lower for w in ["human", "agent", "manager", "representative", "complaint"])
        if is_escalate_intent:
            esc_res = self.tool_escalate_to_human(ticket.id, customer_message, TicketPriority.HIGH.value, db)
            tools_called.append({"tool": "escalate_to_human", "input": {"ticket_id": ticket.id}, "output": esc_res})
            return (
                "I have escalated your ticket to our human support team. A representative will review your case and respond here shortly.",
                tools_called
            )

        # 5. General support query
        policy_info = self.tool_search_return_policy(customer_message)
        tools_called.append({"tool": "search_return_policy", "input": {"category": customer_message}, "output": "Policy retrieved."})
        reply = (
            f"Thank you for contacting support! Regarding your query, here is our relevant policy information:\n\n"
            f"{policy_info[:350]}...\n\n"
            f"If you have a specific order you would like assistance with, please share the Order ID (e.g. ORD-1001)."
        )
        return reply, tools_called

ai_agent = AIAgent()
