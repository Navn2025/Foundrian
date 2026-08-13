import type { Group } from "./groups";
import type { PlanKey } from "./types";
import {
  IconBriefcase,
  IconCoins,
  IconLayers,
  IconPalette,
  IconPitch,
  IconSearch,
  IconShield,
  IconSpark,
  IconTag,
  IconTerminal,
  IconTrend,
  type IconProps,
} from "../components/icons";

export interface StageTheme {
  /** Compact name for tight spots (rails, activity rows). */
  short: string;
  Icon: (props: IconProps) => React.ReactElement;
  /** Full literal class strings — Tailwind only generates what it can see. */
  text: string;
  dot: string;
  tint: string;
  edge: string;
  glow: string;
}

/**
 * The single source of truth pairing each pipeline group with its color token
 * and icon. PipelineTracker, CostTicker and ResultsPanel all read from here so
 * a stage can never appear in two different colors.
 */
export const STAGE_THEME: Record<Group, StageTheme> = {
  "Understanding Your Idea": {
    short: "Idea",
    Icon: IconSpark,
    text: "text-stage-idea",
    dot: "bg-stage-idea",
    tint: "bg-stage-idea/10",
    edge: "border-stage-idea/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-idea)]",
  },
  Naming: {
    short: "Naming",
    Icon: IconTag,
    text: "text-stage-naming",
    dot: "bg-stage-naming",
    tint: "bg-stage-naming/10",
    edge: "border-stage-naming/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-naming)]",
  },
  Research: {
    short: "Research",
    Icon: IconSearch,
    text: "text-stage-research",
    dot: "bg-stage-research",
    tint: "bg-stage-research/10",
    edge: "border-stage-research/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-research)]",
  },
  "Business Manager": {
    short: "Business",
    Icon: IconBriefcase,
    text: "text-stage-business",
    dot: "bg-stage-business",
    tint: "bg-stage-business/10",
    edge: "border-stage-business/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-business)]",
  },
  "Product Manager": {
    short: "Product",
    Icon: IconLayers,
    text: "text-stage-product",
    dot: "bg-stage-product",
    tint: "bg-stage-product/10",
    edge: "border-stage-product/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-product)]",
  },
  "Engineering Team": {
    short: "Engineering",
    Icon: IconTerminal,
    text: "text-stage-engineering",
    dot: "bg-stage-engineering",
    tint: "bg-stage-engineering/10",
    edge: "border-stage-engineering/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-engineering)]",
  },
  "Finance Team": {
    short: "Finance",
    Icon: IconCoins,
    text: "text-stage-finance",
    dot: "bg-stage-finance",
    tint: "bg-stage-finance/10",
    edge: "border-stage-finance/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-finance)]",
  },
  "Growth Manager": {
    short: "Growth",
    Icon: IconTrend,
    text: "text-stage-growth",
    dot: "bg-stage-growth",
    tint: "bg-stage-growth/10",
    edge: "border-stage-growth/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-growth)]",
  },
  "Investor Manager": {
    short: "Investor",
    Icon: IconPitch,
    text: "text-stage-investor",
    dot: "bg-stage-investor",
    tint: "bg-stage-investor/10",
    edge: "border-stage-investor/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-investor)]",
  },
  "Quality Review": {
    short: "Quality",
    Icon: IconShield,
    text: "text-stage-quality",
    dot: "bg-stage-quality",
    tint: "bg-stage-quality/10",
    edge: "border-stage-quality/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-quality)]",
  },
  "UI Manager": {
    short: "UI",
    Icon: IconPalette,
    text: "text-stage-ui",
    dot: "bg-stage-ui",
    tint: "bg-stage-ui/10",
    edge: "border-stage-ui/35",
    glow: "shadow-[0_0_0_4px_var(--color-stage-ui)]",
  },
};

/** Which group produced each plan — lets ResultsPanel reuse the same colors. */
export const PLAN_GROUP: Record<PlanKey, Group> = {
  business_plan: "Business Manager",
  product_plan: "Product Manager",
  engineering_plan: "Engineering Team",
  finance_plan: "Finance Team",
  growth_plan: "Growth Manager",
  investor_plan: "Investor Manager",
  ui_plan: "UI Manager",
};

export const PLAN_LABELS: Record<PlanKey, string> = {
  business_plan: "Business",
  product_plan: "Product",
  engineering_plan: "Engineering",
  finance_plan: "Finance",
  growth_plan: "Growth",
  investor_plan: "Investor",
  ui_plan: "UI / Design",
};
