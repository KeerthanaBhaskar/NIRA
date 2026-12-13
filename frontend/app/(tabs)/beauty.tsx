import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, FlatList, Switch, useWindowDimensions } from "react-native";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { loadRegion, formatPrice } from "@/src/region-store";
import MoodImage from "@/src/components/MoodImage";
import type { Product } from "@/src/types";

type BeautyProduct = Product & { category: string; coverage?: string; finish?: string };

const CATEGORIES = [
  { k: "all", label: "All" },
  { k: "skin_tint", label: "Skin Tints" },
  { k: "tinted_spf", label: "Tinted SPF" },
  { k: "cheek", label: "Skincare Blush" },
  { k: "powder", label: "Skin Powder" },
  { k: "lip_treatment", label: "Tinted Lip Care" },
];
const FINISHES = ["sheer", "light", "medium", "dewy", "natural", "satin"];
const COVERAGE_SET = new Set(["sheer", "light", "medium", "full"]);

export default function Beauty() {
  const router = useRouter();
  const { width } = useWindowDimensions();
  const columns = width >= 900 ? 4 : width >= 600 ? 3 : 2;
  const [products, setProducts] = useState<BeautyProduct[]>([]);
  const [category, setCategory] = useState("all");
  const [texture, setTexture] = useState<string | null>(null);
  const [smartMatch, setSmartMatch] = useState(true);
  const [skinType, setSkinType] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [available, setAvailable] = useState<string[] | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    const region = await loadRegion();
    const id = await getDeviceId();
    let profile: any = null;
    try {
      profile = await api<any>(`/profile/${id}`);
      setSkinType(profile.skin_type);
    } catch {}
    const params = new URLSearchParams({ region });
    if (category !== "all") params.set("category", category);
    if (texture) params.set(COVERAGE_SET.has(texture) ? "coverage" : "finish", texture);
    if (smartMatch && profile) {
      params.set("skin_type", profile.skin_type);
      if (profile.concerns?.length) params.set("concerns", profile.concerns.join(","));
    }
    try {
      const r = await api<{ products: BeautyProduct[]; categories: string[] }>(`/beauty?${params.toString()}`);
      setProducts(r.products);
      setAvailable(r.categories);
      if (category !== "all" && !r.categories.includes(category)) setCategory("all");
    } catch {}
    setLoading(false);
  }, [category, texture, smartMatch]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="beauty-screen">
      <View style={styles.list}>
      <View style={styles.header}>
        <Text style={styles.caption}>BEAUTY</Text>
        <Text style={styles.title}>Makeup that treats your skin.</Text>
        <Text style={styles.sub}>Only sheer, skincare-first tints — moisturizers, SPF, blush and powders that care for skin.</Text>
      </View>

      <View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
          {CATEGORIES.filter((c) => c.k === "all" || !available || available.includes(c.k)).map((c) => (
            <Pressable
              key={c.k} testID={`beauty-cat-${c.k}`}
              onPress={() => setCategory(c.k)}
              style={[styles.chip, category === c.k && styles.chipActive]}
            >
              <Text style={[styles.chipTxt, category === c.k && styles.chipTxtActive]}>{c.label}</Text>
            </Pressable>
          ))}
        </ScrollView>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
          {FINISHES.map((f) => (
            <Pressable key={f} testID={`beauty-tex-${f}`} onPress={() => setTexture(f === texture ? null : f)} style={[styles.chipSm, texture === f && styles.chipSmActive]}>
              <Text style={[styles.chipSmTxt, texture === f && styles.chipSmTxtActive]}>{f}</Text>
            </Pressable>
          ))}
        </ScrollView>
      </View>

      {skinType && (
        <View style={styles.smartRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.smartLabel}>Suited to my skin</Text>
            <Text style={styles.smartMuted}>Only picks that suit {skinType} skin, best for your concerns first</Text>
          </View>
          <Switch
            testID="beauty-smart-match"
            value={smartMatch}
            onValueChange={setSmartMatch}
            trackColor={{ true: theme.color.brand, false: theme.color.surfaceTertiary }}
            thumbColor={theme.color.surface}
          />
        </View>
      )}
      </View>

      <FlatList
        key={`cols-${columns}`}
        data={products}
        keyExtractor={(p) => p.id}
        numColumns={columns}
        columnWrapperStyle={{ gap: theme.space.md, paddingHorizontal: theme.space.lg }}
        style={styles.list}
        contentContainerStyle={{ paddingTop: theme.space.md, paddingBottom: theme.space.xxxl, gap: theme.space.md }}
        ListEmptyComponent={!loading ? (<Text style={styles.empty}>No matches in your region yet. Try a broader filter.</Text>) : undefined}
        renderItem={({ item, index }) => (
          <Pressable
            testID={`beauty-card-${index}`}
            style={[styles.card, { maxWidth: `${100 / columns}%` }]}
            onPress={() => router.push(`/product/${item.id}`)}
          >
            <MoodImage step={item.category} productId={item.id} style={styles.img} />
            <Text style={styles.catPill}>{CATEGORIES.find((c) => c.k === item.category)?.label || item.category}</Text>
            <Text style={styles.name} numberOfLines={2}>{item.name}</Text>
            <Text style={styles.brand}>{item.brand}</Text>
            <Text style={styles.benefit} numberOfLines={2}>{item.key_ingredients.slice(0, 2).join(" · ")}</Text>
            <Text style={styles.price}>{formatPrice(item)}</Text>
          </Pressable>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  list: { width: "100%", maxWidth: 1080, alignSelf: "center" },
  header: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md, paddingBottom: theme.space.sm },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayL },
  sub: { fontSize: 13, color: theme.color.muted, marginTop: theme.space.xs },
  chipRow: { gap: theme.space.sm, paddingHorizontal: theme.space.lg, paddingRight: theme.space.xl, height: 56, alignItems: "center" },
  chip: { flexShrink: 0, height: 44, paddingHorizontal: 16, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.borderStrong, justifyContent: "center" },
  chipActive: { backgroundColor: theme.color.surfaceInverse, borderColor: theme.color.surfaceInverse },
  chipTxt: { fontSize: 12, color: theme.color.onSurface, fontWeight: "500" },
  chipTxtActive: { color: theme.color.onSurfaceInverse },
  chipSm: { flexShrink: 0, height: 40, paddingHorizontal: 14, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.border, justifyContent: "center" },
  chipSmActive: { backgroundColor: theme.color.brandTertiary, borderColor: theme.color.brand },
  chipSmTxt: { fontSize: 11, color: theme.color.muted, textTransform: "capitalize" },
  chipSmTxtActive: { color: theme.color.onBrandTertiary, fontWeight: "600" },
  smartRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingHorizontal: theme.space.lg, paddingVertical: theme.space.md, borderTopWidth: 1, borderBottomWidth: 1, borderColor: theme.color.divider, marginTop: theme.space.xs },
  smartLabel: { fontSize: 14, fontWeight: "500", color: theme.color.onSurface },
  smartMuted: { fontSize: 12, color: theme.color.muted, marginTop: 2 },
  empty: { textAlign: "center", color: theme.color.muted, marginTop: theme.space.xxl, paddingHorizontal: theme.space.lg },
  card: { flex: 1, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.lg, padding: theme.space.md, backgroundColor: theme.color.surface },
  img: { width: "100%", aspectRatio: 1, borderRadius: theme.radius.md, marginBottom: theme.space.sm },
  catPill: { fontSize: 9, letterSpacing: 1.3, color: theme.color.muted, textTransform: "uppercase", fontWeight: "700", marginBottom: 4 },
  name: { fontSize: 13, color: theme.color.onSurface, fontWeight: "500", marginBottom: 2, minHeight: 34 },
  brand: { fontSize: 11, color: theme.color.muted, marginBottom: 4 },
  benefit: { fontSize: 11, color: theme.color.onSurfaceSecondary, marginBottom: 4 },
  price: { fontFamily: theme.font.serif, fontSize: 15, color: theme.color.brand },
});
