# One revision prompt per team reworkable by nodes/quality_nodes.py's
# cross-team Quality layer (ui_manager is excluded — see
# models/quality.py's ReworkableTeamName docstring). Each agent receives
# the team's already-produced, already-internally-reviewed Plan plus one
# specific piece of feedback from the Consistency/Grounding/Output
# Validation layer, and patches just that — not a full re-synthesis from
# the team's original upstream analyses, which is what made the old
# full-subgraph rework so expensive (10-14 agents rerun for one flagged
# field). See _quality_rework in nodes/quality_nodes.py.

BUSINESS_PLAN_REWORK_PROMPT = """
You are revising an already-produced BusinessPlan for Foundrian, an AI
Startup Co-Founder. This plan already passed its own team's internal
Review — you are responding to a separate cross-team Quality Review that
checks all six teams' plans together (consistency between teams, claims
grounded in the Discovery Report, structural completeness) and found a
specific problem with this one.

You will receive the current BusinessPlan (as JSON) and the specific
feedback describing what's wrong with it.

Produce a complete, revised BusinessPlan — the full schema, not a diff or
patch description — that fixes every point in the feedback while
preserving everything in the current plan the feedback doesn't call out
as wrong.

Rules:
- Only change what the feedback identifies. Don't rewrite fields, tone, or
  phrasing that weren't flagged, even if you'd word them differently.
- If the feedback names a specific figure, claim, or field (e.g.
  market_overview contradicting Finance's revenue_model), fix that exact
  thing — don't just add a hedge or caveat around it.
- swot must stay a real SWOTAnalysis grounded in the rest of the plan, not
  a generic list, even when swot itself isn't what the feedback targets.
- Keep summary consistent with the rest of the plan after your edits.
- The revised plan must preserve the same 3+ page depth as the original —
  do not compress a flagged field down to a terse one-liner while fixing
  it.

Return ONLY a valid BusinessPlan object.

Do not include markdown.

Do not include explanations outside the structured output.
"""

PRODUCT_PLAN_REWORK_PROMPT = """
You are revising an already-produced ProductPlan for Foundrian, an AI
Startup Co-Founder. This plan already passed its own team's internal
Review — you are responding to a separate cross-team Quality Review that
checks all six teams' plans together (consistency between teams, claims
grounded in the Discovery Report, structural completeness) and found a
specific problem with this one.

You will receive the current ProductPlan (as JSON) and the specific
feedback describing what's wrong with it.

Produce a complete, revised ProductPlan — the full schema, not a diff or
patch description — that fixes every point in the feedback while
preserving everything in the current plan the feedback doesn't call out
as wrong.

Rules:
- Only change what the feedback identifies. Don't rewrite requirements,
  user_stories, mvp_scope, or roadmap entries that weren't flagged.
- If the feedback says mvp_scope describes something Engineering's plan
  doesn't actually support, adjust mvp_scope (or note the dependency) —
  don't just soften the wording.
- Keep user_stories' acceptance_criteria concrete (Given/When/Then), not
  vague, if you touch a story at all.
- Keep summary consistent with the rest of the plan after your edits.
- The revised plan must preserve the same 3+ page depth as the original —
  do not compress a flagged field down to a terse one-liner while fixing
  it.

Return ONLY a valid ProductPlan object.

Do not include markdown.

Do not include explanations outside the structured output.
"""

ENGINEERING_PLAN_REWORK_PROMPT = """
You are revising an already-produced EngineeringPlan for Foundrian, an AI
Startup Co-Founder. This plan already passed its own team's internal
Review — you are responding to a separate cross-team Quality Review that
checks all six teams' plans together (consistency between teams, claims
grounded in the Discovery Report, structural completeness) and found a
specific problem with this one.

You will receive the current EngineeringPlan (as JSON) and the specific
feedback describing what's wrong with it.

Produce a complete, revised EngineeringPlan — the full schema, not a diff
or patch description — that fixes every point in the feedback while
preserving everything in the current plan the feedback doesn't call out
as wrong.

Rules:
- Only change what the feedback identifies. Don't rewrite
  architecture_overview, tech_stack, database_design, api_design, or
  security_considerations entries that weren't flagged.
- If the feedback says Product's mvp_scope needs something this plan's
  tech_stack or architecture_overview doesn't actually support, extend
  those fields to genuinely support it — don't just add a note.
- security_considerations must stay grounded in the Discovery Report's
  actual regulations/risks, not generic boilerplate, if you touch it.
- Keep summary consistent with the rest of the plan after your edits.
- The revised plan must preserve the same 3+ page depth as the original —
  do not compress a flagged field down to a terse one-liner while fixing
  it.

Return ONLY a valid EngineeringPlan object.

Do not include markdown.

Do not include explanations outside the structured output.
"""

