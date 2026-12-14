import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";
import * as Location from "expo-location";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { storage } from "@/src/storage";
import type { Profile, RoutineResponse } from "@/src/types";
import { STEP_LABELS, CONCERN_LABELS } from "@/src/types";
import { loadBudget, loadOverrides, applyOverrides } from "@/src/routine-store";
import { loadRegion, formatPrice } from "@/src/region-store";
import AskNira from "@/src/components/AskNira";
import MoodImage from "@/src/components/MoodImage";

const HERO =
  require("../../assets/images/hero-home.jpg");

const COMPLETED_KEY = "aura_completed_today";

type TrendingProduct = {
  id: string;
  name: string;
  brand: string;
  step: string;
  image: string;
  price_local: number;
  currency_symbol: string;
  retailers: { name: string; url: string }[];
};

type TrendingResponse = {
  region: string;
  week: string;
  products: TrendingProduct[];
  attribution: string;
};

export default function Home() {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [amProducts, setAmProducts] = useState<any[]>([]);
  const [pmProducts, setPmProducts] = useState<any[]>([]);
  const [mode, setMode] = useState<"am" | "pm">(new Date().getHours() < 17 ? "am" : "pm");
  const [completed, setCompleted] = useState<Record<string, boolean>>({});
  const [trending, setTrending] = useState<TrendingResponse | null>(null);
  const [region, setRegion] = useState("US");
  const [weatherTip, setWeatherTip] = useState<any>(null);
  const [weatherDenied, setWeatherDenied] = useState(false);
  const [askOpen, setAskOpen] = useState(false);

  const load = useCallback(async () => {
    const id = await getDeviceId();
    const b = await loadBudget();
    const overrides = await loadOverrides();
    const currentRegion = await loadRegion();
    setRegion(currentRegion);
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
        body: JSON.stringify({ device_id: id, max_budget: maxBudget, region: currentRegion }),
      });
      const am = await applyOverrides("am", r.am, overrides, currentRegion);
      const pm = await applyOverrides("pm", r.pm, overrides, currentRegion);
      setAmProducts(am);
      setPmProducts(pm);
    } catch {
      setProfile(null);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
    // Trending fetched lazily so it doesn't block the primary UI.
    api<TrendingResponse>(`/trending?region=${currentRegion}`)
      .then(setTrending)
      .catch(() => setTrending(null));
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

  const requestWeather = async () => {
    const existing = await Location.getForegroundPermissionsAsync();
    if (!existing.granted) {
      if (!existing.canAskAgain) { setWeatherDenied(true); return; }
      const r = await Location.requestForegroundPermissionsAsync();
      if (!r.granted) { setWeatherDenied(true); return; }
    }
    try {
      const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Low });
      const tip = await api<any>("/weather/tip", {
        method: "POST",
        body: JSON.stringify({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      });
      setWeatherTip(tip);
    } catch { setWeatherDenied(true); }
  };

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="home-screen">
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
      >
        <View style={styles.topRow}>
          <Text style={styles.caption} testID="home-caption">GOOD {new Date().getHours() < 12 ? "MORNING" : new Date().getHours() < 17 ? "AFTERNOON" : "EVENING"}</Text>
          <Pressable testID="home-profile-btn" accessibilityLabel="Open profile" onPress={() => router.push("/profile")} style={styles.profileBtn}>
            <Feather name="user" size={18} color={theme.color.onSurface} />
          </Pressable>
        </View>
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

        {!weatherDenied && (
          weatherTip ? (
            <View style={styles.weatherCard} testID="home-weather-tip">
              <Feather name={weatherTip.icon || "sun"} size={18} color={theme.color.brand} />
              <View style={{ flex: 1 }}>
                <Text style={styles.weatherHead}>{weatherTip.headline}</Text>
                <Text style={styles.weatherBody}>{weatherTip.body}</Text>
                <Text style={styles.weatherMeta}>UV {weatherTip.uv_index ?? "-"} · Humidity {weatherTip.humidity ?? "-"}%</Text>
              </View>
            </View>
          ) : (
            <Pressable testID="home-weather-ask" onPress={requestWeather} style={styles.weatherAsk}>
              <Feather name="map-pin" size={14} color={theme.color.onSurface} />
              <Text style={styles.weatherAskTxt}>Tune today&apos;s ritual to your weather</Text>
            </Pressable>
          )
        )}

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
                onLongPress={() => router.push(p.owned ? "/shelf" : `/product/${p.id}`)}
                style={[styles.stepRow, done && styles.stepRowDone]}
              >
                <View style={styles.stepIdx}>
                  <Text style={styles.stepIdxTxt}>{String(idx + 1).padStart(2, "0")}</Text>
                </View>
                <Pressable testID={`home-step-open-${idx}`} onPress={() => router.push(p.owned ? "/shelf" : `/product/${p.id}`)}>
                  <MoodImage step={p.step} productId={p.id} style={styles.stepImg} />
                </Pressable>
                <View style={{ flex: 1 }}>
                  <Text style={styles.stepStep}>{STEP_LABELS[p.step] || p.step}</Text>
                  <Text style={styles.stepName} numberOfLines={1}>{p.name}</Text>
                  <Text style={styles.stepBrand}>{p.brand}{p.owned ? " · yours" : p.replaces ? " · better fit" : ""}</Text>
                </View>
                <Feather name={done ? "check-circle" : "circle"} size={22} color={done ? theme.color.success : theme.color.muted} />
              </Pressable>
            );
          })
        )}

        <Pressable testID="home-shelf-card" onPress={() => router.push("/shelf")} style={styles.shelfCard}>
          <Feather name="archive" size={18} color={theme.color.brand} />
          <View style={{ flex: 1 }}>
            <Text style={styles.shelfTitle}>Using products already?</Text>
            <Text style={styles.shelfBody}>Add them and NIRA builds your routine around what you own.</Text>
          </View>
          <Feather name="chevron-right" size={18} color={theme.color.muted} />
        </Pressable>

        {trending && trending.products.length > 0 && (
          <View style={styles.trendingBlock} testID="home-trending">
            <View style={styles.trendingHeader}>
              <View>
                <Text style={styles.caption}>TRENDING · {trending.region} · {trending.week}</Text>
                <Text style={styles.trendingTitle}>What&apos;s popular near you</Text>
              </View>
              <Feather name="trending-up" size={20} color={theme.color.brand} />
            </View>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.trendingRow}>
              {trending.products.map((tp, idx) => (
                <Pressable
                  key={tp.id}
                  testID={`home-trending-${idx}`}
                  style={styles.trendingCard}
                  onPress={() => router.push(`/product/${tp.id}?step=${tp.step}`)}
                >
                  <MoodImage step={tp.step} variant={idx} style={styles.trendingImg} />
                  <View style={styles.trendingBody}>
                    <Text style={styles.trendingStep}>{STEP_LABELS[tp.step] || tp.step}</Text>
                    <Text style={styles.trendingName} numberOfLines={2}>{tp.name}</Text>
                    <Text style={styles.trendingBrand} numberOfLines={1}>{tp.brand}</Text>
                    <View style={styles.trendingFooter}>
                      <Text style={styles.trendingPrice}>~{tp.currency_symbol}{tp.price_local?.toLocaleString?.() ?? tp.price_local}</Text>
                      <Feather name="chevron-right" size={12} color={theme.color.muted} />
                    </View>
                  </View>
                </Pressable>
              ))}
            </ScrollView>
            <Text style={styles.trendingAttribution}>{trending.attribution}</Text>
          </View>
        )}

        <View style={{ height: theme.space.xxl }} />
      </ScrollView>

      <Pressable
        testID="home-ask-nira"
        onPress={() => setAskOpen(true)}
        style={styles.askChip}
      >
        <Feather name="message-circle" size={16} color={theme.color.onBrandPrimary} />
        <Text style={styles.askChipTxt}>Ask NIRA</Text>
      </Pressable>

      <AskNira visible={askOpen} onClose={() => setAskOpen(false)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  shelfCard: { flexDirection: "row", alignItems: "center", gap: theme.space.md, padding: theme.space.md, borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.borderStrong, marginTop: theme.space.lg, minHeight: 64 },
  shelfTitle: { fontSize: 15, fontWeight: "600", color: theme.color.onSurface },
  shelfBody: { fontSize: 13, color: theme.color.onSurfaceSecondary, marginTop: 2 },
  root: { flex: 1, backgroundColor: theme.color.surface },
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
  scroll: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md, paddingBottom: theme.space.xxxl + theme.space.xl, width: "100%", maxWidth: 720, alignSelf: "center" },
  topRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  profileBtn: { width: 44, height: 44, borderRadius: 22, borderWidth: 1, borderColor: theme.color.borderStrong, alignItems: "center", justifyContent: "center" },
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
  trendingBlock: { marginTop: theme.space.xl },
  trendingHeader: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    marginBottom: theme.space.md,
  },
  trendingTitle: { ...typography.displayM, marginTop: 4 },
  trendingRow: { gap: theme.space.md, paddingRight: theme.space.lg },
  trendingCard: {
    width: 158,
    borderWidth: 1,
    borderColor: theme.color.border,
    borderRadius: theme.radius.lg,
    backgroundColor: theme.color.surface,
    overflow: "hidden",
  },
  trendingImg: { width: "100%", height: 118, backgroundColor: theme.color.surfaceSecondary },
  trendingBody: { padding: theme.space.md, gap: 3 },
  trendingStep: { fontSize: 9, letterSpacing: 1.5, color: theme.color.muted, textTransform: "uppercase", fontWeight: "700" },
  trendingName: { fontSize: 13, lineHeight: 17, fontWeight: "500", color: theme.color.onSurface, marginTop: 4, height: 34, overflow: "hidden" },
  trendingBrand: { fontSize: 11, color: theme.color.muted },
  trendingFooter: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginTop: 6,
    paddingTop: 6,
    borderTopWidth: 1,
    borderTopColor: theme.color.divider,
  },
  trendingPrice: { fontFamily: theme.font.serif, fontSize: 14, color: theme.color.brand },
  trendingAttribution: { marginTop: theme.space.sm, fontSize: 10, color: theme.color.muted, fontStyle: "italic" },
  weatherCard: { flexDirection: "row", gap: theme.space.md, padding: theme.space.md, backgroundColor: theme.color.surfaceSecondary, borderRadius: theme.radius.md, marginBottom: theme.space.md, alignItems: "flex-start" },
  weatherHead: { fontSize: 14, fontWeight: "600", color: theme.color.onSurface, marginBottom: 2 },
  weatherBody: { fontSize: 13, color: theme.color.onSurfaceSecondary, lineHeight: 18 },
  weatherMeta: { fontSize: 10, color: theme.color.muted, marginTop: 4, letterSpacing: 0.5 },
  weatherAsk: { flexDirection: "row", gap: theme.space.sm, padding: theme.space.md, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.md, marginBottom: theme.space.md, alignItems: "center", borderStyle: "dashed" },
  weatherAskTxt: { fontSize: 13, color: theme.color.onSurface, fontWeight: "500" },
  askChip: { position: "absolute", right: theme.space.lg, bottom: theme.space.md, flexDirection: "row", gap: theme.space.sm, backgroundColor: theme.color.surfaceInverse, paddingHorizontal: 16, paddingVertical: 12, borderRadius: theme.radius.pill, alignItems: "center" },
  askChipTxt: { color: theme.color.onBrandPrimary, fontSize: 13, fontWeight: "600" },
});
