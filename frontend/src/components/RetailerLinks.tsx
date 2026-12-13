import React from "react";
import { View, Text, StyleSheet, Pressable, Linking } from "react-native";
import Feather from "@react-native-vector-icons/feather";

import { theme } from "@/src/theme";
import type { Retailer } from "@/src/types";

type IconName = React.ComponentProps<typeof Feather>["name"];
const ICON: Record<string, IconName> = {
  Amazon: "shopping-cart",
  "Official site": "globe",
};

export default function RetailerLinks({ retailers, testIDPrefix = "retailer" }: { retailers: Retailer[]; testIDPrefix?: string }) {
  return (
    <View style={styles.row}>
      {retailers.map((r, idx) => (
        <Pressable
          key={r.name}
          testID={`${testIDPrefix}-${r.name.toLowerCase()}`}
          onPress={() => Linking.openURL(r.url)}
          style={styles.btn}
        >
          <Feather name={ICON[r.name] || "shopping-bag"} size={14} color={theme.color.onSurface} />
          <Text style={styles.txt}>{r.name}</Text>
          <Feather name="external-link" size={11} color={theme.color.muted} />
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", gap: theme.space.sm },
  btn: {
    flexGrow: 1,
    flexBasis: "30%",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 12,
    paddingHorizontal: 10,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    borderRadius: theme.radius.md,
    backgroundColor: theme.color.surface,
  },
  txt: { fontSize: 13, fontWeight: "600", color: theme.color.onSurface },
});
