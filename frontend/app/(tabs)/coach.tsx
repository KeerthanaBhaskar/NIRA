import { View, Text, StyleSheet, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import CoachChat from "@/src/components/CoachChat";
import { coachStore, useCoach } from "@/src/coach-store";

export default function CoachTab() {
  const { productContext } = useCoach();
  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="coach-screen">
      <View style={styles.header}>
        <Text style={styles.caption}>ASK NIRA</Text>
        <Text style={styles.title}>Your calm skincare coach.</Text>
        {productContext ? (
          <View style={styles.ctxRow} testID="coach-product-context">
            <Feather name="tag" size={13} color={theme.color.onBrandTertiary} />
            <Text style={styles.ctxTxt} numberOfLines={1}>About {productContext.brand} {productContext.product_name}</Text>
            <Pressable testID="coach-clear-context" onPress={coachStore.clearProduct} style={{ width: 44, height: 44, alignItems: "center", justifyContent: "center", marginRight: -12 }} accessibilityLabel="Stop asking about this product">
              <Feather name="x" size={14} color={theme.color.onBrandTertiary} />
            </Pressable>
          </View>
        ) : (
          <Text style={styles.sub}>Answers tuned to your skin type, concern zones and climate.</Text>
        )}
      </View>
      <CoachChat />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surfaceSecondary },
  header: { paddingHorizontal: theme.space.lg, paddingTop: theme.space.md, paddingBottom: theme.space.md, backgroundColor: theme.color.surface, borderBottomWidth: 1, borderBottomColor: theme.color.divider },
  caption: { ...typography.caption, marginBottom: theme.space.xs },
  title: { ...typography.displayL },
  sub: { fontSize: 13, color: theme.color.muted, marginTop: theme.space.xs },
  ctxRow: { flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-start", maxWidth: "100%", marginTop: theme.space.sm, paddingHorizontal: 12, minHeight: 32, borderRadius: theme.radius.pill, backgroundColor: theme.color.brandTertiary },
  ctxTxt: { fontSize: 12, color: theme.color.onBrandTertiary, fontWeight: "600", flexShrink: 1 },
});
