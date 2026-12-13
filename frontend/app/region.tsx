import { useCallback, useState } from "react";
import { View, Text, StyleSheet, Pressable, ScrollView, ActivityIndicator } from "react-native";
import { useRouter, useFocusEffect } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { fetchRegions, loadRegion, saveRegion, type Region } from "@/src/region-store";

export default function RegionPicker() {
  const router = useRouter();
  const [regions, setRegions] = useState<Region[]>([]);
  const [current, setCurrent] = useState<string>("US");
  const [loading, setLoading] = useState(true);

  useFocusEffect(
    useCallback(() => {
      (async () => {
        const [list, cur] = await Promise.all([fetchRegions(), loadRegion()]);
        setRegions(list);
        setCurrent(cur);
        setLoading(false);
      })();
    }, [])
  );

  const pick = async (code: string) => {
    setCurrent(code);
    await saveRegion(code);
    router.back();
  };

  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="region-picker">
      <View style={styles.header}>
        <Pressable testID="region-back" onPress={() => router.back()} style={styles.iconBtn}>
          <Feather name="arrow-left" size={20} color={theme.color.onSurface} />
        </Pressable>
        <View>
          <Text style={styles.caption}>SHOP REGION</Text>
          <Text style={styles.title}>Where do you buy?</Text>
        </View>
      </View>

      <Text style={styles.subtitle}>
        We&apos;ll open your local retailers when you tap &ldquo;Where to buy&rdquo; on a product.
      </Text>

      {loading ? (
        <ActivityIndicator style={{ marginTop: theme.space.xl }} color={theme.color.brand} />
      ) : (
        <ScrollView contentContainerStyle={styles.list}>
          {regions.map((r) => {
            const active = r.code === current;
            return (
              <Pressable
                key={r.code}
                testID={`region-opt-${r.code}`}
                onPress={() => pick(r.code)}
                style={[styles.row, active && styles.rowActive]}
              >
                <Text style={styles.flag}>{r.flag}</Text>
                <View style={{ flex: 1 }}>
                  <Text style={styles.rowLabel}>{r.label}</Text>
                  <Text style={styles.rowMuted}>{r.code} · {r.currency}</Text>
                </View>
                {active && <Feather name="check" size={20} color={theme.color.brand} />}
              </Pressable>
            );
          })}
          <Text style={styles.footnote}>
            Amazon uses a per-country affiliate program. Only regions where a tag has been configured earn a commission —
            the rest still deep-link to the local marketplace so customers can shop.
          </Text>
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: theme.space.md,
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
  },
  iconBtn: { width: 40, height: 40, alignItems: "center", justifyContent: "center", marginTop: 6 },
  caption: { ...typography.caption },
  title: { ...typography.displayL, marginTop: theme.space.xs },
  subtitle: { ...typography.body, paddingHorizontal: theme.space.lg, marginTop: theme.space.sm, marginBottom: theme.space.lg },
  list: { paddingHorizontal: theme.space.lg, paddingBottom: theme.space.xxl },
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.space.md,
    paddingVertical: theme.space.md,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
  },
  rowActive: {},
  flag: { fontSize: 28 },
  rowLabel: { fontSize: 15, fontWeight: "500", color: theme.color.onSurface },
  rowMuted: { fontSize: 12, color: theme.color.muted, marginTop: 2, letterSpacing: 0.4 },
  footnote: { marginTop: theme.space.xl, fontSize: 11, color: theme.color.muted, fontStyle: "italic", lineHeight: 16 },
});
