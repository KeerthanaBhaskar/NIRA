import { useRef, useState } from "react";
import { View, Text, StyleSheet, Pressable, ActivityIndicator, Dimensions, Linking } from "react-native";
import { CameraView, useCameraPermissions } from "expo-camera";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { saveFacePhoto, shrinkPhoto } from "@/src/face-photo";

const { width } = Dimensions.get("window");

export default function Scan() {
  const router = useRouter();
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraView | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const capture = async () => {
    if (!cameraRef.current || analyzing) return;
    setAnalyzing(true);
    setError(null);
    try {
      const photo = await cameraRef.current.takePictureAsync({ quality: 0.8 });
      if (!photo?.uri) throw new Error("No photo");
      const small = await shrinkPhoto(photo.uri, 720);
      const id = await getDeviceId();
      await api(`/scan`, {
        method: "POST",
        body: JSON.stringify({ device_id: id, image_base64: small.base64 }),
      });
      // The photo is kept only on this phone, for the face map.
      await saveFacePhoto(small);
      router.replace("/scan-results");
    } catch (e: any) {
      setError(e.message || "Scan failed. Try the quiz instead.");
    } finally {
      setAnalyzing(false);
    }
  };

  if (!permission) {
    return (
      <View style={styles.center} testID="scan-loading">
        <ActivityIndicator color={theme.color.brand} />
      </View>
    );
  }

  if (!permission.granted) {
    return (
      <SafeAreaView style={styles.center} testID="scan-permission">
        <Feather name="camera-off" size={36} color={theme.color.muted} />
        <Text style={styles.permTitle}>Camera access needed</Text>
        <Text style={styles.permBody}>
          We only use your camera on this screen to analyze your skin. Your photo is analyzed securely, then kept only
          on this phone so we can circle what we found.
        </Text>
        {permission.canAskAgain ? (
          <Pressable testID="scan-request-perm" style={styles.primaryBtn} onPress={requestPermission}>
            <Text style={styles.primaryBtnTxt}>Allow Camera</Text>
          </Pressable>
        ) : (
          <Pressable testID="scan-open-settings" style={styles.primaryBtn} onPress={() => Linking.openSettings()}>
            <Text style={styles.primaryBtnTxt}>Open Settings</Text>
          </Pressable>
        )}
        <Pressable testID="scan-fallback-quiz" style={styles.linkBtn} onPress={() => router.replace("/quiz")}>
          <Text style={styles.linkTxt}>Prefer the quiz instead?</Text>
        </Pressable>
      </SafeAreaView>
    );
  }

  return (
    <View style={styles.root} testID="scan-screen">
      <CameraView
        ref={cameraRef}
        style={StyleSheet.absoluteFill}
        facing="front"
      />
      <SafeAreaView style={styles.overlay} edges={["top", "bottom"]}>
        <View style={styles.topRow}>
          <Pressable testID="scan-close" onPress={() => router.back()} style={styles.iconBtn}>
            <Feather name="x" size={22} color="#fff" />
          </Pressable>
          <Text style={styles.topLabel}>FACE SCAN</Text>
          <View style={{ width: 42 }} />
        </View>

        <View style={styles.viewfinderWrap}>
          <View style={styles.viewfinder} />
          <Text style={styles.hint}>Center your face inside the oval, in even light.</Text>
        </View>

        {error && (
          <View style={styles.errorBanner} testID="scan-error">
            <Text style={styles.errorTxt}>{error}</Text>
          </View>
        )}

        <View style={styles.controls}>
          <Pressable testID="scan-quiz-link" onPress={() => router.replace("/quiz")} style={styles.linkBtn}>
            <Text style={styles.linkTxtLight}>Prefer a quiz?</Text>
          </Pressable>
          <Pressable
            testID="scan-capture"
            style={styles.shutter}
            onPress={capture}
            disabled={analyzing}
          >
            {analyzing ? <ActivityIndicator color={theme.color.onSurface} /> : <View style={styles.shutterInner} />}
          </Pressable>
          <View style={{ width: 80 }} />
        </View>

        {analyzing && (
          <View style={styles.analyzing} testID="scan-analyzing">
            <ActivityIndicator color="#fff" />
            <Text style={styles.analyzingTxt}>Analyzing your skin…</Text>
          </View>
        )}
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#000" },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: theme.space.xl, backgroundColor: theme.color.surface },
  overlay: { flex: 1, justifyContent: "space-between" },
  topRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
  },
  iconBtn: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: "rgba(0,0,0,0.5)",
    alignItems: "center",
    justifyContent: "center",
  },
  topLabel: { color: "#fff", fontSize: 12, letterSpacing: 2, fontWeight: "600" },
  viewfinderWrap: { alignItems: "center", justifyContent: "center", flex: 1 },
  viewfinder: {
    width: width * 0.7,
    height: width * 0.95,
    borderRadius: (width * 0.7) / 2,
    borderWidth: 2,
    borderColor: "rgba(255,255,255,0.85)",
  },
  hint: { color: "#fff", opacity: 0.85, textAlign: "center", marginTop: theme.space.lg, fontSize: 13, paddingHorizontal: theme.space.xl },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: theme.space.lg,
    paddingBottom: theme.space.lg,
  },
  shutter: {
    width: 78,
    height: 78,
    borderRadius: 39,
    backgroundColor: "#fff",
    alignItems: "center",
    justifyContent: "center",
  },
  shutterInner: {
    width: 62,
    height: 62,
    borderRadius: 31,
    borderWidth: 2,
    borderColor: theme.color.surfaceInverse,
  },
  linkBtn: { padding: theme.space.sm, width: 80 },
  linkTxt: { color: theme.color.onSurface, textDecorationLine: "underline", fontSize: 13 },
  linkTxtLight: { color: "#fff", textDecorationLine: "underline", fontSize: 12, opacity: 0.9 },
  permTitle: { ...typography.displayM, marginTop: theme.space.lg, marginBottom: theme.space.sm, textAlign: "center" },
  permBody: { ...typography.body, textAlign: "center", marginBottom: theme.space.xl },
  primaryBtn: {
    backgroundColor: theme.color.surfaceInverse,
    paddingHorizontal: theme.space.xl,
    paddingVertical: 14,
    borderRadius: theme.radius.pill,
  },
  primaryBtnTxt: { color: theme.color.onSurfaceInverse, fontWeight: "600" },
  errorBanner: {
    marginHorizontal: theme.space.lg,
    padding: theme.space.md,
    backgroundColor: "rgba(179,102,89,0.9)",
    borderRadius: theme.radius.md,
  },
  errorTxt: { color: "#fff", fontSize: 13 },
  analyzing: {
    position: "absolute",
    top: 0, left: 0, right: 0, bottom: 0,
    backgroundColor: "rgba(0,0,0,0.55)",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.md,
  },
  analyzingTxt: { color: "#fff", fontSize: 15 },
});
