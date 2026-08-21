import { storage } from "./storage";

const DEVICE_ID_KEY = "aura_device_id";

function makeId() {
  return "dev-" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
}

export async function getDeviceId(): Promise<string> {
  const existing = await storage.getItem(DEVICE_ID_KEY);
  if (existing) return existing;
  const id = makeId();
  await storage.setItem(DEVICE_ID_KEY, id);
  return id;
}

export function backendUrl(): string {
  const url = process.env.EXPO_PUBLIC_BACKEND_URL;
  if (!url) throw new Error("EXPO_PUBLIC_BACKEND_URL missing");
  return url.replace(/\/$/, "");
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${backendUrl()}/api${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}
