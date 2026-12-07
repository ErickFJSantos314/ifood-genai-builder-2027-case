"""Camada de serviços de domínio da Ponte Restaurante-iFood (Etapa 3)."""

from services.ai_copilot import (
    generate_personalized_playbook,
    generate_whatsapp_invite_copy,
)
from services.bagzinho_agent import chat_with_bagzinho, evaluate_partner_onboarding
from services.crm import (
    dispatch_batch_whatsapp,
    get_crm_meta,
    get_lead_detail_and_messages,
    list_crm_leads,
    send_crm_message,
    send_crm_template,
    update_crm_lead,
)
from services.eligibility import evaluate_eligibility, simulate_operation_impact
from services.enrichment import revalidate_and_rescore_restaurant, verify_maps_and_cnpj
from services.prospecting import (
    advance_funnel_stage,
    dispatch_whatsapp_invite,
    get_restaurant_full,
    list_qualified_candidates,
    save_or_refresh_client_plan,
)
from services.reports import generate_portfolio_csv, generate_portfolio_pdf

__all__ = [
    "advance_funnel_stage",
    "chat_with_bagzinho",
    "dispatch_batch_whatsapp",
    "dispatch_whatsapp_invite",
    "evaluate_eligibility",
    "evaluate_partner_onboarding",
    "generate_personalized_playbook",
    "generate_portfolio_csv",
    "generate_portfolio_pdf",
    "generate_whatsapp_invite_copy",
    "get_crm_meta",
    "get_lead_detail_and_messages",
    "get_restaurant_full",
    "list_crm_leads",
    "list_qualified_candidates",
    "revalidate_and_rescore_restaurant",
    "save_or_refresh_client_plan",
    "send_crm_message",
    "send_crm_template",
    "simulate_operation_impact",
    "update_crm_lead",
    "verify_maps_and_cnpj",
]
