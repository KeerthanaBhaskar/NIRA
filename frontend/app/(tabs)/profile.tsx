import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, Alert } from "react-native";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { storage } from "@/src/storage";
import type { Profile } from "@/src/types";
import { CONCERN_LABELS } from "@/src/types";
import { fetchRegions, loadRegion, type Region } from "@/src/region-store";

export default function ProfileScreen() {
  const router = useRouter();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [deviceId, setDeviceId] = useState("");
  const [region, setRegion] = useState<Region | null>(null);

  const load = useCallback(async () => {
    const id = await getDeviceId();
    setDeviceId(id);
    const [regions, cur] = await Promise.all([fetchRegions(), loadRegion()]);
    setRegion(regions.find((r) => r.code === cur) || null);
    try {
      const p = await api<Profile>(`/profile/${id}`);
      setProfile(p);
    } catch {
      setProfile(null);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const reset = () => {
    Alert.alert(
      "Reset profile?",
      "This will remove your skin analysis and start over.",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Reset",
          style: "destructive",
          onPress: async () => {
            await storage.removeItem("aura_completed_today");
            await storage.removeItem("aura_budget");
            await storage.removeItem("aura_device_id");
            router.replace("/welcome");
          },
        },
      ]
    );
  };

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="profile-screen">
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.caption}>ACCOUNT</Text>
        <Text style={styles.title}>Your skin, in your words.</Text>

        {profile ? (
          <>
            <View style={styles.card}>
              <Text style={styles.cardLabel}>SKIN TYPE</Text>
              <Text style={styles.cardValue}>{profile.skin_type}</Text>
            </View>

            <View style={styles.card}>
              <Text style={styles.cardLabel}>SOURCE</Text>
              <Text style={styles.cardValue} testID="profile-source">
                {profile.source === "scan" ? "AI Face Scan" : "Skincare Quiz"}
              </Text>
            </View>

            <View style={styles.card}>
              <Text style={styles.cardLabel}>SENSITIVITY</Text>
              <Text style={styles.cardValue}>{profile.sensitivity}</Text>
            </View>

            <View style={styles.card}>
              <Text style={styles.cardLabel}>CONCERNS</Text>
              <View style={styles.chipWrap}>
                {(profile.concerns || []).length === 0 && (
                  <Text style={styles.cardValueSmall}>None recorded.</Text>
                )}
                {(profile.concerns || []).map((c) => (
                  <View key={c} style={styles.chip}>
                    <Text style={styles.chipTxt}>{CONCERN_LABELS[c] || c}</Text>
                  </View>
                ))}
              </View>
            </View>

            {profile.notes && (
              <View style={styles.card}>
                <Text style={styles.cardLabel}>NOTES</Text>
                <Text style={styles.cardNote}>{profile.notes}</Text>
              </View>
            )}
          </>
        ) : (
          <View style={styles.emptyCard}>
            <Text style={styles.emptyTitle}>No profile yet</Text>
            <Text style={styles.emptyBody}>Complete a scan or quiz to see your skin analysis here.</Text>
          </View>
        )}

        <Pressable
          testID="profile-region"
          style={styles.regionRow}
          onPress={() => router.push("/region")}
        >
          <View style={{ flex: 1 }}>
            <Text style={styles.regionLabel}>SHOP REGION</Text>
            <View style={styles.regionValueRow}>
              <Text style={styles.regionFlag}>{region?.flag || "🌎"}</Text>
              <View>
                <Text style={styles.regionValue} testID="profile-region-value">
                  {region?.label || "Choose region"}
                </Text>
                <Text style={styles.regionCurrency}>Prices via {region?.currency || "USD"}</Text>
              </View>
            </View>
          </View>
          <Feather name="chevron-right" size={20} color={theme.color.muted} />
        </Pressable>

        <Pressable
          testID="profile-progress"
          style={styles.actionBtn}
          onPress={() => router.push("/progress")}
        >
          <Feather name="image" size={16} color={theme.color.onSurface} />
          <Text style={styles.actionBtnTxt}>Progress photos</Text>
        </Pressable>
        <Pressable
          testID="profile-reminders"
          style={styles.actionBtn}
          onPress={() => router.push("/reminders")}
        >
          <Feather name="bell" size={16} color={theme.color.onSurface} />
          <Text style={styles.actionBtnTxt}>Routine reminders</Text>
        </Pressable>
        <Pressable
          testID="profile-rescan"
          style={styles.actionBtn}
          onPress={() => router.push("/scan")}
        >
          <Feather name="camera" size={16} color={theme.color.onSurface} />
          <Text style={styles.actionBtnTxt}>Re-scan face</Text>
        </Pressable>
        <Pressable
          testID="profile-retake-quiz"
          style={styles.actionBtn}
          onPress={() => router.push("/quiz")}
        >
          <Feather name="edit-3" size={16} color={theme.color.onSurface} />
          <Text style={styles.actionBtnTxt}>Retake quiz</Text>
        </Pressable>

        <Pressable testID="profile-reset" style={styles.resetBtn} onPress={reset}>
          <Text style={styles.resetTxt}>Reset profile</Text>
        </Pressable>

        <Text style={styles.deviceIdCaption}>Device ID: {deviceId.slice(0, 14)}…</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  scroll: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md, paddingBottom: theme.space.xxxl },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayL, marginBottom: theme.space.lg },
  card: {
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
    paddingVertical: theme.space.md,
  },
  cardLabel: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, marginBottom: 6, fontWeight: "600" },
  cardValue: { ...typography.displayM, textTransform: "capitalize" },
  cardValueSmall: { ...typography.body },
  cardNote: { ...typography.bodyLg, fontStyle: "italic", color: theme.color.onSurfaceSecondary },
  chipWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: 4 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: theme.radius.pill,
    backgroundColor: theme.color.brandTertiary,
  },
  chipTxt: { fontSize: 12, color: theme.color.onBrandTertiary, fontWeight: "500" },
  emptyCard: { paddingVertical: theme.space.xl, alignItems: "center" },
  emptyTitle: { ...typography.displayM, marginBottom: theme.space.sm },
  emptyBody: { ...typography.body, textAlign: "center" },
  actionBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    paddingVertical: 14,
    borderRadius: theme.radius.pill,
    marginTop: theme.space.md,
  },
  actionBtnTxt: { fontSize: 14, fontWeight: "600", color: theme.color.onSurface },
  resetBtn: { marginTop: theme.space.xl, paddingVertical: 12, alignItems: "center" },
  resetTxt: { color: theme.color.error, fontSize: 13, textDecorationLine: "underline" },
  deviceIdCaption: { textAlign: "center", color: theme.color.muted, fontSize: 11, marginTop: theme.space.lg },
  regionRow: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: theme.space.md,
    marginTop: theme.space.md,
    borderTopWidth: 1,
    borderTopColor: theme.color.divider,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  regionLabel: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, fontWeight: "600", marginBottom: 6 },
  regionValueRow: { flexDirection: "row", alignItems: "center", gap: theme.space.md },
  regionFlag: { fontSize: 30 },
  regionValue: { fontSize: 16, fontWeight: "500", color: theme.color.onSurface },
  regionCurrency: { fontSize: 12, color: theme.color.muted, marginTop: 2 },
});
