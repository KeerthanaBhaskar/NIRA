import { useEffect, useState } from "react";
import { View, Text, StyleSheet, Modal, ScrollView, Pressable, ActivityIndicator } from "react-native";
import Feather from "@react-native-vector-icons/feather";
import { SafeAreaView } from "react-native-safe-area-context";

import { theme, typography } from "@/src/theme";
import { api } from "@/src/api";

type Explanation = {
  ingredient: string;
  summary: string;
  what_it_does: string;
  good_for: string[];
  watch_outs: string;
  category: string;
};

const CATEGORY_LABEL: Record<string, string> = {
  humectant: "Humectant",
  emollient: "Emollient",
  occlusive: "Occlusive",
  exfoliant: "Exfoliant",
  antioxidant: "Antioxidant",
  active: "Active",
  preservative: "Preservative",
  fragrance: "Fragrance",
  uv_filter: "UV Filter",
  botanical: "Botanical",
  surfactant: "Surfactant",
  other: "Ingredient",
};

export default function IngredientSheet({
  visible,
  ingredient,
  onClose,
}: {
  visible: boolean;
  ingredient: string | null;
  onClose: () => void;
}) {
  const [data, setData] = useState<Explanation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!visible || !ingredient) return;
    setData(null);
    setError(null);
    setLoading(true);
    api<Explanation>("/ingredient/explain", {
      method: "POST",
      body: JSON.stringify({ ingredient }),
    })
      .then(setData)
      .catch((e) => setError(e.message || "Explainer unavailable."))
      .finally(() => setLoading(false));
  }, [visible, ingredient]);

  return (
    <Modal
      visible={visible}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={onClose}
    >
      <SafeAreaView style={styles.root} testID="ingredient-sheet">
        <View style={styles.header}>
          <View style={{ flex: 1 }}>
            <Text style={styles.caption}>INGREDIENT</Text>
            <Text style={styles.title} numberOfLines={2}>{ingredient || ""}</Text>
          </View>
          <Pressable testID="ingredient-close" onPress={onClose} style={styles.iconBtn}>
            <Feather name="x" size={20} color={theme.color.onSurface} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.body}>
          {loading && (
            <View style={styles.loading} testID="ingredient-loading">
              <ActivityIndicator color={theme.color.brand} />
              <Text style={styles.body}>Reading the label…</Text>
            </View>
          )}
          {error && !loading && (
            <View style={styles.errBox} testID="ingredient-error">
              <Feather name="alert-circle" size={16} color={theme.color.error} />
              <Text style={styles.errTxt}>{error}</Text>
            </View>
          )}
          {data && !loading && (
            <>
              <View style={styles.categoryPill}>
                <Text style={styles.categoryTxt}>{CATEGORY_LABEL[data.category] || data.category}</Text>
              </View>

              <Text style={styles.summary}>{data.summary}</Text>

              <View style={styles.section}>
                <Text style={styles.sectionLabel}>WHAT IT DOES</Text>
                <Text style={styles.text}>{data.what_it_does}</Text>
              </View>

              {data.good_for.length > 0 && (
                <View style={styles.section}>
                  <Text style={styles.sectionLabel}>GOOD FOR</Text>
                  <View style={styles.chipRow}>
                    {data.good_for.map((g) => (
                      <View key={g} style={styles.chip}>
                        <Text style={styles.chipTxt}>{g}</Text>
                      </View>
                    ))}
                  </View>
                </View>
              )}

              {data.watch_outs?.trim().length > 0 && (
                <View style={styles.section}>
                  <Text style={styles.sectionLabel}>WATCH OUTS</Text>
                  <View style={styles.warnBox}>
                    <Feather name="alert-triangle" size={14} color={theme.color.warning} />
                    <Text style={styles.warnTxt}>{data.watch_outs}</Text>
                  </View>
                </View>
              )}

              <Text style={styles.disclaimer}>
                General educational info — not medical advice. Talk to a dermatologist if you have specific concerns.
              </Text>
            </>
          )}
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: {
    flexDirection: "row",
    alignItems: "flex-start",
    padding: theme.space.lg,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.divider,
    gap: theme.space.md,
  },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayM },
  iconBtn: { width: 36, height: 36, alignItems: "center", justifyContent: "center" },
  body: { paddingHorizontal: theme.space.lg, paddingVertical: theme.space.lg, gap: theme.space.md, ...typography.body },
  loading: { paddingVertical: theme.space.xxl, alignItems: "center", gap: theme.space.md },
  errBox: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.space.sm,
    padding: theme.space.md,
    borderRadius: theme.radius.md,
    backgroundColor: "#FBE9E5",
  },
  errTxt: { color: theme.color.error, fontSize: 13, flex: 1 },
  categoryPill: {
    alignSelf: "flex-start",
    paddingHorizontal: 12,
    paddingVertical: 5,
    borderRadius: theme.radius.pill,
    backgroundColor: theme.color.brandTertiary,
  },
  categoryTxt: { color: theme.color.onBrandTertiary, fontSize: 11, fontWeight: "700", letterSpacing: 0.8 },
  summary: { fontFamily: theme.font.serif, fontSize: 22, lineHeight: 28, color: theme.color.onSurface, marginTop: 4 },
  section: {
    marginTop: theme.space.lg,
    paddingTop: theme.space.lg,
    borderTopWidth: 1,
    borderTopColor: theme.color.divider,
  },
  sectionLabel: { fontSize: 10, letterSpacing: 1.5, color: theme.color.muted, fontWeight: "600", marginBottom: theme.space.sm },
  text: { ...typography.bodyLg, lineHeight: 22 },
  chipRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  chip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.borderStrong },
  chipTxt: { fontSize: 12, color: theme.color.onSurface, fontWeight: "500" },
  warnBox: {
    flexDirection: "row",
    gap: theme.space.sm,
    padding: theme.space.md,
    borderRadius: theme.radius.md,
    backgroundColor: "#FBF3E4",
    borderWidth: 1,
    borderColor: theme.color.warning,
    alignItems: "flex-start",
  },
  warnTxt: { flex: 1, fontSize: 13, color: theme.color.onSurface, lineHeight: 18 },
  disclaimer: { marginTop: theme.space.xl, fontSize: 11, color: theme.color.muted, fontStyle: "italic", lineHeight: 16 },
});