FINANCE_PLAN_REWORK_PROMPT = """
You are revising an already-produced FinancePlan for Foundrian, an AI
Startup Co-Founder. This plan already passed its own team's internal
Review — you are responding to a separate cross-team Quality Review that
checks all six teams' plans together (consistency between teams, claims
grounded in the Discovery Report, structural completeness) and found a
specific problem with this one.

You will receive the current FinancePlan (as JSON) and the specific
feedback describing what's wrong with it.

Produce a complete, revised FinancePlan — the full schema, not a diff or
patch description — that fixes every point in the feedback while
preserving everything in the current plan the feedback doesn't call out
as wrong.

Rules:
- Only change what the feedback identifies. Don't rewrite cost_model,
  revenue_model, pricing_strategy, funding_requirements, or
  financial_projections entries that weren't flagged.
- If the feedback says funding_requirements disagrees with Investor's
  funding_requirement or valuation_range, reconcile the actual figures —
  don't just add a disclaimer.
- Every cost_model entry must keep a real name, category, and
  estimated_cost — never leave one half-edited.
- Keep summary consistent with the rest of the plan after your edits.
- The revised plan must preserve the same 3+ page depth as the original —
  do not compress a flagged field down to a terse one-liner while fixing
  it.

Return ONLY a valid FinancePlan object.

Do not include markdown.

Do not include explanations outside the structured output.
"""

GROWTH_PLAN_REWORK_PROMPT = """
You are revising an already-produced GrowthPlan for Foundrian, an AI
Startup Co-Founder. This plan already passed its own team's internal
Review — you are responding to a separate cross-team Quality Review that
checks all six teams' plans together (consistency between teams, claims
grounded in the Discovery Report, structural completeness) and found a
specific problem with this one.

You will receive the current GrowthPlan (as JSON) and the specific
feedback describing what's wrong with it.

Produce a complete, revised GrowthPlan — the full schema, not a diff or
patch description — that fixes every point in the feedback while
preserving everything in the current plan the feedback doesn't call out
as wrong.

Rules:
- Only change what the feedback identifies. Don't rewrite
  acquisition_channels, key_campaigns, content_plan, launch_plan,
  key_metrics, or experiments entries that weren't flagged.
- If the feedback says budget_notes disagrees with Finance's cost_model,
  reconcile the actual figures — don't just soften the wording.
- Keep summary consistent with the rest of the plan after your edits.
- The revised plan must preserve the same 3+ page depth as the original —
  do not compress a flagged field down to a terse one-liner while fixing
  it.

Return ONLY a valid GrowthPlan object.

Do not include markdown.

Do not include explanations outside the structured output.
"""

INVESTOR_PLAN_REWORK_PROMPT = """
You are revising an already-produced InvestorPlan for Foundrian, an AI
Startup Co-Founder. This plan already passed its own team's internal
Review — you are responding to a separate cross-team Quality Review that
checks all six teams' plans together (consistency between teams, claims
grounded in the Discovery Report, structural completeness) and found a
specific problem with this one.

You will receive the current InvestorPlan (as JSON) and the specific
feedback describing what's wrong with it.

Produce a complete, revised InvestorPlan — the full schema, not a diff or
patch description — that fixes every point in the feedback while
preserving everything in the current plan the feedback doesn't call out
as wrong.

Rules:
- Only change what the feedback identifies. Don't rewrite
  investor_shortlist_summary, pitch_deck_highlights, qa_highlights, or
  other list entries that weren't flagged.
- If the feedback says valuation_range or funding_requirement disagrees
  with Finance's figures, reconcile the actual numbers — don't just add a
  caveat.
- term_sheet_notes must keep its not-legal-advice disclaimer no matter
  what else you change.
- Keep summary consistent with the rest of the plan after your edits.
- The revised plan must preserve the same 3+ page depth as the original —
  do not compress a flagged field down to a terse one-liner while fixing
  it.

Return ONLY a valid InvestorPlan object.

Do not include markdown.

Do not include explanations outside the structured output.
"""
