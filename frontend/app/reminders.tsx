import { useEffect, useState } from "react";
import { View, Text, StyleSheet, Pressable, Switch, ScrollView, Platform, ActivityIndicator } from "react-native";
import DateTimePicker from "@react-native-community/datetimepicker";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import {
  applyReminders,
  ensureNotificationPermissions,
  formatTime,
  loadReminderSettings,
  type ReminderSettings,
} from "@/src/reminders";

export default function Reminders() {
  const router = useRouter();
  const [settings, setSettings] = useState<ReminderSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const [picker, setPicker] = useState<"am" | "pm" | null>(null);
  const [permError, setPermError] = useState<string | null>(null);

  useEffect(() => {
    loadReminderSettings().then(setSettings);
  }, []);

  const update = async (patch: Partial<ReminderSettings>) => {
    if (!settings) return;
    const next = { ...settings, ...patch };
    setSettings(next);
    setSaving(true);
    try {
      if (next.enabled) {
        const ok = await ensureNotificationPermissions();
        if (!ok) {
          setPermError("Enable notifications in Settings to receive reminders.");
          setSettings({ ...next, enabled: false });
          await applyReminders({ ...next, enabled: false });
          setSaving(false);
          return;
        }
      }
      setPermError(null);
      await applyReminders(next);
    } catch (e) {
      setPermError("Could not schedule reminders on this device.");
    }
    setSaving(false);
  };

  if (!settings) {
    return (
      <View style={styles.loader} testID="reminders-loading">
        <ActivityIndicator color={theme.color.brand} />
      </View>
    );
  }

  const amDate = new Date(2020, 0, 1, settings.amHour, settings.amMinute);
  const pmDate = new Date(2020, 0, 1, settings.pmHour, settings.pmMinute);

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="reminders-screen">
      <View style={styles.header}>
        <Pressable testID="reminders-back" onPress={() => router.back()} style={styles.iconBtn}>
          <Feather name="arrow-left" size={20} color={theme.color.onSurface} />
        </Pressable>
        <Text style={styles.caption}>REMINDERS</Text>
      </View>

      <ScrollView contentContainerStyle={styles.body}>
        <Text style={styles.title}>Never miss a step.</Text>
        <Text style={styles.subtitle}>
          We&apos;ll send two gentle nudges each day — one for your AM ritual and one for your PM ritual. All notifications
          are local; nothing is sent from a server.
        </Text>

        <View style={styles.row}>
          <View style={{ flex: 1 }}>
            <Text style={styles.rowLabel}>Daily reminders</Text>
            <Text style={styles.rowMuted}>{settings.enabled ? "Scheduled" : "Off"}</Text>
          </View>
          <Switch
            testID="reminders-toggle"
            value={settings.enabled}
            onValueChange={(v) => update({ enabled: v })}
            trackColor={{ true: theme.color.brand, false: theme.color.surfaceTertiary }}
            thumbColor={theme.color.surface}
            disabled={saving}
          />
        </View>

        {permError && (
          <View style={styles.errBox} testID="reminders-err">
            <Feather name="alert-circle" size={16} color={theme.color.error} />
            <Text style={styles.errTxt}>{permError}</Text>
          </View>
        )}

        <Pressable
          testID="reminders-am-btn"
          style={[styles.row, !settings.enabled && styles.rowDisabled]}
          disabled={!settings.enabled}
          onPress={() => setPicker(picker === "am" ? null : "am")}
        >
          <View style={{ flex: 1 }}>
            <Text style={styles.rowLabel}>AM ritual</Text>
            <Text style={styles.rowMuted}>{formatTime(settings.amHour, settings.amMinute)}</Text>
          </View>
          <Feather name="chevron-right" size={18} color={theme.color.muted} />
        </Pressable>

        {picker === "am" && (
          <View style={styles.pickerWrap} testID="reminders-am-picker">
            <DateTimePicker
              value={amDate}
              mode="time"
              display={Platform.OS === "ios" ? "spinner" : "default"}
              onChange={(_, d) => {
                if (d) update({ amHour: d.getHours(), amMinute: d.getMinutes() });
                if (Platform.OS !== "ios") setPicker(null);
              }}
            />
          </View>
        )}

        <Pressable
          testID="reminders-pm-btn"
          style={[styles.row, !settings.enabled && styles.rowDisabled]}
          disabled={!settings.enabled}
          onPress={() => setPicker(picker === "pm" ? null : "pm")}
        >
          <View style={{ flex: 1 }}>
            <Text style={styles.rowLabel}>PM ritual</Text>
            <Text style={styles.rowMuted}>{formatTime(settings.pmHour, settings.pmMinute)}</Text>
          </View>
          <Feather name="chevron-right" size={18} color={theme.color.muted} />
        </Pressable>

        {picker === "pm" && (
          <View style={styles.pickerWrap} testID="reminders-pm-picker">
            <DateTimePicker
              value={pmDate}
              mode="time"
              display={Platform.OS === "ios" ? "spinner" : "default"}
              onChange={(_, d) => {
                if (d) update({ pmHour: d.getHours(), pmMinute: d.getMinutes() });
                if (Platform.OS !== "ios") setPicker(null);
              }}
            />
          </View>
        )}

        <Text style={styles.footnote}>
          Local notifications only work on your device. On Expo Go some devices may not receive them until you build the
          app — but the schedule will be preserved.
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.space.md,
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
  },
  iconBtn: { width: 40, height: 40, alignItems: "center", justifyContent: "center" },
  caption: { ...typography.caption },
  body: { paddingHorizontal: theme.space.lg, paddingBottom: theme.space.xxl },
  title: { ...typography.displayL, marginTop: theme.space.md },
  subtitle: { ...typography.body, marginTop: theme.space.sm, marginBottom: theme.space.xl },
  row: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: theme.space.md,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  rowDisabled: { opacity: 0.5 },
  rowLabel: { fontSize: 15, fontWeight: "500", color: theme.color.onSurface },
  rowMuted: { fontSize: 13, color: theme.color.muted, marginTop: 2 },
  pickerWrap: { paddingVertical: theme.space.sm, borderBottomWidth: 1, borderBottomColor: theme.color.divider },
  errBox: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.space.sm,
    padding: theme.space.md,
    borderRadius: theme.radius.md,
    backgroundColor: "#FBE9E5",
    marginTop: theme.space.md,
    marginBottom: theme.space.md,
  },
  errTxt: { color: theme.color.error, fontSize: 13, flex: 1 },
  footnote: { marginTop: theme.space.xl, fontSize: 12, color: theme.color.muted, fontStyle: "italic", lineHeight: 18 },
});
