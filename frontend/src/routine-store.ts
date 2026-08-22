import { storage } from "./storage";
import { api } from "./api";
import type { Product, RoutineOverrides } from "./types";

const KEY = "aura_routine_overrides_v2";
const BUDGET_KEY = "aura_budget_v2";

export const DEFAULT_OVERRIDES: RoutineOverrides = { am: {}, pm: {} };

export async function loadOverrides(): Promise<RoutineOverrides> {
  const raw = await storage.getItem(KEY);
  if (!raw) return DEFAULT_OVERRIDES;
  try {
    const parsed = JSON.parse(raw);
    return { am: parsed.am || {}, pm: parsed.pm || {} };
  } catch {
    return DEFAULT_OVERRIDES;
  }
}

export async function saveOverrides(next: RoutineOverrides): Promise<void> {
  await storage.setItem(KEY, JSON.stringify(next));
}

export async function setOverride(time: "am" | "pm", step: string, productId: string) {
  const cur = await loadOverrides();
  cur[time][step] = productId;
  await saveOverrides(cur);
}

export async function clearOverride(time: "am" | "pm", step: string) {
  const cur = await loadOverrides();
  delete cur[time][step];
  await saveOverrides(cur);
}

export async function loadBudget(): Promise<{ mode: "tier" | "custom"; tier?: string; max?: number }> {
  const raw = await storage.getItem(BUDGET_KEY);
  if (!raw) return { mode: "tier", tier: "mid" };
  try {
    return JSON.parse(raw);
  } catch {
    return { mode: "tier", tier: "mid" };
  }
}

export async function saveBudget(b: { mode: "tier" | "custom"; tier?: string; max?: number }) {
  await storage.setItem(BUDGET_KEY, JSON.stringify(b));
}

export async function applyOverrides(
  time: "am" | "pm",
  products: Product[],
  overrides: RoutineOverrides,
  region?: string,
): Promise<Product[]> {
  const map = overrides[time];
  if (!map || Object.keys(map).length === 0) return products;
  const suffix = region ? `?region=${encodeURIComponent(region)}` : "";
  const out: Product[] = [];
  for (const p of products) {
    const overrideId = map[p.step];
    if (!overrideId || overrideId === p.id) {
      out.push(p);
      continue;
    }
    try {
      const swapped = await api<Product>(`/products/${overrideId}${suffix}`);
      out.push(swapped);
    } catch {
      out.push(p);
    }
  }
  return out;
}
