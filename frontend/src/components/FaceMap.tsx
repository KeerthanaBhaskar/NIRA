import { View, Text, StyleSheet, useWindowDimensions } from "react-native";
import Svg, { Circle, Ellipse, Path, G } from "react-native-svg";

import { theme } from "@/src/theme";
import { SKIN_TONES, ZONE_LABELS } from "@/src/types";

// Zone anchors on a 200x260 face canvas.
const ZONES: Record<string, { x: number; y: number; r: number }> = {
  forehead: { x: 100, y: 62, r: 26 },
  t_zone: { x: 100, y: 128, r: 18 },
  under_eyes: { x: 64, y: 118, r: 14 },
  cheeks: { x: 52, y: 158, r: 20 },
  around_mouth: { x: 100, y: 190, r: 18 },
  chin: { x: 100, y: 226, r: 16 },
};

// Which zones a concern shows up on when the user didn't pick any.
const CONCERN_ZONES: Record<string, string[]> = {
  acne: ["chin", "t_zone"], oiliness: ["t_zone", "forehead"], large_pores: ["t_zone"],
  dryness: ["cheeks"], dehydration: ["cheeks"], redness: ["cheeks"],
  wrinkles: ["forehead", "under_eyes"], dullness: ["cheeks"], hyperpigmentation: ["cheeks", "forehead"],
  dark_spots: ["cheeks"], texture: ["forehead"], sun_damage: ["forehead", "cheeks"],
};

export function zonesFor(zones: string[] | undefined, concerns: string[]): string[] {
  if (zones && zones.length) return zones.filter((z) => ZONES[z]);
  const out = new Set<string>();
  concerns.forEach((c) => (CONCERN_ZONES[c] || []).forEach((z) => out.add(z)));
  return Array.from(out);
}

export default function FaceMap({ tone, zones }: { tone?: string | null; zones: string[] }) {
  const { width } = useWindowDimensions();
  const size = Math.min(width - 64, 280);
  const skin = (SKIN_TONES.find((t) => t.key === tone) || SKIN_TONES[2]).color;
  const shade = "rgba(46,44,43,0.18)";

  return (
    <View style={styles.wrap} testID="face-map">
      <Svg width={size} height={size * 1.3} viewBox="0 0 200 260">
        {/* hair */}
        <Path d="M30 110 C 24 40, 70 12, 100 12 C 140 12, 178 40, 170 112 C 160 70, 140 56, 100 56 C 60 56, 40 70, 30 110 Z" fill={theme.color.surfaceInverse} opacity={0.85} />
        {/* face */}
        <Ellipse cx={100} cy={140} rx={70} ry={100} fill={skin} />
        {/* brows, eyes, nose, lips */}
        <Path d="M58 100 Q 72 92 86 100" stroke={shade} strokeWidth={4} fill="none" strokeLinecap="round" />
        <Path d="M114 100 Q 128 92 142 100" stroke={shade} strokeWidth={4} fill="none" strokeLinecap="round" />
        <Ellipse cx={72} cy={114} rx={9} ry={4} fill={shade} />
        <Ellipse cx={128} cy={114} rx={9} ry={4} fill={shade} />
        <Path d="M100 116 L 94 150 Q 100 156 106 150" stroke={shade} strokeWidth={3} fill="none" strokeLinecap="round" />
        <Path d="M84 184 Q 100 196 116 184" stroke={shade} strokeWidth={5} fill="none" strokeLinecap="round" />
        {zones.map((z) => {
          const a = ZONES[z];
          const pts = z === "cheeks" || z === "under_eyes" ? [a.x, 200 - a.x] : [a.x];
          return (
            <G key={z}>
              {pts.map((x) => (
                <Circle key={x} cx={x} cy={a.y} r={a.r} fill={theme.color.brand} fillOpacity={0.28} stroke={theme.color.brand} strokeWidth={2} strokeDasharray="4 3" />
              ))}
            </G>
          );
        })}
      </Svg>
      <View style={styles.legend}>
        {zones.map((z) => (
          <View key={z} style={styles.legendChip} testID={`face-zone-${z}`}>
            <View style={styles.dot} />
            <Text style={styles.legendTxt}>{ZONE_LABELS[z] || z}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { alignItems: "center", paddingVertical: theme.space.md },
  legend: { flexDirection: "row", flexWrap: "wrap", justifyContent: "center", gap: 6, marginTop: theme.space.md },
  legendChip: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 12, paddingVertical: 6, borderRadius: theme.radius.pill, backgroundColor: theme.color.brandTertiary },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: theme.color.brand },
  legendTxt: { fontSize: 12, color: theme.color.onBrandTertiary, fontWeight: "600" },
});
