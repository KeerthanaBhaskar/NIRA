import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Feather } from "@expo/vector-icons";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { storage } from "@/src/storage";
import type { Profile, RoutineResponse } from "@/src/types";
import { STEP_LABELS, CONCERN_LABELS } from "@/src/types";
import { loadBudget, loadOverrides, applyOverrides } from "@/src/routine-store";
import { loadRegion } from "@/src/region-store";

const HERO =
  "https://images.unsplash.com/photo-1599847987657-881f11b92a75?crop=entropy&cs=srgb&fm=jpg&q=85";

const COMPLETED_KEY = "aura_completed_today";

export default function Home() {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [amProducts, setAmProducts] = useState<any[]>([]);
  const [pmProducts, setPmProducts] = useState<any[]>([]);
  const [mode, setMode] = useState<"am" | "pm">(new Date().getHours() < 17 ? "am" : "pm");
  const [completed, setCompleted] = useState<Record<string, boolean>>({});

  const load = useCallback(async () => {
    const id = await getDeviceId();
    const b = await loadBudget();
    const overrides = await loadOverrides();
    const region = await loadRegion();
    const completedRaw = await storage.getItem(COMPLETED_KEY);
    setCompleted(completedRaw ? JSON.parse(completedRaw) : {});
    const maxBudget = b.mode === "custom" ? (b.max || 250) : (
      b.tier === "drugstore" ? 100 : b.tier === "luxury" ? 500 : 250
    );
    try {
      const p = await api<Profile>(`/profile/${id}`);
      setProfile(p);
      const r = await api<RoutineResponse>(`/routine`, {
        method: "POST",
        body: JSON.stringify({ device_id: id, max_budget: maxBudget, region }),
      });
      const am = await applyOverrides("am", r.am, overrides, region);
      const pm = await applyOverrides("pm", r.pm, overrides, region);
      setAmProducts(am);
      setPmProducts(pm);
    } catch {
      setProfile(null);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load])
  );

  const toggleComplete = async (id: string) => {
    const next = { ...completed, [`${mode}-${id}`]: !completed[`${mode}-${id}`] };
    setCompleted(next);
    await storage.setItem(COMPLETED_KEY, JSON.stringify(next));
  };

  if (loading) {
    return (
      <View style={styles.loader} testID="home-loading">
        <ActivityIndicator color={theme.color.brand} />
      </View>
    );
  }

  const steps = mode === "am" ? amProducts : pmProducts;

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="home-screen">
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
      >
        <Text style={styles.caption} testID="home-caption">GOOD {new Date().getHours() < 12 ? "MORNING" : new Date().getHours() < 17 ? "AFTERNOON" : "EVENING"}</Text>
        <Text style={styles.greeting}>Your ritual, refined.</Text>

        {profile && (
          <View style={styles.profileChipRow}>
            <View style={styles.chip}>
              <Text style={styles.chipText}>{profile.skin_type} skin</Text>
            </View>
            {(profile.concerns || []).slice(0, 2).map((c) => (
              <View key={c} style={styles.chip}>
                <Text style={styles.chipText}>{CONCERN_LABELS[c] || c}</Text>
              </View>
            ))}
          </View>
        )}

        <View style={styles.heroCard}>
          <Image source={HERO} style={styles.heroImg} contentFit="cover" />
          <LinearGradient
            colors={["transparent", "rgba(46,44,43,0.85)"]}
            locations={[0.35, 1]}
            style={StyleSheet.absoluteFill}
          />
          <View style={styles.heroContent}>
            <Text style={styles.heroTitle}>Re-scan anytime.</Text>
            <Pressable
              testID="home-rescan-btn"
              style={styles.heroBtn}
              onPress={() => router.push("/scan")}
            >
              <Feather name="camera" size={13} color={theme.color.onSurface} />
              <Text style={styles.heroBtnText}>Face Scan</Text>
            </Pressable>
          </View>
        </View>

        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Today&apos;s Regimen</Text>
          <View style={styles.toggle}>
            <Pressable
              testID="home-toggle-am"
              onPress={() => setMode("am")}
              style={[styles.toggleBtn, mode === "am" && styles.toggleBtnActive]}
            >
              <Text style={[styles.toggleTxt, mode === "am" && styles.toggleTxtActive]}>AM</Text>
            </Pressable>
            <Pressable
              testID="home-toggle-pm"
              onPress={() => setMode("pm")}
              style={[styles.toggleBtn, mode === "pm" && styles.toggleBtnActive]}
            >
              <Text style={[styles.toggleTxt, mode === "pm" && styles.toggleTxtActive]}>PM</Text>
            </Pressable>
          </View>
        </View>

        {steps.length === 0 ? (
          <View style={styles.empty}>
            <Text style={styles.emptyText}>No regimen yet. Start with a face scan or a short quiz.</Text>
          </View>
        ) : (
          steps.map((p, idx) => {
            const key = `${mode}-${p.id}`;
            const done = !!completed[key];
            return (
              <Pressable
                key={p.id}
                testID={`home-step-${idx}`}
                onPress={() => toggleComplete(p.id)}
                onLongPress={() => router.push(`/product/${p.id}`)}
                style={[styles.stepRow, done && styles.stepRowDone]}
              >
                <View style={styles.stepIdx}>
                  <Text style={styles.stepIdxTxt}>{String(idx + 1).padStart(2, "0")}</Text>
                </View>
                <Image source={p.image} style={styles.stepImg} contentFit="cover" />
                <View style={{ flex: 1 }}>
                  <Text style={styles.stepStep}>{STEP_LABELS[p.step] || p.step}</Text>
                  <Text style={styles.stepName} numberOfLines={1}>{p.name}</Text>
                  <Text style={styles.stepBrand}>{p.brand}</Text>
                </View>
                <Feather name={done ? "check-circle" : "circle"} size={22} color={done ? theme.color.success : theme.color.muted} />
              </Pressable>
            );
          })
        )}

        <View style={{ height: theme.space.xxl }} />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
  scroll: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md, paddingBottom: theme.space.xl },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  greeting: { ...typography.displayL, marginBottom: theme.space.md },
  profileChipRow: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginBottom: theme.space.lg },
  chip: {
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: theme.radius.pill,
  },
  chipText: { fontSize: 11, color: theme.color.onSurfaceSecondary, textTransform: "capitalize" },
  heroCard: {
    borderRadius: theme.radius.lg,
    overflow: "hidden",
    height: 200,
    marginBottom: theme.space.xl,
    backgroundColor: theme.color.surfaceSecondary,
  },
  heroImg: { width: "100%", height: "100%" },
  heroContent: {
    position: "absolute",
    left: theme.space.lg,
    right: theme.space.lg,
    bottom: theme.space.lg,
    flexDirection: "row",
    alignItems: "flex-end",
    justifyContent: "space-between",
  },
  heroTitle: { ...typography.displayM, color: theme.color.onSurfaceInverse, flex: 1 },
  heroBtn: {
    backgroundColor: theme.color.surface,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: theme.radius.pill,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  heroBtnText: { fontSize: 13, fontWeight: "600", color: theme.color.onSurface },
  sectionHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: theme.space.md,
  },
  sectionTitle: { ...typography.displayM },
  toggle: {
    flexDirection: "row",
    backgroundColor: theme.color.surfaceSecondary,
    borderRadius: theme.radius.pill,
    padding: 3,
  },
  toggleBtn: { paddingHorizontal: 14, paddingVertical: 6, borderRadius: theme.radius.pill },
  toggleBtnActive: { backgroundColor: theme.color.surfaceInverse },
  toggleTxt: { fontSize: 12, letterSpacing: 1, color: theme.color.onSurfaceSecondary, fontWeight: "600" },
  toggleTxtActive: { color: theme.color.onSurfaceInverse },
  empty: { paddingVertical: theme.space.xl, alignItems: "center" },
  emptyText: { ...typography.body, textAlign: "center" },
  stepRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.space.md,
    paddingVertical: theme.space.md,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  stepRowDone: { opacity: 0.55 },
  stepIdx: { width: 24 },
  stepIdxTxt: { fontFamily: theme.font.serif, fontSize: 18, color: theme.color.muted },
  stepImg: { width: 52, height: 52, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary },
  stepStep: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, textTransform: "uppercase", marginBottom: 2 },
  stepName: { fontSize: 15, color: theme.color.onSurface, fontWeight: "500" },
  stepBrand: { fontSize: 12, color: theme.color.onSurfaceSecondary, marginTop: 2 },
});
