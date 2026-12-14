import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, Alert } from "react-native";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { storage } from "@/src/storage";
import type { Profile } from "@/src/types";
import { CONCERN_LABELS, SKIN_TONES } from "@/src/types";
import FaceMap, { zonesFor } from "@/src/components/FaceMap";
import FacePhotoMap, { FindingList } from "@/src/components/FacePhotoMap";
import DepthPicker from "@/src/components/DepthPicker";
import { clearFacePhoto, loadFacePhoto, type ShrunkPhoto } from "@/src/face-photo";
import { fetchRegions, loadRegion, type Region } from "@/src/region-store";

const CONCERN_NOTES: Record<string, string> = {
  acne: "Breakouts usually cluster where oil glands are busiest. Gentle exfoliation and non-comedogenic textures help most.",
  hyperpigmentation: "Dark marks are leftover melanin. Daily SPF stops them deepening; vitamin C and niacinamide fade them over weeks.",
  dryness: "Your barrier is losing water faster than it holds it. Ceramides and a richer night cream rebuild it.",
  oiliness: "Extra sebum, often in the T-zone. Light gels and niacinamide balance it without stripping.",
  wrinkles: "Fine lines show where skin folds most. Retinoids at night and SPF by day are the proven pair.",
  dullness: "A build-up of dead cells scatters light. Mild acids and antioxidants bring back glow.",
  redness: "A sign of irritation or a reactive barrier. Fragrance-free, soothing formulas keep it calm.",
  large_pores: "Pores look bigger when filled with oil. BHA keeps them clear so they look smaller.",
  dehydration: "Skin short on water, not oil. Humectants like hyaluronic acid plump it back up.",
  dark_spots: "Spots from sun or old blemishes. Consistent SPF plus brightening serums fade them.",
  texture: "Uneven surface from slow cell turnover. Gentle exfoliation smooths it over time.",
  sun_damage: "Cumulative UV shows as spots and lines. Daily broad-spectrum SPF is non-negotiable.",
};

