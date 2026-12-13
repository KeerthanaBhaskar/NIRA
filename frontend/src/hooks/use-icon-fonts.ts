// Icon font loader for Expo Go, where @react-native-vector-icons' native
// autolinking does not apply. Native dev/prod builds get the font via the
// config plugin, so this still resolves fine there too.
// Usage: const [loaded, error] = useIconFonts();

import { useFonts } from "expo-font";

export const useIconFonts = (): readonly [boolean, Error | null] =>
  useFonts({
    Feather: require("@react-native-vector-icons/feather/fonts/Feather.ttf"),
  });
