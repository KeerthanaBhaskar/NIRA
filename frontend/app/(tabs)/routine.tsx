import { useCallback, useMemo, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl, Modal, FlatList } from "react-native";
import Slider from "@react-native-community/slider";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import type { Product, RoutineResponse, RoutineOverrides } from "@/src/types";
import { STEP_LABELS } from "@/src/types";
import SafetyBadges from "@/src/components/SafetyBadges";
import MoodImage from "@/src/components/MoodImage";
import {
  loadBudget, saveBudget, loadOverrides, setOverride, clearOverride, applyOverrides,
} from "@/src/routine-store";
import { loadRegion, fetchRegions, formatPrice, convertUsdTo, convertLocalToUsd, currencySymbol } from "@/src/region-store";

const PRESETS = [
  { key: "drugstore", label: "Drugstore", max: 100 },
  { key: "mid", label: "Mid-Tier", max: 250 },
  { key: "luxury", label: "Luxury", max: 500 },
] as const;

// Slider bounds in USD; converted to local currency for display.
const MIN_BUDGET_USD = 40;
const MAX_BUDGET_USD = 700;
const BUDGET_STEP_USD = 10;

export default function RoutineScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<"am" | "pm">("am");
  const [maxBudget, setMaxBudget] = useState<number>(250); // USD internally
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [routine, setRoutine] = useState<RoutineResponse | null>(null);
  const [amProducts, setAmProducts] = useState<Product[]>([]);
  const [pmProducts, setPmProducts] = useState<Product[]>([]);
  const [overrides, setOverridesState] = useState<RoutineOverrides>({ am: {}, pm: {} });
  const [swapping, setSwapping] = useState<{ time: "am" | "pm"; step: string; currentId: string } | null>(null);
  const [swapChoices, setSwapChoices] = useState<Product[]>([]);
  const [swapLoading, setSwapLoading] = useState(false);
  const [region, setRegion] = useState<string>("US");
  const [currency, setCurrency] = useState<string>("USD");
  const [symbol, setSymbol] = useState<string>("$");

  const load = useCallback(async (budget: number, overr?: RoutineOverrides, reg?: string) => {
    const id = await getDeviceId();
    const activeRegion = reg || region;
    try {
      const r = await api<RoutineResponse>(`/routine`, {
        method: "POST",
        body: JSON.stringify({ device_id: id, max_budget: budget, region: activeRegion }),
      });
      setRoutine(r);
      const ov = overr || overrides;
      const am = await applyOverrides("am", r.am, ov, activeRegion);
      const pm = await applyOverrides("pm", r.pm, ov, activeRegion);
      setAmProducts(am);
      setPmProducts(pm);
    } catch {}
    setLoading(false);
    setRefreshing(false);
  }, [overrides, region]);

  useFocusEffect(
    useCallback(() => {
      (async () => {
        const [b, ov, reg, regions] = await Promise.all([loadBudget(), loadOverrides(), loadRegion(), fetchRegions()]);
        setOverridesState(ov);
        setRegion(reg);
        const meta = regions.find((r) => r.code === reg);
        if (meta) {
          setCurrency(meta.currency);
          setSymbol(meta.currency_symbol || currencySymbol(meta.currency));
        }
        const bud = b.mode === "custom" ? (b.max || 250) : (PRESETS.find(p => p.key === b.tier)?.max || 250);
        setMaxBudget(bud);
        load(bud, ov, reg);
      })();
      // Run on focus only: depending on `load` (which changes with overrides) caused an infinite fetch loop.
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [])
  );

  const onSlideEnd = async (localValue: number) => {
    // The slider works in local currency; convert to USD before saving.
    const usd = convertLocalToUsd(currency, localValue);
    const rounded = Math.max(MIN_BUDGET_USD, Math.round(usd / BUDGET_STEP_USD) * BUDGET_STEP_USD);
    setMaxBudget(rounded);
    await saveBudget({ mode: "custom", max: rounded });
    setLoading(true);
    load(rounded);
  };

  const applyPreset = async (key: string, max: number) => {
    setMaxBudget(max);
    await saveBudget({ mode: "tier", tier: key, max });
    setLoading(true);
    load(max);
  };

  const openSwap = async (time: "am" | "pm", product: Product) => {
    setSwapping({ time, step: product.step, currentId: product.id });
    setSwapLoading(true);
    try {
      const res = await api<{ products: Product[] }>(`/products?step=${product.step}&time_of_day=${time}&region=${region}`);
      setSwapChoices(res.products);
    } catch {
      setSwapChoices([]);
    }
    setSwapLoading(false);
  };

  const chooseSwap = async (p: Product) => {
    if (!swapping) return;
    await setOverride(swapping.time, swapping.step, p.id);
    const ov = await loadOverrides();
    setOverridesState(ov);
    setSwapping(null);
    setSwapChoices([]);
    load(maxBudget, ov);
  };

  const clearSwapForStep = async () => {
    if (!swapping) return;
    await clearOverride(swapping.time, swapping.step);
    const ov = await loadOverrides();
    setOverridesState(ov);
    setSwapping(null);
    setSwapChoices([]);
    load(maxBudget, ov);
  };

  const items = mode === "am" ? amProducts : pmProducts;
  const total = useMemo(() => {
    const seen = new Map<string, number>();
    [...amProducts, ...pmProducts].forEach((p) => seen.set(p.id, p.price_local ?? p.price));
    return Array.from(seen.values()).reduce((s, v) => s + v, 0);
  }, [amProducts, pmProducts]);

  const displayMaxBudget = convertUsdTo(currency, maxBudget);
  const sliderMin = convertUsdTo(currency, MIN_BUDGET_USD);
  const sliderMax = convertUsdTo(currency, MAX_BUDGET_USD);
  const overBudget = total > displayMaxBudget;

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="routine-screen">
      <View style={styles.header}>
        <Text style={styles.caption}>YOUR REGIMEN</Text>
        <Text style={styles.title}>Set your budget.</Text>

        <View style={styles.budgetCard}>
          <View style={styles.budgetRow}>
            <View>
              <Text style={styles.budgetLabel}>Cap</Text>
              <Text style={styles.budgetValue} testID="routine-max-budget">{symbol}{displayMaxBudget.toLocaleString()}</Text>
            </View>
            <View style={{ alignItems: "flex-end" }}>
              <Text style={styles.budgetLabel}>Est. total</Text>
              <Text style={[styles.budgetValue, overBudget && { color: theme.color.error }]} testID="routine-total">
                {symbol}{total.toLocaleString()}
              </Text>
            </View>
          </View>
          <Slider
            testID="routine-budget-slider"
            style={styles.slider}
            minimumValue={sliderMin}
            maximumValue={sliderMax}
            step={Math.max(1, Math.round(sliderMax / 60))}
            value={displayMaxBudget}
            minimumTrackTintColor={theme.color.brand}
            maximumTrackTintColor={theme.color.surfaceTertiary}
            thumbTintColor={theme.color.surfaceInverse}
            onSlidingComplete={onSlideEnd}
          />
          <View style={styles.sliderMinMax}>
            <Text style={styles.sliderMinMaxTxt}>{symbol}{sliderMin.toLocaleString()}</Text>
            <Text style={styles.sliderMinMaxTxt}>{symbol}{sliderMax.toLocaleString()}+</Text>
          </View>
        </View>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.chipRow}
        >
          {PRESETS.map((b) => {
            const active = maxBudget === b.max;
            const localMax = convertUsdTo(currency, b.max);
            return (
              <Pressable
                key={b.key}
                testID={`budget-chip-${b.key}`}
                onPress={() => applyPreset(b.key, b.max)}
                style={[styles.presetChip, active && styles.presetChipActive]}
              >
                <Text style={[styles.presetLabel, active && styles.presetLabelActive]}>{b.label}</Text>
                <Text style={[styles.presetPrice, active && styles.presetPriceActive]}>{symbol}{localMax.toLocaleString()}</Text>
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
        </View>
      </View>

      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(maxBudget); }} />}
      >
        {loading ? (
          <ActivityIndicator style={{ marginTop: theme.space.xxl }} color={theme.color.brand} />
        ) : items.length === 0 ? (
          <View style={styles.empty}>
            <Text style={styles.emptyTxt}>No products found. Try a bigger budget.</Text>
          </View>
        ) : (
          items.map((p, idx) => (
            <RoutineCard
              key={p.id + p.step}
              product={p}
              index={idx}
              swapped={!!overrides[mode][p.step]}
              onSwap={() => openSwap(mode, p)}
              onView={() => router.push(p.owned ? "/shelf" : `/product/${p.id}`)}
            />
          ))
        )}
        <View style={{ height: theme.space.xxl }} />
      </ScrollView>

      <Modal
        visible={!!swapping}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setSwapping(null)}
      >
        <SafeAreaView style={styles.sheetRoot} testID="swap-sheet">
          <View style={styles.sheetHeader}>
            <View>
              <Text style={styles.sheetCaption}>SWAP</Text>
              <Text style={styles.sheetTitle}>
                Choose your {STEP_LABELS[swapping?.step || ""] || swapping?.step}
              </Text>
            </View>
            <Pressable testID="swap-close" onPress={() => setSwapping(null)} style={styles.iconBtn}>
              <Feather name="x" size={20} color={theme.color.onSurface} />
            </Pressable>
          </View>
          {swapLoading ? (
            <ActivityIndicator style={{ marginTop: theme.space.xl }} color={theme.color.brand} />
          ) : (
            <FlatList
              data={swapChoices}
              keyExtractor={(p) => p.id}
              contentContainerStyle={{ padding: theme.space.lg, paddingBottom: theme.space.xxxl }}
              ItemSeparatorComponent={() => <View style={{ height: 1, backgroundColor: theme.color.divider }} />}
              renderItem={({ item, index }) => {
                const isCurrent = item.id === swapping?.currentId;
                return (
                  <Pressable
                    testID={`swap-choice-${index}`}
                    onPress={() => chooseSwap(item)}
                    style={styles.swapRow}
                  >
                    <MoodImage step={item.step} productId={item.id} style={styles.swapImg} />
                    <View style={{ flex: 1 }}>
                      <View style={styles.swapMeta}>
                        <Text style={styles.swapTier}>{item.tier.toUpperCase()}</Text>
                        <Text style={styles.swapPrice}>{formatPrice(item)}</Text>
                      </View>
                      <Text style={styles.swapName} numberOfLines={1}>{item.name}</Text>
                      <Text style={styles.swapBrand}>{item.brand}</Text>
                      <View style={{ marginTop: 6 }}>
                        <SafetyBadges flags={item.safety_flags} compact />
                      </View>
                    </View>
                    {isCurrent ? (
                      <View style={styles.currentTag}>
                        <Feather name="check" size={12} color={theme.color.success} />
                        <Text style={styles.currentTagTxt}>Current</Text>
                      </View>
                    ) : (
                      <Feather name="chevron-right" size={18} color={theme.color.muted} />
                    )}
                  </Pressable>
                );
              }}
              ListFooterComponent={
                overrides[swapping?.time || "am"][swapping?.step || ""] ? (
                  <Pressable testID="swap-clear" style={styles.clearBtn} onPress={clearSwapForStep}>
                    <Feather name="rotate-ccw" size={14} color={theme.color.onSurface} />
                    <Text style={styles.clearTxt}>Reset to recommended</Text>
                  </Pressable>
                ) : null
              }
            />
          )}
        </SafeAreaView>
      </Modal>
    </SafeAreaView>
  );
}

