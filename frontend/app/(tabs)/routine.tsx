import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { Image } from "expo-image";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { Feather } from "@expo/vector-icons";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { storage } from "@/src/storage";
import type { Product, RoutineResponse } from "@/src/types";
import { STEP_LABELS } from "@/src/types";
import SafetyBadges from "@/src/components/SafetyBadges";

const BUDGET_KEY = "aura_budget";
const BUDGETS = [
  { key: "drugstore", label: "Drugstore", range: "$5–$25" },
  { key: "mid", label: "Mid-Tier", range: "$25–$80" },
  { key: "luxury", label: "Luxury", range: "$80+" },
] as const;

export default function RoutineScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<"am" | "pm">("am");
  const [budget, setBudget] = useState<"drugstore" | "mid" | "luxury">("mid");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [routine, setRoutine] = useState<RoutineResponse | null>(null);

  const load = useCallback(async (b?: "drugstore" | "mid" | "luxury") => {
    const id = await getDeviceId();
    const chosen = b || budget;
    try {
      const r = await api<RoutineResponse>(`/routine`, {
        method: "POST",
        body: JSON.stringify({ device_id: id, budget: chosen }),
      });
      setRoutine(r);
    } catch {}
    setLoading(false);
    setRefreshing(false);
  }, [budget]);

  useFocusEffect(
    useCallback(() => {
      (async () => {
        const stored = (await storage.getItem(BUDGET_KEY)) as any;
        if (stored) setBudget(stored);
        load(stored || budget);
      })();
    }, [load])
  );

  const changeBudget = async (b: "drugstore" | "mid" | "luxury") => {
    setBudget(b);
    await storage.setItem(BUDGET_KEY, b);
    setLoading(true);
    load(b);
  };

  const items = mode === "am" ? routine?.am || [] : routine?.pm || [];
  const total = items.reduce((s, p) => s + p.price, 0);

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="routine-screen">
      <View style={styles.header}>
        <Text style={styles.caption}>YOUR REGIMEN</Text>
        <Text style={styles.title}>Curated to your budget.</Text>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.chipRow}
        >
          {BUDGETS.map((b) => {
            const active = budget === b.key;
            return (
              <Pressable
                key={b.key}
                testID={`budget-chip-${b.key}`}
                onPress={() => changeBudget(b.key)}
                style={[styles.budgetChip, active && styles.budgetChipActive]}
              >
                <Text style={[styles.budgetLabel, active && styles.budgetLabelActive]}>{b.label}</Text>
                <Text style={[styles.budgetRange, active && styles.budgetRangeActive]}>{b.range}</Text>
              </Pressable>
            );
          })}
        </ScrollView>

        <View style={styles.toggleWrap}>
          <View style={styles.toggle}>
            <Pressable
              testID="routine-toggle-am"
              onPress={() => setMode("am")}
              style={[styles.toggleBtn, mode === "am" && styles.toggleBtnActive]}
            >
              <Text style={[styles.toggleTxt, mode === "am" && styles.toggleTxtActive]}>AM Routine</Text>
            </Pressable>
            <Pressable
              testID="routine-toggle-pm"
              onPress={() => setMode("pm")}
              style={[styles.toggleBtn, mode === "pm" && styles.toggleBtnActive]}
            >
              <Text style={[styles.toggleTxt, mode === "pm" && styles.toggleTxtActive]}>PM Routine</Text>
            </Pressable>
          </View>
          <Text style={styles.total} testID="routine-total">${total}</Text>
        </View>
      </View>

      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
      >
        {loading ? (
          <ActivityIndicator style={{ marginTop: theme.space.xxl }} color={theme.color.brand} />
        ) : (
          items.map((p, idx) => <RoutineCard key={p.id} product={p} index={idx} router={router} />)
        )}
        <View style={{ height: theme.space.xxl }} />
      </ScrollView>
    </SafeAreaView>
  );
}

