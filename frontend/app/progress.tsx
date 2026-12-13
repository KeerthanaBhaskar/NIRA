import { useRef, useState, useCallback } from "react";
import { View, Text, StyleSheet, Pressable, ScrollView, ActivityIndicator, Dimensions } from "react-native";
import { Image } from "expo-image";
import { CameraView, useCameraPermissions } from "expo-camera";
import { useFocusEffect, useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { storage } from "@/src/storage";

const KEY = "aura_progress_photos_v1";
const { width } = Dimensions.get("window");

type Entry = { id: string; date: string; base64: string };

export default function Progress() {
  const router = useRouter();
  const [entries, setEntries] = useState<Entry[]>([]);
  const [mode, setMode] = useState<"gallery" | "capture" | "compare">("gallery");
  const [selected, setSelected] = useState<[string | null, string | null]>([null, null]);
  const [permission, requestPermission] = useCameraPermissions();
  const [capturing, setCapturing] = useState(false);
  const cameraRef = useRef<CameraView | null>(null);

  const load = useCallback(async () => {
    const raw = await storage.getItem(KEY);
    setEntries(raw ? JSON.parse(raw) : []);
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const persist = async (next: Entry[]) => {
    setEntries(next);
    await storage.setItem(KEY, JSON.stringify(next));
  };

  const capture = async () => {
    if (!cameraRef.current || capturing) return;
    setCapturing(true);
    try {
      const shot = await cameraRef.current.takePictureAsync({ base64: true, quality: 0.35 });
      if (shot?.base64) {
        const entry: Entry = {
          id: `p-${Date.now()}`,
          date: new Date().toISOString(),
          base64: `data:image/jpeg;base64,${shot.base64}`,
        };
        await persist([entry, ...entries]);
      }
    } catch {}
    setCapturing(false);
    setMode("gallery");
  };

  const toggleSelect = (id: string) => {
    const [a, b] = selected;
    if (a === id) return setSelected([null, b]);
    if (b === id) return setSelected([a, null]);
    if (!a) return setSelected([id, b]);
    if (!b) return setSelected([a, id]);
    setSelected([id, null]);
  };

  const removeEntry = async (id: string) => {
    await persist(entries.filter((e) => e.id !== id));
    setSelected(([a, b]) => [a === id ? null : a, b === id ? null : b]);
  };

  // --- CAPTURE MODE ---
  if (mode === "capture") {
    if (!permission?.granted) {
      return (
        <SafeAreaView style={styles.permWrap} testID="progress-perm">
          <Feather name="camera" size={36} color={theme.color.muted} />
          <Text style={styles.permTitle}>Camera needed</Text>
          <Text style={styles.permBody}>Weekly photos never leave your device — they&apos;re stored locally, just for you.</Text>
          <Pressable testID="progress-request-perm" style={styles.primaryBtn} onPress={requestPermission}>
            <Text style={styles.primaryBtnTxt}>Allow Camera</Text>
          </Pressable>
          <Pressable style={styles.linkBtn} onPress={() => setMode("gallery")}>
            <Text style={styles.linkTxt}>Cancel</Text>
          </Pressable>
        </SafeAreaView>
      );
    }
    return (
      <View style={{ flex: 1, backgroundColor: "#000" }} testID="progress-capture">
        <CameraView ref={cameraRef} style={StyleSheet.absoluteFill} facing="front" />
        <SafeAreaView style={styles.captureOverlay} edges={["top", "bottom"]}>
          <View style={styles.captureTop}>
            <Pressable testID="progress-cancel-capture" onPress={() => setMode("gallery")} style={styles.iconBtn}>
              <Feather name="x" size={20} color="#fff" />
            </Pressable>
            <Text style={styles.captureTitle}>WEEKLY PHOTO</Text>
            <View style={{ width: 40 }} />
          </View>
          <View style={styles.captureFrame} />
          <View style={styles.captureBottom}>
            <Pressable testID="progress-shutter" style={styles.shutter} onPress={capture} disabled={capturing}>
              {capturing ? <ActivityIndicator color={theme.color.onSurface} /> : <View style={styles.shutterInner} />}
            </Pressable>
          </View>
        </SafeAreaView>
      </View>
    );
  }

  // --- COMPARE MODE ---
  if (mode === "compare") {
    const [aId, bId] = selected;
    const a = entries.find((e) => e.id === aId);
    const b = entries.find((e) => e.id === bId);
    return (
      <SafeAreaView style={styles.root} edges={["top"]} testID="progress-compare">
        <View style={styles.header}>
          <Pressable testID="progress-back-compare" onPress={() => setMode("gallery")} style={styles.headerBack}>
            <Feather name="arrow-left" size={20} color={theme.color.onSurface} />
          </Pressable>
          <Text style={styles.caption}>SIDE BY SIDE</Text>
        </View>
        <View style={styles.compareRow}>
          <CompareSlot entry={a} label="BEFORE" />
          <CompareSlot entry={b} label="AFTER" />
        </View>
        <View style={styles.compareCaption}>
          <Text style={styles.body}>Long-press any photo in the gallery to remove it. Choose two photos, then compare.</Text>
        </View>
      </SafeAreaView>
    );
  }

  // --- GALLERY MODE ---
  return (
    <SafeAreaView style={styles.root} edges={["top"]} testID="progress-screen">
      <View style={styles.header}>
        <Pressable testID="progress-back" onPress={() => router.back()} style={styles.headerBack}>
          <Feather name="arrow-left" size={20} color={theme.color.onSurface} />
        </Pressable>
        <Text style={styles.caption}>PROGRESS</Text>
      </View>
      <View style={styles.headerBody}>
        <Text style={styles.title}>Your skin, week by week.</Text>
        <Text style={styles.subtitle}>Photos stay on this device. Nothing is uploaded.</Text>
      </View>

      <ScrollView contentContainerStyle={styles.grid}>
        {entries.length === 0 ? (
          <View style={styles.empty}>
            <Feather name="camera" size={32} color={theme.color.muted} />
            <Text style={styles.emptyTitle}>No photos yet</Text>
            <Text style={styles.body}>Snap your first selfie to start your log.</Text>
          </View>
        ) : (
          <View style={styles.thumbGrid}>
            {entries.map((e, idx) => {
              const chosen = selected.includes(e.id);
              const chosenIdx = selected[0] === e.id ? 1 : selected[1] === e.id ? 2 : 0;
              return (
                <Pressable
                  key={e.id}
                  testID={`progress-thumb-${idx}`}
                  onPress={() => toggleSelect(e.id)}
                  onLongPress={() => removeEntry(e.id)}
                  style={[styles.thumbBox, chosen && styles.thumbBoxOn]}
                >
                  <Image source={e.base64} style={styles.thumbImg} contentFit="cover" />
                  <View style={styles.thumbMeta}>
                    <Text style={styles.thumbDate}>
                      {new Date(e.date).toLocaleDateString(undefined, { month: "short", day: "numeric" })}
                    </Text>
                  </View>
                  {chosen && (
                    <View style={styles.thumbBadge}>
                      <Text style={styles.thumbBadgeTxt}>{chosenIdx}</Text>
                    </View>
                  )}
                </Pressable>
              );
            })}
          </View>
        )}
      </ScrollView>

      <View style={styles.footer}>
        <Pressable testID="progress-open-capture" style={styles.primaryBtn} onPress={() => setMode("capture")}>
          <Feather name="camera" size={16} color={theme.color.onBrandPrimary} />
          <Text style={styles.primaryBtnTxt}>New photo</Text>
        </Pressable>
        <Pressable
          testID="progress-open-compare"
          style={[styles.secondaryBtn, (!selected[0] || !selected[1]) && { opacity: 0.4 }]}
          disabled={!selected[0] || !selected[1]}
          onPress={() => setMode("compare")}
        >
          <Feather name="git-branch" size={16} color={theme.color.onSurface} />
          <Text style={styles.secondaryBtnTxt}>Compare</Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

function CompareSlot({ entry, label }: { entry?: Entry; label: string }) {
  return (
    <View style={styles.compareSlot}>
      <Text style={styles.compareLabel}>{label}</Text>
      {entry ? (
        <>
          <Image source={entry.base64} style={styles.compareImg} contentFit="cover" />
          <Text style={styles.compareDate}>
            {new Date(entry.date).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}
          </Text>
        </>
      ) : (
        <View style={styles.compareEmpty}>
          <Feather name="image" size={22} color={theme.color.muted} />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
    gap: theme.space.md,
  },
  headerBack: { width: 40, height: 40, alignItems: "center", justifyContent: "center" },
  headerBody: { paddingHorizontal: theme.space.lg, paddingBottom: theme.space.md },
  caption: { ...typography.caption },
  title: { ...typography.displayL, marginTop: theme.space.sm },
  subtitle: { ...typography.body, marginTop: 4 },
  body: { ...typography.body, textAlign: "center" },
  grid: { paddingHorizontal: theme.space.lg, paddingBottom: theme.space.xxxl },
  empty: { alignItems: "center", paddingVertical: theme.space.xxxl, gap: theme.space.md },
  emptyTitle: { ...typography.displayM },
  thumbGrid: { flexDirection: "row", flexWrap: "wrap", gap: theme.space.md },
  thumbBox: {
    width: (width - theme.space.lg * 2 - theme.space.md * 2) / 3,
    aspectRatio: 3 / 4,
    borderRadius: theme.radius.md,
    overflow: "hidden",
    borderWidth: 2,
    borderColor: "transparent",
    backgroundColor: theme.color.surfaceSecondary,
  },
  thumbBoxOn: { borderColor: theme.color.brand },
  thumbImg: { width: "100%", height: "100%" },
  thumbMeta: {
    position: "absolute",
    bottom: 0,
    left: 0,
    right: 0,
    padding: 6,
    backgroundColor: "rgba(46,44,43,0.55)",
  },
  thumbDate: { color: "#fff", fontSize: 10, fontWeight: "600" },
  thumbBadge: {
    position: "absolute",
    top: 6,
    left: 6,
    width: 22,
    height: 22,
    borderRadius: 11,
    backgroundColor: theme.color.brand,
    alignItems: "center",
    justifyContent: "center",
  },
  thumbBadgeTxt: { color: "#fff", fontSize: 11, fontWeight: "700" },
  footer: {
    flexDirection: "row",
    gap: theme.space.sm,
    padding: theme.space.lg,
    borderTopWidth: 1,
    borderTopColor: theme.color.divider,
  },
  primaryBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    backgroundColor: theme.color.surfaceInverse,
    borderRadius: theme.radius.pill,
    paddingVertical: 14,
  },
  primaryBtnTxt: { color: theme.color.onSurfaceInverse, fontWeight: "600" },
  secondaryBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    borderRadius: theme.radius.pill,
    paddingVertical: 14,
  },
  secondaryBtnTxt: { color: theme.color.onSurface, fontWeight: "600" },

  // capture
  captureOverlay: { flex: 1, justifyContent: "space-between" },
  captureTop: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
  },
  iconBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: "rgba(0,0,0,0.55)",
    alignItems: "center",
    justifyContent: "center",
  },
  captureTitle: { color: "#fff", fontSize: 11, letterSpacing: 2, fontWeight: "600" },
  captureFrame: {
    alignSelf: "center",
    width: width * 0.75,
    height: width * 1,
    borderRadius: (width * 0.75) / 2,
    borderWidth: 2,
    borderColor: "rgba(255,255,255,0.85)",
  },
  captureBottom: { alignItems: "center", paddingBottom: theme.space.lg },
  shutter: {
    width: 76,
    height: 76,
    borderRadius: 38,
    backgroundColor: "#fff",
    alignItems: "center",
    justifyContent: "center",
  },
  shutterInner: {
    width: 60,
    height: 60,
    borderRadius: 30,
    borderWidth: 2,
    borderColor: theme.color.surfaceInverse,
  },

  // perm
  permWrap: { flex: 1, alignItems: "center", justifyContent: "center", padding: theme.space.xl, backgroundColor: theme.color.surface },
  permTitle: { ...typography.displayM, marginTop: theme.space.lg, marginBottom: theme.space.sm, textAlign: "center" },
  permBody: { ...typography.body, textAlign: "center", marginBottom: theme.space.xl },
  linkBtn: { padding: theme.space.md },
  linkTxt: { color: theme.color.onSurface, textDecorationLine: "underline", fontSize: 13 },

  // compare
  compareRow: { flexDirection: "row", gap: theme.space.md, paddingHorizontal: theme.space.lg, marginTop: theme.space.md },
  compareSlot: { flex: 1, borderRadius: theme.radius.md, overflow: "hidden" },
  compareLabel: { fontSize: 11, letterSpacing: 1.5, color: theme.color.muted, fontWeight: "600", marginBottom: 6 },
  compareImg: { width: "100%", aspectRatio: 3 / 4, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary },
  compareEmpty: {
    width: "100%",
    aspectRatio: 3 / 4,
    borderRadius: theme.radius.md,
    backgroundColor: theme.color.surfaceSecondary,
    alignItems: "center",
    justifyContent: "center",
  },
  compareDate: { fontSize: 12, color: theme.color.muted, marginTop: 6, textAlign: "center" },
  compareCaption: { paddingHorizontal: theme.space.lg, marginTop: theme.space.xl },
});
