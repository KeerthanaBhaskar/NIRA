import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, FlatList } from "react-native";
import { Image } from "expo-image";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";

import { theme, typography } from "@/src/theme";
import { api } from "@/src/api";
import type { Product } from "@/src/types";
import { STEP_LABELS } from "@/src/types";
import { loadRegion, formatPrice } from "@/src/region-store";

const STEPS = ["all", "cleanser", "toner", "serum", "moisturizer", "sunscreen"];
const TIERS = [
  { key: "all", label: "All Tiers" },
  { key: "drugstore", label: "Drugstore" },
  { key: "mid", label: "Mid-Tier" },
  { key: "luxury", label: "Luxury" },
];

export default function Products() {
  const router = useRouter();
  const [products, setProducts] = useState<Product[]>([]);
  const [step, setStep] = useState<string>("all");
  const [tier, setTier] = useState<string>("all");

  const load = useCallback(async () => {
    const region = await loadRegion();
    const params = new URLSearchParams({ region });
    if (step !== "all") params.set("step", step);
    if (tier !== "all") params.set("tier", tier);
    const res = await api<{ products: Product[] }>(`/products?${params.toString()}`);
    setProducts(res.products);
  }, [step, tier]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="products-screen">
      <View style={styles.header}>
        <Text style={styles.caption}>SHELF</Text>
        <Text style={styles.title}>Every product, ingredient-first.</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
          {STEPS.map((s) => (
            <Pressable
              key={s}
              testID={`prod-step-${s}`}
              onPress={() => setStep(s)}
              style={[styles.chip, step === s && styles.chipActive]}
            >
              <Text style={[styles.chipTxt, step === s && styles.chipTxtActive]}>
                {s === "all" ? "All" : STEP_LABELS[s]}
              </Text>
            </Pressable>
          ))}
        </ScrollView>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={[styles.chipRow, { marginTop: 4 }]}>
          {TIERS.map((t) => (
            <Pressable
              key={t.key}
              testID={`prod-tier-${t.key}`}
              onPress={() => setTier(t.key)}
              style={[styles.chip, tier === t.key && styles.chipActive]}
            >
              <Text style={[styles.chipTxt, tier === t.key && styles.chipTxtActive]}>{t.label}</Text>
            </Pressable>
          ))}
        </ScrollView>
      </View>

      <FlatList
        data={products}
        keyExtractor={(p) => p.id}
        numColumns={2}
        columnWrapperStyle={{ gap: theme.space.md, paddingHorizontal: theme.space.lg }}
        contentContainerStyle={{ paddingTop: theme.space.md, paddingBottom: theme.space.xxl, gap: theme.space.md }}
        renderItem={({ item, index }) => (
          <Pressable
            testID={`prod-card-${index}`}
            style={styles.gridCard}
            onPress={() => router.push(`/product/${item.id}`)}
          >
            <Image source={item.image} style={styles.gridImg} contentFit="cover" />
            <Text style={styles.gridStep}>{STEP_LABELS[item.step] || item.step}</Text>
            <Text style={styles.gridName} numberOfLines={2}>{item.name}</Text>
            <Text style={styles.gridBrand}>{item.brand}</Text>
            <Text style={styles.gridPrice}>{formatPrice(item)}</Text>
          </Pressable>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: {
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.md,
    paddingBottom: theme.space.sm,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayL, marginBottom: theme.space.md },
  chipRow: { gap: theme.space.sm, paddingRight: theme.space.lg, height: 56, alignItems: "center" },
  chip: {
    flexShrink: 0,
    height: 36,
    paddingHorizontal: 14,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    justifyContent: "center",
  },
  chipActive: { backgroundColor: theme.color.surfaceInverse, borderColor: theme.color.surfaceInverse },
  chipTxt: { fontSize: 12, color: theme.color.onSurface, fontWeight: "500" },
  chipTxtActive: { color: theme.color.onSurfaceInverse },
  gridCard: {
    flex: 1,
    borderWidth: 1,
    borderColor: theme.color.border,
    borderRadius: theme.radius.lg,
    padding: theme.space.md,
    backgroundColor: theme.color.surface,
  },
  gridImg: { width: "100%", height: 130, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary, marginBottom: theme.space.sm },
  gridStep: { fontSize: 10, letterSpacing: 1.2, textTransform: "uppercase", color: theme.color.muted, marginBottom: 4 },
  gridName: { fontSize: 14, color: theme.color.onSurface, fontWeight: "500", marginBottom: 2 },
  gridBrand: { fontSize: 12, color: theme.color.onSurfaceSecondary, marginBottom: theme.space.sm },
  gridPrice: { fontFamily: theme.font.serif, fontSize: 18, color: theme.color.brand },
});
