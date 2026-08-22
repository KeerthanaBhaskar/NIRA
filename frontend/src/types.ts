export type Retailer = { name: string; url: string };
export type SafetyFlags = {
  pregnancy_safe: boolean;
  fragrance_free: boolean;
  alcohol_free: boolean;
};

export type Product = {
  id: string;
  name: string;
  brand: string;
  step: string;
  tier: "drugstore" | "mid" | "luxury";
  price: number;
  price_local?: number;
  currency?: string;
  currency_symbol?: string;
  time_of_day: ("am" | "pm")[];
  suits: string[];
  targets: string[];
  image: string;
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
};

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
