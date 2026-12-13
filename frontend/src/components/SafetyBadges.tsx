import React from "react";
import { View, Text, StyleSheet } from "react-native";
import Feather from "@react-native-vector-icons/feather";

import { theme } from "@/src/theme";
import type { SafetyFlags } from "@/src/types";

type Props = {
  flags: SafetyFlags;
  compact?: boolean;
  testID?: string;
};

const ITEMS: { key: keyof SafetyFlags; label: string; short: string; icon: React.ComponentProps<typeof Feather>["name"] }[] = [
  { key: "pregnancy_safe", label: "Pregnancy-Safe", short: "Preg-safe", icon: "heart" },
  { key: "fragrance_free", label: "Fragrance-Free", short: "Frag-free", icon: "wind" },
  { key: "alcohol_free", label: "Alcohol-Free", short: "No alc.", icon: "droplet" },
];

export default function SafetyBadges({ flags, compact, testID }: Props) {
  if (ITEMS.every((i) => flags[i.key] === null || flags[i.key] === undefined)) {
    return (
      <View style={styles.row} testID="safety-unknown">
        <View style={[styles.pill, styles.pillOff, compact && styles.pillCompact]}>
          <Feather name="help-circle" size={compact ? 10 : 12} color={theme.color.muted} />
          <Text style={[compact ? styles.txtCompact : styles.txt, { color: theme.color.muted }]}>
            Not enough ingredient data to check
          </Text>
        </View>
      </View>
    );
  }
  return (
    <View style={styles.row} testID={testID || "safety-badges"}>
      {ITEMS.map((item) => {
        const on = !!flags[item.key];
        return (
          <View
            key={item.key}
            testID={`safety-${item.key}-${on ? "yes" : "no"}`}
            style={[styles.pill, on ? styles.pillOn : styles.pillOff, compact && styles.pillCompact]}
          >
            <Feather
              name={on ? item.icon : "x"}
              size={compact ? 10 : 12}
              color={on ? theme.color.success : theme.color.muted}
            />
            <Text
              style={[
                compact ? styles.txtCompact : styles.txt,
                { color: on ? theme.color.success : theme.color.muted },
              ]}
            >
              {compact ? item.short : item.label}
            </Text>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  pill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
  },
  pillCompact: { paddingHorizontal: 7, paddingVertical: 3 },
  pillOn: { borderColor: theme.color.success, backgroundColor: "#F1F4EC" },
  pillOff: { borderColor: theme.color.border, backgroundColor: theme.color.surface },
  txt: { fontSize: 11, fontWeight: "600" },
  txtCompact: { fontSize: 9, fontWeight: "600", letterSpacing: 0.2 },
});
