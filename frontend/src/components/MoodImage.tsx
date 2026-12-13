import { View, StyleSheet, type StyleProp, type ViewStyle } from "react-native";
import { Image } from "expo-image";

import { theme } from "@/src/theme";
import { PRODUCT_MOODS } from "@/src/product-moods";

// Label-free, glazed-skin mood shots per step/category (generated, bundled).
const MOODS: Record<string, number> = {
  cleanser: require("../../assets/images/cat-cleanser.jpg"),
  toner: require("../../assets/images/cat-toner.jpg"),
  serum: require("../../assets/images/cat-serum.jpg"),
  moisturizer: require("../../assets/images/cat-moisturizer.jpg"),
  sunscreen: require("../../assets/images/cat-sunscreen.jpg"),
  skin_tint: require("../../assets/images/cat-skin_tint.jpg"),
  tinted_spf: require("../../assets/images/cat-tinted_spf.jpg"),
  cheek: require("../../assets/images/cat-cheek.jpg"),
  powder: require("../../assets/images/cat-powder.jpg"),
  lip_treatment: require("../../assets/images/cat-lip_treatment.jpg"),
  trending: require("../../assets/images/cat-trending.jpg"),
};

const STEP_PREFIX: Record<string, string> = { cleanser: "cln-", toner: "ton-", serum: "srm-", moisturizer: "moi-", sunscreen: "spf-" };

function variantFor(step: string | undefined, variant: number): number | undefined {
  const prefix = STEP_PREFIX[step || ""];
  if (!prefix) return undefined;
  const pool = Object.keys(PRODUCT_MOODS).filter((k) => k.startsWith(prefix));
  return pool.length ? PRODUCT_MOODS[pool[variant % pool.length]] : undefined;
}

/** Each curated product has its own mood shot; live/trending items fall back to their category's. */
export default function MoodImage({ step, productId, variant, style, testID }: { step?: string; productId?: string; variant?: number; style: StyleProp<ViewStyle>; testID?: string }) {
  const source = (productId && PRODUCT_MOODS[productId]) || (variant !== undefined && variantFor(step, variant)) || MOODS[step || ""] || MOODS.trending;
  return (
    <View style={[style, styles.frame]} testID={testID || `mood-${step}`}>
      <Image source={source} style={StyleSheet.absoluteFill} contentFit="cover" transition={150} />
    </View>
  );
}

const styles = StyleSheet.create({
  frame: { backgroundColor: theme.color.surfaceSecondary, overflow: "hidden" },
});
