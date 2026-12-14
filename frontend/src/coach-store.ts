import { useSyncExternalStore } from "react";

export type Msg = { role: "user" | "nira"; text: string; follow_ups?: string[] };
export type ProductContext = { product_name: string; brand: string; key_ingredients?: string[] };

type CoachState = { messages: Msg[]; productContext?: ProductContext };

// One shared Ask NIRA conversation for the whole app session.
let state: CoachState = { messages: [] };
const listeners = new Set<() => void>();

function set(next: CoachState) {
  state = next;
  listeners.forEach((l) => l());
}

export const coachStore = {
  get: () => state,
  addMessage: (m: Msg) => set({ ...state, messages: [...state.messages, m] }),
  clearProduct: () => set({ messages: [], productContext: undefined }),
};

/** Opening Ask NIRA from a product starts a fresh conversation about that product. */
export function startCoachAbout(ctx: ProductContext) {
  set({ messages: [], productContext: ctx });
}

export function useCoach(): CoachState {
  return useSyncExternalStore(
    (l) => { listeners.add(l); return () => listeners.delete(l); },
    () => state,
    () => state,
  );
}
