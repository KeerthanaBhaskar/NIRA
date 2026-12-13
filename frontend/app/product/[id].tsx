import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { Image } from "expo-image";
import { useLocalSearchParams, useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api } from "@/src/api";
import type { Product } from "@/src/types";
import { STEP_LABELS } from "@/src/types";
import SafetyBadges from "@/src/components/SafetyBadges";
import RetailerLinks from "@/src/components/RetailerLinks";
import IngredientSheet from "@/src/components/IngredientSheet";
import { loadRegion, formatPrice } from "@/src/region-store";
import AskNira from "@/src/components/AskNira";

export default function ProductDetail() {
  const { id, swap } = useLocalSearchParams<{ id: string; swap?: string }>();
  const router = useRouter();
  const [product, setProduct] = useState<Product | null>(null);
  const [alts, setAlts] = useState<Product[]>([]);
  const [showAll, setShowAll] = useState(false);
  const [selectedIngredient, setSelectedIngredient] = useState<string | null>(null);
  const [askOpen, setAskOpen] = useState(false);

  const load = useCallback(async () => {
    if (!id) return;
    const region = await loadRegion();
    const suffix = `?region=${encodeURIComponent(region)}`;
    const p = await api<Product>(`/products/${id}${suffix}`);
    setProduct(p);
    const a = await api<{ alternatives: Product[] }>(`/products/${id}/alternatives${suffix}`);
    setAlts(a.alternatives);
  }, [id]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  if (!product) {
    return (
      <View style={styles.loader} testID="product-loading">
        <ActivityIndicator color={theme.color.brand} />
      </View>
    );
  }

  const shownIngs = showAll ? product.ingredients : product.ingredients.slice(0, 8);

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="product-detail">
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.topBar}>
          <Pressable testID="product-back" onPress={() => router.back()} style={styles.iconBtn}>
            <Feather name="arrow-left" size={20} color={theme.color.onSurface} />
          </Pressable>
          <Text style={styles.topLabel}>{STEP_LABELS[product.step] || product.step}</Text>
          <View style={{ width: 40 }} />
        </View>

        <View style={styles.imgWrap}>
          <Image source={product.image} style={styles.img} contentFit="cover" />
        </View>

        <View style={styles.body}>
          <Text style={styles.brand}>{product.brand}</Text>
          <Text style={styles.name}>{product.name}</Text>
          <View style={styles.metaRow}>
            <Text style={styles.price}>{formatPrice(product)}</Text>
            <View style={styles.tierChip}>
              <Text style={styles.tierChipTxt}>{product.tier.toUpperCase()}</Text>
            </View>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>SAFETY AT A GLANCE</Text>
            <SafetyBadges flags={product.safety_flags} />
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>WHERE TO BUY</Text>
            <RetailerLinks retailers={product.retailers} />
            <Text style={styles.affiliateNote}>Aura may earn a small commission on qualifying purchases — at no extra cost to you.</Text>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>WHY IT FITS YOUR SKIN</Text>
            <Text style={styles.why}>{product.why_it_fits}</Text>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>KEY ACTIVES</Text>
            <View style={styles.keyRow}>
              {product.key_ingredients.map((k) => (
                <Pressable
                  key={k}
                  testID={`ing-key-${k}`}
                  onPress={() => setSelectedIngredient(k)}
                  style={styles.keyChip}
                >
                  <Text style={styles.keyChipTxt}>{k}</Text>
                  <Feather name="info" size={11} color={theme.color.onBrandTertiary} />
                </Pressable>
              ))}
            </View>
            <Text style={styles.tapHint}>Tap any ingredient for a plain-English breakdown.</Text>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>FULL INGREDIENT LIST</Text>
            <View style={styles.ingList}>
              {shownIngs.map((ing, i) => (
                <Pressable
                  key={ing + i}
                  testID={`ing-row-${i}`}
                  onPress={() => setSelectedIngredient(ing)}
                  style={styles.ingRow}
                >
                  <Text style={styles.ingNum}>{String(i + 1).padStart(2, "0")}</Text>
                  <Text style={styles.ingName}>{ing}</Text>
                  <Feather name="chevron-right" size={14} color={theme.color.muted} />
                </Pressable>
              ))}
            </View>
            {product.ingredients.length > 8 && (
              <Pressable testID="product-toggle-ings" onPress={() => setShowAll(!showAll)} style={styles.toggleAll}>
                <Text style={styles.toggleAllTxt}>
                  {showAll ? "Show fewer" : `Show all ${product.ingredients.length} ingredients`}
                </Text>
                <Feather name={showAll ? "chevron-up" : "chevron-down"} size={16} color={theme.color.onSurface} />
              </Pressable>
            )}
          </View>

          {swap === "1" && alts.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionLabel}>SWAP WITH</Text>
              {alts.map((a, idx) => (
                <Pressable
                  key={a.id}
                  testID={`product-alt-${idx}`}
                  style={styles.altRow}
                  onPress={() => router.replace(`/product/${a.id}`)}
                >
                  <Image source={a.image} style={styles.altImg} contentFit="cover" />
                  <View style={{ flex: 1 }}>
                    <Text style={styles.altName} numberOfLines={1}>{a.name}</Text>
                    <Text style={styles.altBrand}>{a.brand} · {formatPrice(a)}</Text>
                  </View>
                  <Feather name="arrow-right" size={16} color={theme.color.muted} />
                </Pressable>
              ))}
            </View>
          )}

          {swap !== "1" && (
            <Pressable
              testID="product-see-alts"
              style={styles.altsBtn}
              onPress={() => router.setParams({ swap: "1" })}
            >
              <Feather name="refresh-cw" size={15} color={theme.color.onSurface} />
              <Text style={styles.altsBtnTxt}>See {alts.length} alternatives</Text>
            </Pressable>
          )}

          <View style={{ height: theme.space.xxxl }} />
        </View>
      </ScrollView>

      <IngredientSheet
        visible={!!selectedIngredient}
        ingredient={selectedIngredient}
        onClose={() => setSelectedIngredient(null)}
      />

      <Pressable testID="product-ask-nira" onPress={() => setAskOpen(true)} style={{ position: "absolute", right: theme.space.lg, bottom: theme.space.xl, flexDirection: "row", gap: theme.space.sm, backgroundColor: theme.color.surfaceInverse, paddingHorizontal: 16, paddingVertical: 12, borderRadius: theme.radius.pill, alignItems: "center" }}>
        <Feather name="message-circle" size={14} color={theme.color.onBrandPrimary} />
        <Text style={{ color: theme.color.onBrandPrimary, fontSize: 12, fontWeight: "600" }}>Ask about this</Text>
      </Pressable>

      <AskNira
        visible={askOpen}
        onClose={() => setAskOpen(false)}
        productContext={product ? { product_name: product.name, brand: product.brand, key_ingredients: product.key_ingredients } : undefined}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
  scroll: { paddingBottom: theme.space.xl },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
    paddingBottom: theme.space.md,
  },
  iconBtn: { width: 40, height: 40, alignItems: "center", justifyContent: "center" },
  topLabel: { fontSize: 11, letterSpacing: 2, color: theme.color.muted, fontWeight: "600" },
  imgWrap: {
    marginHorizontal: theme.space.lg,
    aspectRatio: 1,
    borderRadius: theme.radius.lg,
    backgroundColor: theme.color.surfaceSecondary,
    overflow: "hidden",
  },
  img: { width: "100%", height: "100%" },
  body: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.xl },
  brand: { ...typography.caption, marginBottom: theme.space.xs },
  name: { ...typography.displayL, marginBottom: theme.space.md },
  metaRow: { flexDirection: "row", alignItems: "center", gap: theme.space.md, marginBottom: theme.space.xl },
  price: { fontFamily: theme.font.serif, fontSize: 26, color: theme.color.brand },
  tierChip: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: theme.radius.sm,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
  },
  tierChipTxt: { fontSize: 10, letterSpacing: 1.5, color: theme.color.onSurfaceSecondary, fontWeight: "600" },
  affiliateNote: {
    fontSize: 11,
    color: theme.color.muted,
    fontStyle: "italic",
    marginTop: theme.space.sm,
    lineHeight: 16,
  },
  section: {
    marginBottom: theme.space.xl,
    paddingTop: theme.space.lg,
    borderTopWidth: 1,
    borderTopColor: theme.color.divider,
  },
  sectionLabel: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, marginBottom: theme.space.md, fontWeight: "600" },
  why: { ...typography.bodyLg, color: theme.color.onSurface, lineHeight: 24 },
  keyRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  keyChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: theme.radius.pill,
    backgroundColor: theme.color.brandTertiary,
  },
  keyChipTxt: { color: theme.color.onBrandTertiary, fontSize: 12, fontWeight: "600" },
  tapHint: { marginTop: theme.space.sm, fontSize: 12, color: theme.color.muted, fontStyle: "italic" },
  ingList: { gap: 4 },
  ingRow: {
    flexDirection: "row",
    gap: theme.space.md,
    alignItems: "center",
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  ingNum: { fontFamily: theme.font.serif, fontSize: 13, color: theme.color.muted, width: 26 },
  ingName: { fontSize: 14, color: theme.color.onSurface, flex: 1, lineHeight: 20 },
  toggleAll: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    marginTop: theme.space.md,
    paddingVertical: theme.space.sm,
  },
  toggleAllTxt: { fontSize: 13, fontWeight: "600", color: theme.color.onSurface, textDecorationLine: "underline" },
  altRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.space.md,
    paddingVertical: theme.space.md,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  altImg: { width: 52, height: 52, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary },
  altName: { fontSize: 14, color: theme.color.onSurface, fontWeight: "500" },
  altBrand: { fontSize: 12, color: theme.color.muted, marginTop: 2 },
  altsBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    paddingVertical: 14,
    borderRadius: theme.radius.pill,
  },
  altsBtnTxt: { fontSize: 14, fontWeight: "600", color: theme.color.onSurface },
});
