import { useState } from "react";
import { View, Text, StyleSheet } from "react-native";
import { Image } from "expo-image";

import { theme } from "@/src/theme";
import { CONCERN_LABELS } from "@/src/types";
import type { ShrunkPhoto } from "@/src/face-photo";

export type Finding = { concern: string; zone: string; severity: string; x: number; y: number; r: number; note: string };

/** The person's own scanned photo with soft circles over each finding. */
export default function FacePhotoMap({ photo, findings, maxWidth = 320 }: { photo: ShrunkPhoto; findings: Finding[]; maxWidth?: number }) {
  const [w, setW] = useState(0);
  const width = Math.min(w, maxWidth);
  const height = width * (photo.height / photo.width);
  return (
    <View style={styles.wrap} onLayout={(e) => setW(e.nativeEvent.layout.width)} testID="face-photo-map">
      {width > 0 && (
        <View style={[styles.frame, { width, height }]}>
          <Image source={{ uri: `data:image/jpeg;base64,${photo.base64}` }} style={StyleSheet.absoluteFill} contentFit="cover" />
          {findings.map((f, i) => {
            const r = f.r * width;
            return (
              <View
                key={i}
                testID={`face-photo-circle-${i}`}
                style={[styles.circle, { left: f.x * width - r, top: f.y * height - r, width: r * 2, height: r * 2, borderRadius: r }]}
              >
                <View style={styles.num}>
                  <Text style={styles.numTxt}>{i + 1}</Text>
                </View>
              </View>
            );
          })}
        </View>
      )}
    </View>
  );
}

export function FindingList({ findings }: { findings: Finding[] }) {
  return (
    <View style={{ gap: theme.space.sm }}>
      {findings.map((f, i) => (
        <View key={i} style={styles.row} testID={`finding-${i}`}>
          <View style={styles.rowNum}>
            <Text style={styles.rowNumTxt}>{i + 1}</Text>
          </View>
          <View style={{ flex: 1 }}>
            <View style={styles.rowHead}>
              <Text style={styles.rowTitle}>{CONCERN_LABELS[f.concern] || f.concern}</Text>
              <Text style={[styles.sev, f.severity === "marked" && styles.sevStrong]}>{f.severity}</Text>
            </View>
            {!!f.note && <Text style={styles.rowNote}>{f.note}</Text>}
          </View>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { width: "100%", alignItems: "center", paddingVertical: theme.space.md },
  frame: { borderRadius: theme.radius.lg, overflow: "hidden", backgroundColor: theme.color.surfaceSecondary },
  circle: { position: "absolute", borderWidth: 2, borderColor: theme.color.surface, backgroundColor: "rgba(255,255,255,0.12)", borderStyle: "dashed" },
  num: { position: "absolute", top: -10, right: -10, width: 22, height: 22, borderRadius: 11, backgroundColor: theme.color.brand, alignItems: "center", justifyContent: "center" },
  numTxt: { color: theme.color.onBrandPrimary, fontSize: 11, fontWeight: "700" },
  row: { flexDirection: "row", gap: theme.space.md, padding: theme.space.md, borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.border, backgroundColor: theme.color.surface },
  rowNum: { width: 26, height: 26, borderRadius: 13, backgroundColor: theme.color.brandTertiary, alignItems: "center", justifyContent: "center" },
  rowNumTxt: { color: theme.color.onBrandTertiary, fontSize: 12, fontWeight: "700" },
  rowHead: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  rowTitle: { fontSize: 15, fontWeight: "600", color: theme.color.onSurface },
  sev: { fontSize: 10, letterSpacing: 1.2, textTransform: "uppercase", color: theme.color.muted, fontWeight: "700" },
  sevStrong: { color: theme.color.brand },
  rowNote: { fontSize: 13, lineHeight: 19, color: theme.color.onSurfaceSecondary, marginTop: 2 },
});
