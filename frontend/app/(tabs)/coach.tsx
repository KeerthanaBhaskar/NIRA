import { View, Text, StyleSheet } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { theme, typography } from "@/src/theme";
import CoachChat from "@/src/components/CoachChat";

export default function CoachTab() {
  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="coach-screen">
      <View style={styles.header}>
        <Text style={styles.caption}>ASK NIRA</Text>
        <Text style={styles.title}>Your calm skincare coach.</Text>
        <Text style={styles.sub}>Answers tuned to your skin type, concern zones and climate.</Text>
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
});
