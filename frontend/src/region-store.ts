import { storage } from "./storage";
import { api } from "./api";

const KEY = "aura_region_v1";

export type Region = {
  code: string;
  label: string;
  flag: string;
  currency: string;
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

export async function loadRegion(): Promise<string> {
  const raw = await storage.getItem(KEY);
  return raw || "US";
}

export async function saveRegion(code: string): Promise<void> {
  await storage.setItem(KEY, code);
}

export function currencySymbol(currency: string): string {
  switch (currency) {
    case "USD":
    case "AUD":
    case "CAD":
      return "$";
    case "INR":
      return "₹";
    case "GBP":
      return "£";
    case "EUR":
      return "€";
    default:
      return "$";
  }
}