function RoutineCard({
  product, index, swapped, onSwap, onView,
}: {
  product: Product; index: number; swapped: boolean;
  onSwap: () => void; onView: () => void;
}) {
  return (
    <Pressable testID={`routine-card-${index}`} style={styles.card} onPress={onView}>
      <View style={styles.cardTop}>
        <Text style={styles.cardStepNum}>{String(index + 1).padStart(2, "0")}</Text>
        <Text style={styles.cardStepLabel}>{STEP_LABELS[product.step] || product.step}</Text>
        {product.owned && (
          <View style={styles.swappedBadge} testID={`routine-owned-${index}`}>
            <Feather name="archive" size={9} color={theme.color.onBrandTertiary} />
            <Text style={styles.swappedBadgeTxt}>You own this</Text>
          </View>
        )}
        {!product.owned && !!product.replaces && (
          <View style={styles.swappedBadge}>
            <Feather name="repeat" size={9} color={theme.color.onBrandTertiary} />
            <Text style={styles.swappedBadgeTxt}>Better fit</Text>
          </View>
        )}
        {swapped && (
          <View style={styles.swappedBadge}>
            <Feather name="refresh-cw" size={9} color={theme.color.onBrandTertiary} />
            <Text style={styles.swappedBadgeTxt}>Your pick</Text>
          </View>
        )}
      </View>
      <View style={styles.cardBody}>
        <MoodImage step={product.step} productId={product.id} style={styles.cardImg} />
        <View style={{ flex: 1 }}>
          <Text style={styles.cardName}>{product.name}</Text>
          <Text style={styles.cardBrand}>{product.brand}{product.owned ? " · already on your shelf" : ` · ${formatPrice(product)}`}</Text>
          {!!product.replaces && (
            <Text style={styles.cardReplaces} testID={`routine-replaces-${index}`}>Instead of your {product.replaces}: {product.swap_reason}</Text>
          )}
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
          onPress={onSwap}
        >
          <Feather name="refresh-cw" size={13} color={theme.color.onSurface} />
          <Text style={styles.swapBtnTxt}>Swap</Text>
        </Pressable>
        <Pressable
          testID={`routine-view-${index}`}
          style={styles.viewBtn}
          onPress={onView}
        >
          <Text style={styles.viewBtnTxt}>View</Text>
          <Feather name="arrow-right" size={13} color={theme.color.onBrandPrimary} />
        </Pressable>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  cardReplaces: { fontSize: 12, lineHeight: 17, color: theme.color.onSurfaceSecondary, marginTop: 4 },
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
  budgetCard: {
    borderWidth: 1,
    borderColor: theme.color.border,
    borderRadius: theme.radius.lg,
    padding: theme.space.md,
    backgroundColor: theme.color.surfaceSecondary,
    marginBottom: theme.space.md,
  },
  budgetRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 4 },
  budgetLabel: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, fontWeight: "600" },
  budgetValue: { fontFamily: theme.font.serif, fontSize: 26, color: theme.color.onSurface, marginTop: 2 },
  slider: { height: 40 },
  sliderMinMax: { flexDirection: "row", justifyContent: "space-between", paddingHorizontal: 4, marginTop: -6 },
  sliderMinMaxTxt: { fontSize: 11, color: theme.color.muted },
  chipRow: { gap: theme.space.sm, paddingRight: theme.space.lg, height: 44, alignItems: "center" },
  presetChip: {
    flexShrink: 0,
    height: 36,
    paddingHorizontal: 14,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    justifyContent: "center",
    alignItems: "center",
    flexDirection: "row",
    gap: 6,
    backgroundColor: theme.color.surface,
  },
  presetChipActive: { backgroundColor: theme.color.surfaceInverse, borderColor: theme.color.surfaceInverse },
  presetLabel: { fontSize: 12, fontWeight: "600", color: theme.color.onSurface, letterSpacing: 0.3 },
  presetLabelActive: { color: theme.color.onSurfaceInverse },
  presetPrice: { fontSize: 11, color: theme.color.muted, fontWeight: "600" },
  presetPriceActive: { color: theme.color.brandTertiary },
  toggleWrap: { flexDirection: "row", alignItems: "center", justifyContent: "flex-start", marginTop: theme.space.md },
  toggle: { flexDirection: "row", backgroundColor: theme.color.surfaceSecondary, borderRadius: theme.radius.pill, padding: 3 },
  toggleBtn: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: theme.radius.pill },
  toggleBtnActive: { backgroundColor: theme.color.surfaceInverse },
  toggleTxt: { fontSize: 11, letterSpacing: 0.8, color: theme.color.onSurfaceSecondary, fontWeight: "600" },
  toggleTxtActive: { color: theme.color.onSurfaceInverse },
  scroll: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md },
  empty: { paddingVertical: theme.space.xxl, alignItems: "center" },
  emptyTxt: { ...typography.body, textAlign: "center" },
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
  swappedBadge: {
    flexDirection: "row",
    alignItems: "center",
    gap: 3,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: theme.radius.pill,
    backgroundColor: theme.color.brandTertiary,
    marginLeft: "auto",
  },
  swappedBadgeTxt: { fontSize: 10, color: theme.color.onBrandTertiary, fontWeight: "600" },
  cardBody: { flexDirection: "row", gap: theme.space.md },
  cardImg: { width: 70, height: 70, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary },
  cardName: { ...typography.bodyLg, fontWeight: "500", marginBottom: 2 },
  cardBrand: { ...typography.body, marginBottom: 6 },
  ingRow: { flexDirection: "row", flexWrap: "wrap", gap: 4 },
  ingChip: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: theme.radius.sm, backgroundColor: theme.color.brandTertiary },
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

  // sheet
  sheetRoot: { flex: 1, backgroundColor: theme.color.surface },
  sheetHeader: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    padding: theme.space.lg,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  sheetCaption: { ...typography.caption, marginBottom: theme.space.xs },
  sheetTitle: { ...typography.displayM },
  iconBtn: { width: 36, height: 36, alignItems: "center", justifyContent: "center" },
  swapRow: { flexDirection: "row", alignItems: "center", gap: theme.space.md, paddingVertical: theme.space.md },
  swapImg: { width: 60, height: 60, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary },
  swapMeta: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  swapTier: { fontSize: 9, letterSpacing: 1.5, color: theme.color.muted, fontWeight: "700" },
  swapPrice: { fontFamily: theme.font.serif, fontSize: 16, color: theme.color.brand },
  swapName: { fontSize: 14, color: theme.color.onSurface, fontWeight: "500", marginTop: 2 },
  swapBrand: { fontSize: 12, color: theme.color.muted, marginTop: 2 },
  currentTag: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: theme.radius.pill,
    backgroundColor: "#F1F4EC",
    borderWidth: 1,
    borderColor: theme.color.success,
  },
  currentTagTxt: { fontSize: 10, color: theme.color.success, fontWeight: "700" },
  clearBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    marginTop: theme.space.xl,
    paddingVertical: 12,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
  },
  clearTxt: { fontSize: 13, fontWeight: "600", color: theme.color.onSurface },
});
