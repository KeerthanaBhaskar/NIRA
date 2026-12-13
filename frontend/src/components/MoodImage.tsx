import { View, StyleSheet, type StyleProp, type ViewStyle } from "react-native";
import { Image } from "expo-image";

import { theme } from "@/src/theme";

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

export default function MoodImage({ step, style, testID }: { step?: string; style: StyleProp<ViewStyle>; testID?: string }) {
  return (
    <View style={[style, styles.frame]} testID={testID || `mood-${step}`}>
      <Image source={MOODS[step || ""] ?? MOODS.trending} style={StyleSheet.absoluteFill} contentFit="cover" transition={150} />
    </View>
  );
}

const styles = StyleSheet.create({
  frame: { backgroundColor: theme.color.surfaceSecondary, overflow: "hidden" },
});
