import { Pressable, StyleSheet, Text, View } from "react-native";

import { theme } from "@/src/theme";

export const DEPTHS = [
  { k: "minimal", n: 3, label: "Simple" },
  { k: "balanced", n: 4, label: "Balanced" },
  { k: "full", n: 5, label: "Full ritual" },
];

/** 3 / 4 / 5-step routine picker. */
export default function DepthPicker({ value, onChange }: { value: string; onChange: (k: string) => void }) {
  return (
    <View style={styles.row}>
      {DEPTHS.map((d) => {
        const sel = value === d.k;
        return (
          <Pressable key={d.k} testID={`depth-${d.n}`} onPress={() => onChange(d.k)} style={[styles.opt, sel && styles.optSel]}
            accessibilityRole="radio" accessibilityState={{ selected: sel }} accessibilityLabel={`${d.n} steps, ${d.label}`}>
            <Text style={[styles.n, sel && styles.sel]}>{d.n}</Text>
            <Text style={[styles.label, sel && styles.sel]}>{d.n} steps · {d.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", gap: theme.space.sm },
  opt: { flex: 1, minHeight: 72, borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.border, alignItems: "center", justifyContent: "center", padding: theme.space.sm, backgroundColor: theme.color.surface },
  optSel: { borderColor: theme.color.brand, backgroundColor: theme.color.brandTertiary },
  n: { fontFamily: theme.font.serif, fontSize: 26, color: theme.color.onSurface },
  label: { fontSize: 11, color: theme.color.muted, textAlign: "center", marginTop: 2 },
  sel: { color: theme.color.onBrandTertiary },
});
