import { View, Text, StyleSheet, type StyleProp, type ViewStyle } from "react-native";
import { Image } from "expo-image";

import { theme } from "@/src/theme";

/** Real packshot from the product's live record, or a brand tile when no
 *  verified photo exists — never a stand-in photo of a different product. */
export default function ProductImage({
  uri, brand, style, size = "md",
}: { uri?: string | null; brand: string; style: StyleProp<ViewStyle>; size?: "sm" | "md" | "lg" }) {
  if (uri) {
    return (
      <View style={[style, styles.frame]}>
        <Image source={uri} style={StyleSheet.absoluteFill} contentFit="contain" transition={150} />
      </View>
    );
  }
  const initials = brand.replace(/[^A-Za-z0-9 ]/g, "").split(" ").filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  return (
    <View style={[style, styles.tile]} testID="product-brand-tile">
      <Text style={[styles.initials, size === "sm" && { fontSize: 16 }, size === "lg" && { fontSize: 48 }]}>{initials || "N"}</Text>
      {size !== "sm" && <Text style={styles.brand} numberOfLines={1}>{brand}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: { backgroundColor: theme.color.surface, overflow: "hidden" },
  tile: { backgroundColor: theme.color.brandTertiary, alignItems: "center", justifyContent: "center", overflow: "hidden", padding: 6 },
  initials: { fontFamily: theme.font.serif, fontSize: 26, color: theme.color.onBrandTertiary },
  brand: { fontSize: 9, letterSpacing: 1.4, textTransform: "uppercase", color: theme.color.onBrandTertiary, marginTop: 4, fontWeight: "600" },
});
