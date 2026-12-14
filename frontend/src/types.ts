export type Retailer = { name: string; url: string };
export type ReviewSource = { source: string; label: string; url: string };
export type SafetyFlags = {
  pregnancy_safe: boolean | null;
  fragrance_free: boolean | null;
  alcohol_free: boolean | null;
};

export type Product = {
  id: string;
  name: string;
  brand: string;
  step: string;
  tier: string;
  price: number;
  price_local?: number;
  currency?: string;
  currency_symbol?: string;
  time_of_day: ("am" | "pm")[];
  suits: string[];
  targets: string[];
  image: string | null;
  live?: boolean;
  image_source?: string | null;
  source_url?: string | null;
  ingredients_source?: string | null;
  price_estimated?: boolean;
  owned?: boolean;
  shelf_id?: string;
  replaces?: string;
  swap_reason?: string;
  fills_gap?: boolean;
  review_sources?: ReviewSource[];
  why_it_fits: string;
  key_ingredients: string[];
  ingredients: string[];
  safety_flags: SafetyFlags;
  retailers: Retailer[];
};

export type Profile = {
  id?: string;
  device_id?: string;
  skin_type: string;
  concerns: string[];
  sensitivity: string;
  age_range?: string | null;
  source: "scan" | "quiz";
  notes?: string | null;
  created_at?: string;
  concern_zones?: string[];
  avoid?: string[];
  climate?: string | null;
  routine_depth?: string;
  avatar_tone?: string | null;
  findings?: { concern: string; zone: string; severity: string; x: number; y: number; r: number; note: string }[];
};

export type RoutineResponse = {
  budget: string;
  max_budget?: number;
  estimated_total?: number;
  skin_type?: string;
  concerns?: string[];
  am: Product[];
  pm: Product[];
};

export type RoutineOverrides = {
  am: Record<string, string>; // step -> productId
  pm: Record<string, string>;
};

export type SavedRoutine = {
  device_id: string;
  budget: string;
  am_products: string[];
  pm_products: string[];
};

export const STEP_LABELS: Record<string, string> = {
  cleanser: "Cleanser",
  toner: "Toner",
  serum: "Serum",
  moisturizer: "Moisturizer",
  sunscreen: "Sunscreen",
  treatment: "Treatment",
  eye: "Eye care",
  trending: "Trending",
  skin_tint: "Skin Tint",
  tinted_spf: "Tinted SPF",
  cheek: "Skincare Blush",
  powder: "Skin Powder",
  lip_treatment: "Tinted Lip Care",
};

export const ZONE_LABELS: Record<string, string> = {
  forehead: "Forehead",
  t_zone: "T-zone & nose",
  cheeks: "Cheeks",
  under_eyes: "Under-eyes",
  around_mouth: "Around the mouth",
  chin: "Chin & jaw",
};

export const SKIN_TONES: { key: string; label: string; color: string }[] = [
  { key: "tone_1", label: "Fair", color: "#F6DCC8" },
  { key: "tone_2", label: "Light", color: "#EBC4A4" },
  { key: "tone_3", label: "Medium", color: "#D3A07A" },
  { key: "tone_4", label: "Tan", color: "#B57D57" },
  { key: "tone_5", label: "Deep", color: "#8A5A3C" },
  { key: "tone_6", label: "Rich", color: "#5E3B27" },
];

export const CONCERN_LABELS: Record<string, string> = {
  acne: "Acne",
  hyperpigmentation: "Hyperpigmentation",
  dryness: "Dryness",
  wrinkles: "Wrinkles",
  redness: "Redness",
  oiliness: "Oiliness",
  dullness: "Dullness",
  dehydration: "Dehydration",
  large_pores: "Large Pores",
  dark_spots: "Dark Spots",
  texture: "Texture",
  sun_damage: "Sun Damage",
  sensitivity: "Sensitivity",
};
