import { Tabs } from "expo-router";
import Feather from "@react-native-vector-icons/feather";
import { StyleSheet } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { theme } from "@/src/theme";

export default function TabsLayout() {
  const insets = useSafeAreaInsets();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: theme.color.onSurface,
        tabBarInactiveTintColor: theme.color.muted,
        tabBarStyle: [styles.tabBar, { height: 60 + Math.max(insets.bottom, 8), paddingBottom: Math.max(insets.bottom, 8) }],
        tabBarLabelStyle: styles.label,
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: "Home",
          tabBarButtonTestID: "tab-home",
          tabBarIcon: ({ color, size }) => <Feather name="sun" size={size} color={color} />,
        }}
      />
      <Tabs.Screen
        name="routine"
        options={{
          title: "Routine",
          tabBarButtonTestID: "tab-routine",
          tabBarIcon: ({ color, size }) => <Feather name="droplet" size={size} color={color} />,
        }}
      />
      <Tabs.Screen
        name="beauty"
        options={{
          title: "Beauty",
          tabBarButtonTestID: "tab-beauty",
          tabBarIcon: ({ color, size }) => <Feather name="feather" size={size} color={color} />,
        }}
      />
      <Tabs.Screen
        name="coach"
        options={{
          title: "Ask NIRA",
          tabBarButtonTestID: "tab-coach",
          tabBarIcon: ({ color, size }) => <Feather name="message-circle" size={size} color={color} />,
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  tabBar: {
    backgroundColor: theme.color.surface,
    borderTopColor: theme.color.border,
    paddingTop: 6,
  },
  label: {
    fontSize: 11,
    letterSpacing: 0.8,
    textTransform: "uppercase",
    fontWeight: "500",
  },
});
