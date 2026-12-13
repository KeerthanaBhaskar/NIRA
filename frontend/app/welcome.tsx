import { View, Text, StyleSheet, Pressable, ScrollView } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";

const HERO =
  "https://images.unsplash.com/photo-1599847987657-881f11b92a75?crop=entropy&cs=srgb&fm=jpg&q=85";

export default function Landing() {
  const router = useRouter();

  return (
    <View style={styles.root} testID="landing-screen">
      <Image source={HERO} style={StyleSheet.absoluteFill} contentFit="cover" />
      <LinearGradient
        colors={["rgba(46,44,43,0.15)", "rgba(46,44,43,0.85)"]}
        locations={[0.35, 1]}
        style={StyleSheet.absoluteFill}
      />
      <SafeAreaView style={styles.overlay} edges={["top", "bottom"]}>
        <ScrollView contentContainerStyle={styles.scroll}>
          <View style={{ flex: 1 }} />
          <Text style={styles.caption}>NIRA · SKINCARE</Text>
          <Text style={styles.title}>The regimen your skin has been asking for.</Text>
          <Text style={styles.subtitle}>
            Scan your face or take a short quiz. We&apos;ll build a morning and night routine tuned to your skin
            and your budget.
          </Text>
          <Pressable
            testID="start-scan-button"
            style={styles.primaryBtn}
            onPress={() => router.push("/scan")}
          >
            <Feather name="camera" size={16} color={theme.color.onBrandPrimary} />
            <Text style={styles.primaryBtnText}>Start Face Scan</Text>
          </Pressable>
          <Pressable
            testID="start-quiz-button"
            style={styles.secondaryBtn}
            onPress={() => router.push("/quiz")}
          >
            <Text style={styles.secondaryBtnText}>Prefer a quiz? Skip scanning</Text>
          </Pressable>
        </ScrollView>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surfaceInverse },
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
  overlay: { flex: 1 },
  scroll: { flexGrow: 1, paddingHorizontal: theme.space.xl, paddingBottom: theme.space.xl },
  caption: { ...typography.caption, color: theme.color.brandTertiary, marginBottom: theme.space.md },
  title: {
    ...typography.displayXL,
    color: theme.color.onSurfaceInverse,
    fontSize: 40,
    lineHeight: 44,
    marginBottom: theme.space.lg,
  },
  subtitle: {
    ...typography.bodyLg,
    color: theme.color.onSurfaceInverse,
    opacity: 0.85,
    marginBottom: theme.space.xl,
  },
  primaryBtn: {
    backgroundColor: theme.color.brand,
    paddingVertical: 16,
    paddingHorizontal: theme.space.xl,
    borderRadius: theme.radius.pill,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    marginBottom: theme.space.md,
  },
  primaryBtnText: {
    color: theme.color.onBrandPrimary,
    fontSize: 15,
    fontWeight: "600",
    letterSpacing: 0.5,
  },
  secondaryBtn: {
    paddingVertical: 14,
    alignItems: "center",
  },
  secondaryBtnText: {
    color: theme.color.onSurfaceInverse,
    fontSize: 14,
    textDecorationLine: "underline",
    opacity: 0.9,
  },
});