function RoutineCard({ product, index, router }: { product: Product; index: number; router: ReturnType<typeof useRouter> }) {
  return (
    <Pressable
      testID={`routine-card-${index}`}
      style={styles.card}
      onPress={() => router.push(`/product/${product.id}`)}
    >
      <View style={styles.cardTop}>
        <Text style={styles.cardStepNum}>{String(index + 1).padStart(2, "0")}</Text>
        <Text style={styles.cardStepLabel}>{STEP_LABELS[product.step] || product.step}</Text>
      </View>
      <View style={styles.cardBody}>
        <Image source={product.image} style={styles.cardImg} contentFit="cover" />
        <View style={{ flex: 1 }}>
          <Text style={styles.cardName}>{product.name}</Text>
          <Text style={styles.cardBrand}>{product.brand} · ${product.price}</Text>
          <View style={styles.ingRow}>
            {product.key_ingredients.slice(0, 3).map((ing) => (
              <View key={ing} style={styles.ingChip}>
                <Text style={styles.ingChipTxt}>{ing}</Text>
              </View>
            ))}
          </View>
        </View>
      </View>
      <View style={styles.safetyRow}>
        <SafetyBadges flags={product.safety_flags} compact />
      </View>
      <View style={styles.cardActions}>
        <Pressable
          testID={`routine-swap-${index}`}
          style={styles.swapBtn}
          onPress={() => router.push(`/product/${product.id}?swap=1`)}
        >
          <Feather name="refresh-cw" size={13} color={theme.color.onSurface} />
          <Text style={styles.swapBtnTxt}>Swap</Text>
        </Pressable>
        <Pressable
          testID={`routine-view-${index}`}
          style={styles.viewBtn}
          onPress={() => router.push(`/product/${product.id}`)}
        >
          <Text style={styles.viewBtnTxt}>View</Text>
          <Feather name="arrow-right" size={13} color={theme.color.onBrandPrimary} />
        </Pressable>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: {
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.md,
    paddingBottom: theme.space.md,
    backgroundColor: theme.color.surface,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayL, marginBottom: theme.space.md },
  chipRow: { gap: theme.space.sm, paddingRight: theme.space.lg, height: 56, alignItems: "center" },
  budgetChip: {
    flexShrink: 0,
    height: 44,
    paddingHorizontal: 16,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    justifyContent: "center",
    alignItems: "flex-start",
    backgroundColor: theme.color.surface,
  },
  budgetChipActive: { backgroundColor: theme.color.surfaceInverse, borderColor: theme.color.surfaceInverse },
  budgetLabel: { fontSize: 12, fontWeight: "600", color: theme.color.onSurface, letterSpacing: 0.4 },
  budgetLabelActive: { color: theme.color.onSurfaceInverse },
  budgetRange: { fontSize: 10, color: theme.color.muted, marginTop: 1 },
  budgetRangeActive: { color: theme.color.brandTertiary },
  toggleWrap: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: theme.space.md },
  toggle: { flexDirection: "row", backgroundColor: theme.color.surfaceSecondary, borderRadius: theme.radius.pill, padding: 3 },
  toggleBtn: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: theme.radius.pill },
  toggleBtnActive: { backgroundColor: theme.color.surfaceInverse },
  toggleTxt: { fontSize: 11, letterSpacing: 0.8, color: theme.color.onSurfaceSecondary, fontWeight: "600" },
  toggleTxtActive: { color: theme.color.onSurfaceInverse },
  total: { fontFamily: theme.font.serif, fontSize: 22, color: theme.color.onSurface },
  scroll: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md },
  card: {
    borderWidth: 1,
    borderColor: theme.color.border,
    borderRadius: theme.radius.lg,
    padding: theme.space.md,
    marginBottom: theme.space.md,
    backgroundColor: theme.color.surface,
  },
  cardTop: { flexDirection: "row", alignItems: "center", gap: theme.space.sm, marginBottom: theme.space.sm },
  cardStepNum: { fontFamily: theme.font.serif, fontSize: 16, color: theme.color.brand },
  cardStepLabel: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, textTransform: "uppercase", fontWeight: "600" },
  cardBody: { flexDirection: "row", gap: theme.space.md },
  cardImg: { width: 70, height: 70, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary },
  cardName: { ...typography.bodyLg, fontWeight: "500", marginBottom: 2 },
  cardBrand: { ...typography.body, marginBottom: 6 },
  ingRow: { flexDirection: "row", flexWrap: "wrap", gap: 4 },
  ingChip: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: theme.radius.sm,
    backgroundColor: theme.color.brandTertiary,
  },
  ingChipTxt: { fontSize: 10, color: theme.color.onBrandTertiary, fontWeight: "600" },
  safetyRow: { marginTop: theme.space.md },
  cardActions: { flexDirection: "row", gap: theme.space.sm, marginTop: theme.space.md },
  swapBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    paddingVertical: 10,
    borderRadius: theme.radius.pill,
  },
  swapBtnTxt: { fontSize: 12, fontWeight: "600", color: theme.color.onSurface },
  viewBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    backgroundColor: theme.color.surfaceInverse,
    paddingVertical: 10,
    borderRadius: theme.radius.pill,
  },
  viewBtnTxt: { fontSize: 12, fontWeight: "600", color: theme.color.onBrandPrimary },
});
