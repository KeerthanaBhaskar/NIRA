import * as Notifications from "expo-notifications";
import { Platform } from "react-native";

import { storage } from "./storage";

const KEY = "aura_reminders_v1";
const AM_ID = "aura-am-reminder";
const PM_ID = "aura-pm-reminder";

export type ReminderSettings = {
  enabled: boolean;
  amHour: number;
  amMinute: number;
  pmHour: number;
  pmMinute: number;
};

const DEFAULT: ReminderSettings = {
  enabled: false,
  amHour: 8,
  amMinute: 0,
  pmHour: 21,
  pmMinute: 30,
};

export async function loadReminderSettings(): Promise<ReminderSettings> {
  const raw = await storage.getItem(KEY);
  if (!raw) return DEFAULT;
  try {
    return { ...DEFAULT, ...JSON.parse(raw) };
  } catch {
    return DEFAULT;
  }
}

async function saveReminderSettings(s: ReminderSettings) {
  await storage.setItem(KEY, JSON.stringify(s));
}

export async function ensureNotificationPermissions(): Promise<boolean> {
  const current = await Notifications.getPermissionsAsync();
  if (current.granted) return true;
  if (!current.canAskAgain) return false;
  const req = await Notifications.requestPermissionsAsync();
  return req.granted;
}

async function cancelAll() {
  try {
    await Notifications.cancelScheduledNotificationAsync(AM_ID);
  } catch {}
  try {
    await Notifications.cancelScheduledNotificationAsync(PM_ID);
  } catch {}
}

export async function applyReminders(next: ReminderSettings): Promise<void> {
  await saveReminderSettings(next);
  await cancelAll();
  if (!next.enabled) return;

  if (Platform.OS === "android") {
    await Notifications.setNotificationChannelAsync("routine", {
      name: "Routine reminders",
      importance: Notifications.AndroidImportance.DEFAULT,
    });
  }

  await Notifications.scheduleNotificationAsync({
    identifier: AM_ID,
    content: {
      title: "Good morning ☀️",
      body: "Time for your AM ritual — cleanse, treat, and protect.",
    },
    trigger: {
      type: Notifications.SchedulableTriggerInputTypes.DAILY,
      hour: next.amHour,
      minute: next.amMinute,
    },
  });

  await Notifications.scheduleNotificationAsync({
    identifier: PM_ID,
    content: {
      title: "Evening ritual 🌙",
      body: "Wind down with your PM routine — your skin repairs while you rest.",
    },
    trigger: {
      type: Notifications.SchedulableTriggerInputTypes.DAILY,
      hour: next.pmHour,
      minute: next.pmMinute,
    },
  });
}

export function formatTime(hour: number, minute: number): string {
  const h = ((hour + 11) % 12) + 1;
  const suffix = hour < 12 ? "AM" : "PM";
  const m = String(minute).padStart(2, "0");
  return `${h}:${m} ${suffix}`;
}
