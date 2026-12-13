import * as Localization from "expo-localization";

import { storage } from "./storage";
import { api } from "./api";

const KEY = "aura_region_v1";
const AUTO_DETECT_KEY = "aura_region_auto_v1";

export type Region = {
  code: string;
  label: string;
  flag: string;
  currency: string;
  currency_symbol?: string;
};

let cachedList: Region[] | null = null;

export async function fetchRegions(): Promise<Region[]> {
  if (cachedList) return cachedList;
  try {
    const res = await api<{ regions: Region[] }>("/regions");
    cachedList = res.regions;
    return res.regions;
  } catch {
    return [];
  }
}

function detectRegionFromLocale(): string {
  try {
    const locales = Localization.getLocales?.() || [];
    const country = (locales[0]?.regionCode || "").toUpperCase();
    const map: Record<string, string> = {
      US: "US", CA: "CA", IN: "IN",
      GB: "UK", UK: "UK", IE: "UK",
      AU: "AU", NZ: "AU",
      DE: "DE", AT: "DE", CH: "DE", FR: "FR", LU: "FR", IT: "DE", ES: "DE", NL: "NL", BE: "NL",
    };
    return map[country] || "US";
  } catch {
    return "US";
  }
}

export async function loadRegion(): Promise<string> {
  const raw = await storage.getItem(KEY);
  if (raw) return raw;
  // First launch — auto-detect from device locale once
  const already = await storage.getItem(AUTO_DETECT_KEY);
  if (already) return "US";
  const detected = detectRegionFromLocale();
  await storage.setItem(KEY, detected);
  await storage.setItem(AUTO_DETECT_KEY, "1");
  return detected;
}

export async function saveRegion(code: string): Promise<void> {
  await storage.setItem(KEY, code);
  await storage.setItem(AUTO_DETECT_KEY, "1");
}

export function currencySymbol(currency: string): string {
  switch (currency) {
    case "USD": return "$";
    case "AUD": return "A$";
    case "CAD": return "C$";
    case "INR": return "₹";
    case "GBP": return "£";
    case "EUR": return "€";
    default: return "$";
  }
}

export function formatPrice(product: { price: number; price_local?: number; currency_symbol?: string; currency?: string }): string {
  const value = product.price_local ?? product.price;
  const sym = product.currency_symbol ?? (product.currency ? currencySymbol(product.currency) : "$");
  // INR: prefix with symbol and no decimals
  return `${sym}${value.toLocaleString()}`;
}

export function convertUsdTo(local: string, usd: number): number {
  const map: Record<string, number> = {
    USD: 1, INR: 83, GBP: 0.79, AUD: 1.52, EUR: 0.92, CAD: 1.36,
  };
  return Math.round(usd * (map[local] || 1));
}

export function convertLocalToUsd(local: string, amount: number): number {
  const map: Record<string, number> = {
    USD: 1, INR: 83, GBP: 0.79, AUD: 1.52, EUR: 0.92, CAD: 1.36,
  };
  const rate = map[local] || 1;
  return Math.max(1, Math.round(amount / rate));
}
