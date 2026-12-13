import { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, FlatList, Switch } from "react-native";
import { Image } from "expo-image";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { loadRegion, formatPrice } from "@/src/region-store";

type BeautyProduct = {
  id: string; name: string; brand: string; category: string;
  coverage?: string; finish?: string; price: number;
  price_local: number; currency_symbol: string;
  image: string; suits: string[];
  retailers: { name: string; url: string }[];
};

const CATEGORIES = [
  { k: "foundation", label: "Foundation" },
  { k: "concealer", label: "Concealer" },
  { k: "blush", label: "Blush" },
  { k: "primer", label: "Primer" },
  { k: "lipstick", label: "Lip" },
  { k: "eyeshadow", label: "Eye" },
  { k: "mascara", label: "Mascara" },
  { k: "setting", label: "Setting" },
];
const COVERAGES = ["sheer", "light", "medium", "full"];
const FINISHES = ["matte", "satin", "dewy"];

export default function Beauty() {
  const router = useRouter();
  const [products, setProducts] = useState<BeautyProduct[]>([]);
  const [category, setCategory] = useState("foundation");
  const [coverage, setCoverage] = useState<string | null>(null);
  const [finish, setFinish] = useState<string | null>(null);
  const [smartMatch, setSmartMatch] = useState(false);
  const [skinType, setSkinType] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const region = await loadRegion();
    const id = await getDeviceId();
    let st: string | null = null;
    try {
      const p = await api<any>(`/profile/${id}`);
      st = p.skin_type;
      setSkinType(st);
    } catch {}
    const params = new URLSearchParams({ region, category });
    if (coverage) params.set("coverage", coverage);
    if (finish) params.set("finish", finish);
    if (smartMatch && st) params.set("skin_type", st);
    try {
      const r = await api<{ products: BeautyProduct[] }>(`/beauty?${params.toString()}`);
      setProducts(r.products);
    } catch {}
    setLoading(false);
  }, [category, coverage, finish, smartMatch]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="beauty-screen">
      <View style={styles.header}>
        <Text style={styles.caption}>BEAUTY</Text>
        <Text style={styles.title}>Makeup that respects your skin.</Text>
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
        {CATEGORIES.map((c) => (
          <Pressable
            key={c.k} testID={`beauty-cat-${c.k}`}
            onPress={() => setCategory(c.k)}
            style={[styles.chip, category === c.k && styles.chipActive]}
          >
            <Text style={[styles.chipTxt, category === c.k && styles.chipTxtActive]}>{c.label}</Text>
          </Pressable>
        ))}
      </ScrollView>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={[styles.chipRow, { marginTop: 2 }]}>
        <Pressable testID="beauty-cov-all" onPress={() => setCoverage(null)} style={[styles.chipSm, !coverage && styles.chipSmActive]}>
          <Text style={[styles.chipSmTxt, !coverage && styles.chipSmTxtActive]}>All coverage</Text>
        </Pressable>
        {COVERAGES.map((c) => (
          <Pressable key={c} testID={`beauty-cov-${c}`} onPress={() => setCoverage(c === coverage ? null : c)} style={[styles.chipSm, coverage === c && styles.chipSmActive]}>
            <Text style={[styles.chipSmTxt, coverage === c && styles.chipSmTxtActive]}>{c}</Text>
          </Pressable>
        ))}
        {FINISHES.map((f) => (
          <Pressable key={f} testID={`beauty-fin-${f}`} onPress={() => setFinish(f === finish ? null : f)} style={[styles.chipSm, finish === f && styles.chipSmActive]}>
            <Text style={[styles.chipSmTxt, finish === f && styles.chipSmTxtActive]}>{f}</Text>
          </Pressable>
        ))}
      </ScrollView>

      {skinType && (
        <View style={styles.smartRow}>
          <View>
            <Text style={styles.smartLabel}>Suited to my skin</Text>
            <Text style={styles.smartMuted}>Matches for {skinType}</Text>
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

      <FlatList
        data={products}
        keyExtractor={(p) => p.id}
        numColumns={2}
        columnWrapperStyle={{ gap: theme.space.md, paddingHorizontal: theme.space.lg }}
        contentContainerStyle={{ paddingTop: theme.space.md, paddingBottom: theme.space.xxxl, gap: theme.space.md }}
        ListEmptyComponent={!loading ? (<Text style={styles.empty}>No matches yet. Try broader filters.</Text>) : null}
        renderItem={({ item, index }) => (
          <Pressable
            testID={`beauty-card-${index}`}
            style={styles.card}
            onPress={() => {
              const amz = item.retailers?.find(r => r.name === "Amazon");
              if (amz) require("react-native").Linking.openURL(amz.url);
            }}
          >
            <Image source={item.image} style={styles.img} contentFit="cover" />
            <Text style={styles.catPill}>{item.category}</Text>
            <Text style={styles.name} numberOfLines={2}>{item.name}</Text>
            <Text style={styles.brand}>{item.brand}</Text>
            <View style={styles.meta}>
              {item.coverage && <Text style={styles.metaTxt}>{item.coverage}</Text>}
              {item.finish && <Text style={styles.metaTxt}>· {item.finish}</Text>}
            </View>
            <Text style={styles.price}>{formatPrice(item)}</Text>
          </Pressable>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md, paddingBottom: theme.space.sm },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayL, marginBottom: theme.space.md },
  chipRow: { gap: theme.space.sm, paddingHorizontal: theme.space.lg, paddingRight: theme.space.xl, height: 48, alignItems: "center" },
  chip: { flexShrink: 0, height: 36, paddingHorizontal: 14, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.borderStrong, justifyContent: "center" },
  chipActive: { backgroundColor: theme.color.surfaceInverse, borderColor: theme.color.surfaceInverse },
  chipTxt: { fontSize: 12, color: theme.color.onSurface, fontWeight: "500", textTransform: "capitalize" },
  chipTxtActive: { color: theme.color.onSurfaceInverse },
  chipSm: { flexShrink: 0, height: 30, paddingHorizontal: 11, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.border, justifyContent: "center" },
  chipSmActive: { backgroundColor: theme.color.brandTertiary, borderColor: theme.color.brand },
  chipSmTxt: { fontSize: 11, color: theme.color.muted, textTransform: "capitalize" },
  chipSmTxtActive: { color: theme.color.onBrandTertiary, fontWeight: "600" },
  smartRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingHorizontal: theme.space.lg, paddingVertical: theme.space.md, borderTopWidth: 1, borderBottomWidth: 1, borderColor: theme.color.divider, marginTop: theme.space.sm },
  smartLabel: { fontSize: 14, fontWeight: "500", color: theme.color.onSurface },
  smartMuted: { fontSize: 12, color: theme.color.muted, marginTop: 2, textTransform: "capitalize" },
  empty: { textAlign: "center", color: theme.color.muted, marginTop: theme.space.xxl, paddingHorizontal: theme.space.lg },
  card: { flex: 1, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.lg, padding: theme.space.md, backgroundColor: theme.color.surface },
  img: { width: "100%", height: 110, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary, marginBottom: theme.space.sm },
  catPill: { fontSize: 9, letterSpacing: 1.3, color: theme.color.muted, textTransform: "uppercase", fontWeight: "700", marginBottom: 4 },
  name: { fontSize: 13, color: theme.color.onSurface, fontWeight: "500", marginBottom: 2, minHeight: 34 },
  brand: { fontSize: 11, color: theme.color.muted, marginBottom: 4 },
  meta: { flexDirection: "row", marginBottom: 4 },
  metaTxt: { fontSize: 10, color: theme.color.onSurfaceSecondary, textTransform: "capitalize", marginRight: 4 },
  price: { fontFamily: theme.font.serif, fontSize: 15, color: theme.color.brand },
});
