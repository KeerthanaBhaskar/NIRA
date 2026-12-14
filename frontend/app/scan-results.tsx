import { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { loadFacePhoto, type ShrunkPhoto } from "@/src/face-photo";
import FacePhotoMap, { FindingList, type Finding } from "@/src/components/FacePhotoMap";
import DepthPicker from "@/src/components/DepthPicker";
import type { Profile as SkinProfile } from "@/src/types";

export default function ScanResults() {
  const router = useRouter();
  const [profile, setProfile] = useState<(SkinProfile & { findings?: Finding[] }) | null>(null);
  const [photo, setPhoto] = useState<ShrunkPhoto | null>(null);
  const [depth, setDepth] = useState("full");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      const id = await getDeviceId();
      setPhoto(await loadFacePhoto());
      try {
        const p = await api<SkinProfile & { findings?: Finding[] }>(`/profile/${id}`);
        setProfile(p);
        setDepth(p.routine_depth || "full");
      } catch {
        router.replace("/(tabs)");
      }
    })();
  }, [router]);

  const go = async (to: "/(tabs)" | "/shelf") => {
    setSaving(true);
    try {
      const id = await getDeviceId();
      await api(`/profile/${id}/prefs`, { method: "PATCH", body: JSON.stringify({ routine_depth: depth }) });
    } catch {}
    setSaving(false);
    if (to === "/shelf") router.replace({ pathname: "/shelf", params: { next: "home" } });
    else router.replace("/(tabs)");
  };

  if (!profile) {
    return (
      <View style={styles.loader}>
        <ActivityIndicator color={theme.color.brand} />
      </View>
    );
  }
  const findings = profile.findings || [];

  return (
    <SafeAreaView style={styles.root} edges={["top", "bottom"]} testID="scan-results-screen">
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.caption}>YOUR SKIN TODAY</Text>
        <Text style={styles.title}>Here&apos;s what we noticed.</Text>
        {!!profile.notes && <Text style={styles.notes}>{profile.notes}</Text>}

        {photo && findings.length > 0 && <FacePhotoMap photo={photo} findings={findings} maxWidth={photo.height > photo.width ? 240 : 320} />}

        {findings.length > 0 ? (
          <FindingList findings={findings} />
        ) : (
          <View style={styles.clear} testID="scan-results-clear">
            <Feather name="sun" size={18} color={theme.color.brand} />
            <Text style={styles.clearTxt}>Nothing stood out — your skin looks balanced. We&apos;ll keep it that way.</Text>
          </View>
        )}

        <Text style={styles.typeLine}>Skin type: <Text style={{ fontWeight: "700" }}>{profile.skin_type}</Text></Text>

        <Text style={styles.section}>HOW MANY STEPS DO YOU WANT?</Text>
        <DepthPicker value={depth} onChange={setDepth} />

        <Pressable testID="scan-results-shelf" onPress={() => go("/shelf")} style={styles.shelfCard} disabled={saving}>
          <Feather name="archive" size={18} color={theme.color.brand} />
          <View style={{ flex: 1 }}>
            <Text style={styles.shelfTitle}>Already have products?</Text>
            <Text style={styles.shelfBody}>Add them and we&apos;ll build around what you own — only swapping what doesn&apos;t suit you.</Text>
          </View>
          <Feather name="chevron-right" size={18} color={theme.color.muted} />
        </Pressable>
        <Text style={styles.disclaimer}>Your photo stays on this phone. This is cosmetic guidance, not a medical diagnosis.</Text>
      </ScrollView>
      <View style={styles.footer}>
        <Pressable testID="scan-results-continue" onPress={() => go("/(tabs)")} style={styles.cta} disabled={saving}>
          {saving ? <ActivityIndicator color={theme.color.onSurfaceInverse} /> : <Text style={styles.ctaTxt}>See my routine</Text>}
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
  scroll: { padding: theme.space.lg, paddingBottom: theme.space.xxl, gap: theme.space.md, width: "100%", maxWidth: 640, alignSelf: "center" },
  caption: { ...typography.caption },
  title: { ...typography.displayL },
  notes: { ...typography.body },
  clear: { flexDirection: "row", gap: theme.space.md, padding: theme.space.md, borderRadius: theme.radius.md, backgroundColor: theme.color.brandTertiary, alignItems: "center" },
  clearTxt: { flex: 1, color: theme.color.onBrandTertiary, fontSize: 14 },
  typeLine: { fontSize: 14, color: theme.color.onSurfaceSecondary, textTransform: "capitalize" },
  section: { ...typography.caption, marginTop: theme.space.md },
  shelfCard: { flexDirection: "row", alignItems: "center", gap: theme.space.md, padding: theme.space.md, borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.borderStrong, marginTop: theme.space.sm, minHeight: 64 },
  shelfTitle: { fontSize: 15, fontWeight: "600", color: theme.color.onSurface },
  shelfBody: { fontSize: 13, color: theme.color.onSurfaceSecondary, marginTop: 2, lineHeight: 18 },
  disclaimer: { fontSize: 11, color: theme.color.muted, textAlign: "center", marginTop: theme.space.sm },
  footer: { padding: theme.space.lg, borderTopWidth: 1, borderTopColor: theme.color.divider },
  cta: { backgroundColor: theme.color.surfaceInverse, borderRadius: theme.radius.pill, minHeight: 52, alignItems: "center", justifyContent: "center", width: "100%", maxWidth: 640, alignSelf: "center" },
  ctaTxt: { color: theme.color.onSurfaceInverse, fontWeight: "600", fontSize: 15 },
});
