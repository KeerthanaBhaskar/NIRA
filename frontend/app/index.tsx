import { useEffect, useState } from "react";
import { View, ActivityIndicator, StyleSheet } from "react-native";
import { Redirect } from "expo-router";

import { theme } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import type { Profile } from "@/src/types";

export default function IndexGate() {
  const [state, setState] = useState<"loading" | "welcome" | "home">("loading");

  useEffect(() => {
    (async () => {
      const id = await getDeviceId();
      try {
        await api<Profile>(`/profile/${id}`);
        setState("home");
      } catch {
        setState("welcome");
      }
    })();
  }, []);

  if (state === "loading") {
    return (
      <View style={styles.loader} testID="index-loading">
        <ActivityIndicator color={theme.color.brand} />
      </View>
    );
  }
  if (state === "welcome") return <Redirect href="/welcome" />;
  return <Redirect href="/(tabs)" />;
}

const styles = StyleSheet.create({
  loader: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: theme.color.surface },
});