const CLIMATE_LABELS: Record<string, string> = {
  humid: "Hot & humid", dry: "Hot & dry", temperate: "Mild", cold: "Cold winters", varies: "Changes often",
};
const DEPTH_LABELS: Record<string, string> = { minimal: "3 steps", balanced: "4 steps", full: "Full 5-step" };
const AVOID_LABELS: Record<string, string> = {
  fragrance: "Fragrance", essential_oils: "Essential oils", alcohol: "Drying alcohol", strong_actives: "Strong actives",
};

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

  const [photo, setPhoto] = useState<ShrunkPhoto | null>(null);
  useFocusEffect(useCallback(() => { loadFacePhoto().then(setPhoto); }, []));

  const setDepth = async (depth: string) => {
    if (!profile) return;
    setProfile({ ...profile, routine_depth: depth });
    try {
      await api(`/profile/${deviceId}/prefs`, { method: "PATCH", body: JSON.stringify({ routine_depth: depth }) });
    } catch {}
  };

  const setTone = async (tone: string) => {
    if (!profile) return;
    setProfile({ ...profile, avatar_tone: tone });
    try {
      await api(`/profile/${deviceId}/tone`, { method: "PATCH", body: JSON.stringify({ avatar_tone: tone }) });
    } catch {}
  };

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
            await clearFacePhoto();
            router.replace("/welcome");
          },
        },
      ]
    );
  };

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="profile-screen">
      <ScrollView contentContainerStyle={styles.scroll}>
        <Pressable testID="profile-back" onPress={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))} style={styles.backBtn}>
          <Feather name="arrow-left" size={20} color={theme.color.onSurface} />
        </Pressable>
        <Text style={styles.caption}>PROFILE</Text>
        <Text style={styles.title}>Your skin, mapped.</Text>

        {profile ? (
          <>
            {profile.source === "scan" && photo ? (
              <>
                <FacePhotoMap photo={photo} findings={profile.findings || []} />
                {(profile.findings || []).length > 0 && <FindingList findings={profile.findings || []} />}
              </>
            ) : (
            <>
            <FaceMap tone={profile.avatar_tone} zones={zonesFor(profile.concern_zones, profile.concerns || [])} />
            <View style={styles.toneRow}>
              {SKIN_TONES.map((t) => (
                <Pressable
                  key={t.key}
                  testID={`profile-tone-${t.key}`}
                  accessibilityLabel={`${t.label} skin tone`}
                  onPress={() => setTone(t.key)}
                  hitSlop={8}
                  style={[styles.toneSwatch, { backgroundColor: t.color }, (profile.avatar_tone || "tone_3") === t.key && styles.toneSel]}
                />
              ))}
            </View>
            </>
            )}

            <Text style={[styles.cardLabel, { marginTop: theme.space.lg }]}>ROUTINE LENGTH</Text>
            <DepthPicker value={profile.routine_depth || "full"} onChange={setDepth} />
            <Pressable testID="profile-shelf-link" onPress={() => router.push("/shelf")} style={styles.shelfLink}>
              <Feather name="archive" size={16} color={theme.color.brand} />
              <Text style={styles.shelfLinkTxt}>My shelf — products I already use</Text>
              <Feather name="chevron-right" size={16} color={theme.color.muted} />
            </Pressable>

            {(profile.concerns || []).length > 0 && (
              <View style={styles.card}>
                <Text style={styles.cardLabel}>WHAT WE&apos;RE SEEING</Text>
                {(profile.concerns || []).map((c) => (
                  <View key={c} style={styles.noteRow} testID={`profile-concern-${c}`}>
                    <Text style={styles.noteTitle}>{CONCERN_LABELS[c] || c}</Text>
                    <Text style={styles.noteBody}>{CONCERN_NOTES[c] || "We'll tune your routine around this."}</Text>
                  </View>
                ))}
              </View>
            )}

            <View style={styles.prefRow}>
              <View style={styles.prefCell}>
                <Text style={styles.cardLabel}>CLIMATE</Text>
                <Text style={styles.prefValue}>{CLIMATE_LABELS[profile.climate || ""] || "—"}</Text>
              </View>
              <View style={styles.prefCell}>
                <Text style={styles.cardLabel}>ROUTINE</Text>
                <Text style={styles.prefValue}>{DEPTH_LABELS[profile.routine_depth || "full"]}</Text>
              </View>
            </View>
            {(profile.avoid || []).length > 0 && (
              <View style={styles.card}>
                <Text style={styles.cardLabel}>KEPT OUT OF YOUR ROUTINE</Text>
                <Text style={styles.cardValueSmall}>{(profile.avoid || []).map((a) => AVOID_LABELS[a] || a).join(" · ")}</Text>
              </View>
            )}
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
  scroll: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.sm, paddingBottom: theme.space.xxxl, width: "100%", maxWidth: 640, alignSelf: "center" },
  backBtn: { width: 44, height: 44, justifyContent: "center", marginBottom: theme.space.xs },
  shelfLink: { flexDirection: "row", alignItems: "center", gap: theme.space.sm, minHeight: 52, borderBottomWidth: 1, borderBottomColor: theme.color.divider, marginTop: theme.space.sm },
  shelfLinkTxt: { flex: 1, fontSize: 15, color: theme.color.onSurface },
  toneRow: { flexDirection: "row", justifyContent: "center", gap: theme.space.md, marginBottom: theme.space.md },
  toneSwatch: { width: 36, height: 36, borderRadius: 18, borderWidth: 2, borderColor: "transparent" },
  toneSel: { borderColor: theme.color.surfaceInverse, transform: [{ scale: 1.15 }] },
  noteRow: { marginTop: theme.space.sm, marginBottom: theme.space.sm },
  noteTitle: { fontSize: 15, fontWeight: "600", color: theme.color.onSurface, marginBottom: 2 },
  noteBody: { fontSize: 14, lineHeight: 20, color: theme.color.onSurfaceSecondary },
  prefRow: { flexDirection: "row", gap: theme.space.md, borderBottomWidth: 1, borderBottomColor: theme.color.divider, paddingVertical: theme.space.md },
  prefCell: { flex: 1 },
  prefValue: { fontSize: 16, color: theme.color.onSurface, fontWeight: "500" },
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
