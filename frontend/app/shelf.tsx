import { useCallback, useRef, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, Pressable, TextInput, ActivityIndicator, Linking, Platform,
} from "react-native";
import { useFocusEffect, useLocalSearchParams, useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import * as ImagePicker from "expo-image-picker";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { loadRegion, formatPrice } from "@/src/region-store";
import { shrinkPhoto } from "@/src/face-photo";
import MoodImage from "@/src/components/MoodImage";
import { STEP_LABELS, type Product } from "@/src/types";

type ShelfItem = {
  id: string; name: string; brand: string; step: string; verdict: "keep" | "swap"; reason: string;
  time_of_day: string[]; key_ingredients: string[]; alternative: Product | null;
};
type Draft = { brand: string; name: string; step: string; catalog_id?: string; source: "typed" | "photo" };
type Suggestion = { brand: string; name: string; step: string; catalog_id?: string; source: "nira" | "live" | "ai" };
type Found = { brand: string; name: string; step: string; checked: boolean; status?: "adding" | "done" | "failed" };
const STEPS = ["cleanser", "toner", "serum", "treatment", "eye", "moisturizer", "sunscreen"];
const STEP_NAMES: Record<string, string> = { ...STEP_LABELS, treatment: "Treatment", eye: "Eye care" };

export default function Shelf() {
  const router = useRouter();
  const { next } = useLocalSearchParams<{ next?: string }>();
  const [items, setItems] = useState<ShelfItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Suggestion[]>([]);
  const [suggesting, setSuggesting] = useState(false);
  const [found, setFound] = useState<Found[] | null>(null);
  const fastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const aiTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latest = useRef("");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [permBlocked, setPermBlocked] = useState(false);

  const load = useCallback(async () => {
    const id = await getDeviceId();
    const region = await loadRegion();
    try {
      const r = await api<{ items: ShelfItem[] }>(`/shelf/${id}?region=${region}`);
      setItems(r.items);
    } catch {}
    setLoading(false);
  }, []);
  useFocusEffect(useCallback(() => { load(); }, [load]));

  const merge = (base: Suggestion[], extra: Suggestion[]) => {
    const key = (s: Suggestion) => `${s.brand}${s.name}`.toLowerCase().replace(/[^a-z0-9]/g, "");
    const seen = new Set(base.map(key));
    return [...base, ...extra.filter((s) => !seen.has(key(s)))].slice(0, 10);
  };

  // Type-ahead: NIRA + live database after a short pause, AI only once typing settles.
  const search = (q: string) => {
    setQuery(q);
    latest.current = q.trim();
    if (fastTimer.current) clearTimeout(fastTimer.current);
    if (aiTimer.current) clearTimeout(aiTimer.current);
    if (q.trim().length < 2) {
      setResults([]);
      setSuggesting(false);
      return;
    }
    setSuggesting(true);
    const term = q.trim();
    // Drop AI rows that belonged to an earlier search term.
    setResults((prev) => prev.filter((p) => p.source !== "ai"));
    fastTimer.current = setTimeout(async () => {
      const region = await loadRegion();
      try {
        const r = await api<{ results: Suggestion[] }>(`/shelf/suggest?q=${encodeURIComponent(term)}&region=${region}`);
        if (latest.current === term) setResults((prev) => merge(r.results, prev.filter((p) => p.source === "ai" && (p as any).term === term)));
      } catch {}
    }, 250);
    aiTimer.current = setTimeout(async () => {
      const id = await getDeviceId();
      try {
        const r = await api<{ results: Suggestion[] }>(`/shelf/suggest?q=${encodeURIComponent(term)}&ai=true&device_id=${id}`);
        if (latest.current === term) setResults((prev) => merge(prev.filter((p) => p.source !== "ai"), r.results.map((x) => ({ ...x, term }))));
      } catch {}
      if (latest.current === term) setSuggesting(false);
    }, 800);
  };

  const pickPhoto = async (mode: "camera" | "library") => {
    const perm = mode === "camera" ? await ImagePicker.getCameraPermissionsAsync() : await ImagePicker.getMediaLibraryPermissionsAsync();
    let granted = perm.granted;
    if (!granted) {
      if (!perm.canAskAgain) { setPermBlocked(true); return null; }
      const req = mode === "camera" ? await ImagePicker.requestCameraPermissionsAsync() : await ImagePicker.requestMediaLibraryPermissionsAsync();
      granted = req.granted;
      if (!granted) {
        if (!req.canAskAgain) setPermBlocked(true);
        setError("No problem — you can type the product name instead.");
        return null;
      }
    }
    const res = mode === "camera"
      ? await ImagePicker.launchCameraAsync({ quality: 0.8 })
      : await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 0.8 });
    return res.canceled || !res.assets?.[0] ? null : res.assets[0].uri;
  };

  const wholeShelf = async (mode: "camera" | "library") => {
    setError(null);
    const uri = await pickPhoto(mode);
    if (!uri) return;
    setBusy("reading");
    try {
      const small = await shrinkPhoto(uri, 1280);
      const id = await getDeviceId();
      const r = await api<{ products: { brand: string; name: string; step: string }[] }>("/shelf/identify-many", {
        method: "POST", body: JSON.stringify({ device_id: id, image_base64: small.base64 }),
      });
      if (!r.products.length) setError("We couldn't read any labels. Try a closer, clearer photo — or type the names.");
      else setFound(r.products.map((p) => ({ ...p, checked: true })));
    } catch (e: any) {
      setError(/429|Too many/.test(String(e?.message)) ? "Too many photos this hour — type the names instead." : "Couldn't read the photo. Try again or type the names.");
    }
    setBusy(null);
  };

  const addSelected = async () => {
    if (!found) return;
    const id = await getDeviceId();
    const region = await loadRegion();
    setBusy("bulk");
    setError(null);
    const list = [...found];
    for (let i = 0; i < list.length; i++) {
      if (!list[i].checked || !list[i].name.trim() || list[i].status === "done") continue;
      list[i] = { ...list[i], status: "adding" };
      setFound([...list]);
      try {
        await api(`/shelf?region=${region}`, {
          method: "POST",
          body: JSON.stringify({ device_id: id, brand: list[i].brand, name: list[i].name, step: list[i].step, source: "photo" }),
        });
        list[i] = { ...list[i], status: "done" };
      } catch (e: any) {
        list[i] = { ...list[i], status: "failed" };
        if (/429|a lot this hour|full/.test(String(e?.message))) {
          setError("You've hit the hourly limit or a full shelf — the rest weren't added. Try again later.");
          setFound([...list]);
          break;
        }
      }
      setFound([...list]);
      await load();
    }
    setBusy(null);
    if (list.every((f) => !f.checked || f.status === "done")) setFound(null);
  };

  const fromPhoto = async (mode: "camera" | "library") => {
    setError(null);
    const uri = await pickPhoto(mode);
    if (!uri) return;
    setBusy("reading");
    try {
      const small = await shrinkPhoto(uri, 640);
      const id = await getDeviceId();
      const r = await api<{ found: boolean; brand: string; name: string; step: string }>("/shelf/identify", {
        method: "POST", body: JSON.stringify({ device_id: id, image_base64: small.base64 }),
      });
      if (!r.found) setError("We couldn't read that label. Try a clearer photo or type the name.");
      else setDraft({ brand: r.brand, name: r.name, step: r.step, source: "photo" });
    } catch (e: any) {
      setError(e?.message?.includes("429") ? "Too many photos this hour — type the name instead." : "Couldn't read the photo. Try again or type the name.");
    }
    setBusy(null);
  };

  const save = async () => {
    if (!draft?.name.trim()) return;
    setBusy("saving");
    setError(null);
    try {
      const id = await getDeviceId();
      const region = await loadRegion();
      await api(`/shelf?region=${region}`, {
        method: "POST",
        body: JSON.stringify({ device_id: id, brand: draft.brand, name: draft.name, step: draft.step, catalog_id: draft.catalog_id, source: draft.source }),
      });
      setDraft(null);
      setQuery("");
      setResults([]);
      await load();
    } catch {
      setError("Couldn't add that product. Please try again.");
    }
    setBusy(null);
  };

  const remove = async (itemId: string) => {
    const id = await getDeviceId();
    setItems((xs) => xs.filter((x) => x.id !== itemId));
    try { await api(`/shelf/${id}/${itemId}`, { method: "DELETE" }); } catch { load(); }
  };

  const done = () => (next === "home" ? router.replace("/(tabs)") : router.back());

  return (
    <SafeAreaView style={styles.root} edges={["top", "bottom"]} testID="shelf-screen">
      <View style={styles.header}>
        <Pressable testID="shelf-back" onPress={done} style={styles.iconBtn}>
          <Feather name={next === "home" ? "x" : "arrow-left"} size={20} color={theme.color.onSurface} />
        </Pressable>
      </View>
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <Text style={styles.caption}>MY SHELF</Text>
        <Text style={styles.title}>What you already use.</Text>
        <Text style={styles.sub}>We keep what suits you, suggest a swap only where something doesn&apos;t, and fill missing steps.</Text>

        {!draft && !found && (
          <>
            <Pressable testID="shelf-whole-camera" onPress={() => wholeShelf("camera")} style={styles.wholeBtn} disabled={!!busy}>
              <Feather name="grid" size={18} color={theme.color.onSurfaceInverse} />
              <View style={{ flex: 1 }}>
                <Text style={styles.wholeTitle}>Photograph my whole shelf</Text>
                <Text style={styles.wholeSub}>One photo, up to 12 products</Text>
              </View>
              <Pressable testID="shelf-whole-library" onPress={() => wholeShelf("library")} hitSlop={8} style={styles.wholeAlt} disabled={!!busy}>
                <Text style={styles.wholeAltTxt}>From photos</Text>
              </Pressable>
            </Pressable>
            <View style={styles.addRow}>
              <Pressable testID="shelf-add-camera" onPress={() => fromPhoto("camera")} style={styles.addBtn} disabled={!!busy}>
                <Feather name="camera" size={18} color={theme.color.onSurface} />
                <Text style={styles.addTxt}>Snap the bottle</Text>
              </Pressable>
              <Pressable testID="shelf-add-library" onPress={() => fromPhoto("library")} style={styles.addBtn} disabled={!!busy}>
                <Feather name="image" size={18} color={theme.color.onSurface} />
                <Text style={styles.addTxt}>From photos</Text>
              </Pressable>
            </View>
            {permBlocked && (
              <Pressable testID="shelf-open-settings" onPress={() => Linking.openSettings()} style={styles.settingsBtn}>
                <Text style={styles.settingsTxt}>Photo access is off — Open Settings to allow it</Text>
              </Pressable>
            )}
            <View style={styles.searchBox}>
              <Feather name="search" size={16} color={theme.color.muted} />
              <TextInput
                testID="shelf-search-input"
                style={styles.searchInput}
                placeholder="Or type a product, e.g. Niacinamide serum"
                placeholderTextColor={theme.color.muted}
                value={query}
                onChangeText={search}
                returnKeyType="done"
              />
            </View>
            {(results.length > 0 || suggesting) && query.trim().length >= 2 && (
              <View style={styles.dropdown} testID="shelf-suggestions">
                {results.map((r, i) => (
                  <Pressable
                    key={`${r.brand}-${r.name}-${i}`}
                    testID={`shelf-result-${i}`}
                    onPress={() => setDraft({ brand: r.brand, name: r.name, step: r.step, catalog_id: r.catalog_id, source: "typed" })}
                    style={styles.result}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={styles.resultBrand}>{r.brand}</Text>
                      <Text style={styles.resultName} numberOfLines={1}>{r.name}</Text>
                    </View>
                    <View style={{ alignItems: "flex-end", gap: 2 }}>
                      <Text style={styles.resultStep}>{STEP_NAMES[r.step] || r.step}</Text>
                      {r.source === "ai" && <Text style={styles.aiTag} testID={`shelf-result-ai-${i}`}>suggested</Text>}
                    </View>
                  </Pressable>
                ))}
                {suggesting && <ActivityIndicator style={{ padding: theme.space.sm }} color={theme.color.brand} testID="shelf-suggest-loading" />}
              </View>
            )}
            {query.trim().length >= 2 && (
              <Pressable
                testID="shelf-add-typed"
                onPress={() => setDraft({ brand: "", name: query.trim(), step: "", source: "typed" })}
                style={styles.result}
              >
                <Text style={styles.resultName}>Add &quot;{query.trim()}&quot; as typed</Text>
                <Feather name="plus" size={16} color={theme.color.brand} />
              </Pressable>
            )}
          </>
        )}

        {found && (
          <View style={styles.draft} testID="shelf-found">
            <Text style={styles.section}>WE FOUND {found.length} PRODUCT{found.length === 1 ? "" : "S"}</Text>
            <Text style={styles.sub}>Untick anything wrong, fix names or steps, then add.</Text>
            {found.map((f, i) => (
              <View key={i} style={styles.foundRow} testID={`shelf-found-${i}`}>
                <Pressable
                  testID={`shelf-found-check-${i}`}
                  onPress={() => setFound(found.map((x, j) => (j === i ? { ...x, checked: !x.checked } : x)))}
                  style={styles.checkBox}
                  accessibilityRole="checkbox"
                  accessibilityState={{ checked: f.checked }}
                  disabled={f.status === "done"}
                >
                  <Feather name={f.status === "done" ? "check-circle" : f.checked ? "check-square" : "square"} size={22}
                    color={f.status === "done" ? theme.color.success : f.checked ? theme.color.brand : theme.color.muted} />
                </Pressable>
                <View style={{ flex: 1, gap: 6 }}>
                  <TextInput testID={`shelf-found-name-${i}`} style={styles.fieldSm} value={[f.brand, f.name].filter(Boolean).join(" ")}
                    editable={f.status !== "done"}
                    onChangeText={(t) => setFound(found.map((x, j) => (j === i ? { ...x, brand: "", name: t } : x)))} />
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
                    {STEPS.map((s) => (
                      <Pressable key={s} testID={`shelf-found-step-${i}-${s}`} onPress={() => setFound(found.map((x, j) => (j === i ? { ...x, step: s } : x)))}
                        style={[styles.stepChipSm, f.step === s && styles.stepChipSel]} disabled={f.status === "done"}>
                        <Text style={[styles.stepTxt, f.step === s && styles.stepTxtSel]}>{STEP_NAMES[s]}</Text>
                      </Pressable>
                    ))}
                  </ScrollView>
                  {f.status === "adding" && <Text style={styles.sub}>Checking fit…</Text>}
                  {f.status === "failed" && <Text style={styles.error}>Couldn&apos;t add this one.</Text>}
                </View>
              </View>
            ))}
            <View style={styles.addRow}>
              <Pressable testID="shelf-found-cancel" onPress={() => setFound(null)} style={styles.addBtn} disabled={busy === "bulk"}>
                <Text style={styles.addTxt}>Cancel</Text>
              </Pressable>
              <Pressable testID="shelf-found-add" onPress={addSelected} disabled={busy === "bulk" || !found.some((f) => f.checked && f.status !== "done")}
                style={[styles.saveBtn, !found.some((f) => f.checked && f.status !== "done") && { opacity: 0.4 }]}>
                {busy === "bulk" ? <ActivityIndicator color={theme.color.onSurfaceInverse} /> : <Text style={styles.saveTxt}>Add selected ({found.filter((f) => f.checked && f.status !== "done").length})</Text>}
              </Pressable>
            </View>
          </View>
        )}

        {busy === "reading" && (
          <View style={styles.busy}><ActivityIndicator color={theme.color.brand} /><Text style={styles.sub}>Reading the label…</Text></View>
        )}

        {draft && (
          <View style={styles.draft} testID="shelf-draft">
            <Text style={styles.section}>CHECK THE DETAILS</Text>
            <TextInput testID="shelf-draft-brand" style={styles.field} value={draft.brand} placeholder="Brand" placeholderTextColor={theme.color.muted}
              onChangeText={(t) => setDraft({ ...draft, brand: t, catalog_id: undefined })} />
            <TextInput testID="shelf-draft-name" style={styles.field} value={draft.name} placeholder="Product name" placeholderTextColor={theme.color.muted}
              onChangeText={(t) => setDraft({ ...draft, name: t, catalog_id: undefined })} />
            <Text style={styles.fieldLabel}>Which step is it?</Text>
            <View style={styles.stepWrap}>
              {STEPS.map((s) => (
                <Pressable key={s} testID={`shelf-step-${s}`} onPress={() => setDraft({ ...draft, step: s })}
                  style={[styles.stepChip, draft.step === s && styles.stepChipSel]}>
                  <Text style={[styles.stepTxt, draft.step === s && styles.stepTxtSel]}>{STEP_NAMES[s]}</Text>
                </Pressable>
              ))}
            </View>
            <View style={styles.addRow}>
              <Pressable testID="shelf-draft-cancel" onPress={() => setDraft(null)} style={styles.addBtn}>
                <Text style={styles.addTxt}>Cancel</Text>
              </Pressable>
              <Pressable testID="shelf-draft-save" onPress={save} disabled={busy === "saving" || !draft.name.trim()}
                style={[styles.saveBtn, (!draft.name.trim()) && { opacity: 0.4 }]}>
                {busy === "saving" ? <ActivityIndicator color={theme.color.onSurfaceInverse} /> : <Text style={styles.saveTxt}>Add &amp; check fit</Text>}
              </Pressable>
            </View>
            {busy === "saving" && <Text style={styles.sub}>NIRA is checking how it suits your skin…</Text>}
          </View>
        )}

        {error && <Text style={styles.error} testID="shelf-error">{error}</Text>}

        <Text style={styles.section}>ON YOUR SHELF{items.length ? ` · ${items.length}` : ""}</Text>
        {loading ? <ActivityIndicator color={theme.color.brand} /> : items.length === 0 ? (
          <Text style={styles.sub}>Nothing yet. Add your cleanser, serums, night cream or eye cream.</Text>
        ) : items.map((it, i) => (
          <View key={it.id} style={styles.item} testID={`shelf-item-${i}`}>
            <View style={styles.itemHead}>
              <View style={[styles.verdict, it.verdict === "swap" ? styles.verdictSwap : styles.verdictKeep]}>
                <Feather name={it.verdict === "swap" ? "refresh-cw" : "check"} size={11} color={it.verdict === "swap" ? theme.color.brand : theme.color.success} />
                <Text style={[styles.verdictTxt, { color: it.verdict === "swap" ? theme.color.brand : theme.color.success }]}>
                  {it.verdict === "swap" ? "SWAP SUGGESTED" : "KEEP USING"}
                </Text>
              </View>
              <Pressable testID={`shelf-remove-${i}`} onPress={() => remove(it.id)} style={styles.removeBtn} accessibilityLabel="Remove from shelf">
                <Feather name="trash-2" size={16} color={theme.color.muted} />
              </Pressable>
            </View>
            <Text style={styles.itemName}>{[it.brand, it.name].filter(Boolean).join(" ")}</Text>
            <Text style={styles.itemMeta}>{STEP_NAMES[it.step] || it.step} · {it.time_of_day.map((t) => t.toUpperCase()).join(" + ")}</Text>
            <Text style={styles.itemReason}>{it.reason}</Text>
            {it.verdict === "swap" && it.alternative && (
              <Pressable testID={`shelf-alt-${i}`} onPress={() => router.push(`/product/${it.alternative!.id}`)} style={styles.alt}>
                <MoodImage step={it.alternative.step} productId={it.alternative.id} style={styles.altImg} />
                <View style={{ flex: 1 }}>
                  <Text style={styles.altLabel}>TRY INSTEAD</Text>
                  <Text style={styles.altName}>{it.alternative.brand} {it.alternative.name}</Text>
                  <Text style={styles.altPrice}>{formatPrice(it.alternative)}</Text>
                </View>
                <Feather name="chevron-right" size={16} color={theme.color.muted} />
              </Pressable>
            )}
          </View>
        ))}
      </ScrollView>
      {next === "home" && (
        <View style={styles.footer}>
          <Pressable testID="shelf-done" onPress={done} style={styles.cta}>
            <Text style={styles.saveTxt}>See my routine</Text>
          </Pressable>
        </View>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: { paddingHorizontal: theme.space.md },
  iconBtn: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  scroll: { paddingHorizontal: theme.space.lg, paddingBottom: theme.space.xxxl, gap: theme.space.md, width: "100%", maxWidth: 640, alignSelf: "center" },
  caption: { ...typography.caption },
  title: { ...typography.displayL },
  sub: { fontSize: 13, color: theme.color.muted, lineHeight: 19 },
  section: { ...typography.caption, marginTop: theme.space.md },
  addRow: { flexDirection: "row", gap: theme.space.sm },
  addBtn: { flex: 1, minHeight: 52, flexDirection: "row", gap: theme.space.sm, alignItems: "center", justifyContent: "center", borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.borderStrong },
  addTxt: { fontSize: 14, color: theme.color.onSurface, fontWeight: "500" },
  settingsBtn: { minHeight: 44, justifyContent: "center" },
  settingsTxt: { fontSize: 13, color: theme.color.brand, textDecorationLine: "underline" },
  searchBox: { flexDirection: "row", alignItems: "center", gap: theme.space.sm, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.pill, paddingHorizontal: theme.space.md, minHeight: 48 },
  searchInput: { flex: 1, fontSize: 15, color: theme.color.onSurface, minHeight: 44, ...Platform.select({ web: { outlineStyle: "none" } as any, default: {} }) },
  result: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: theme.space.sm, minHeight: 52, paddingHorizontal: theme.space.md, paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: theme.color.divider },
  resultName: { fontSize: 14, color: theme.color.onSurface },
  resultBrand: { fontSize: 11, color: theme.color.muted, fontWeight: "600" },
  aiTag: { fontSize: 9, letterSpacing: 1, color: theme.color.brand, textTransform: "uppercase", fontWeight: "700" },
  dropdown: { borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.md, marginTop: -6, backgroundColor: theme.color.surface, overflow: "hidden" },
  wholeBtn: { flexDirection: "row", alignItems: "center", gap: theme.space.md, minHeight: 64, paddingHorizontal: theme.space.md, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceInverse },
  wholeTitle: { color: theme.color.onSurfaceInverse, fontSize: 15, fontWeight: "600" },
  wholeSub: { color: theme.color.onSurfaceInverse, opacity: 0.7, fontSize: 12, marginTop: 2 },
  wholeAlt: { minHeight: 44, justifyContent: "center", paddingHorizontal: 8 },
  wholeAltTxt: { color: theme.color.onSurfaceInverse, fontSize: 12, textDecorationLine: "underline" },
  foundRow: { flexDirection: "row", gap: theme.space.sm, paddingVertical: theme.space.sm, borderBottomWidth: 1, borderBottomColor: theme.color.divider },
  checkBox: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  fieldSm: { minHeight: 44, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.md, paddingHorizontal: theme.space.md, fontSize: 14, color: theme.color.onSurface, backgroundColor: theme.color.surface },
  stepChipSm: { minHeight: 36, paddingHorizontal: 12, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.borderStrong, justifyContent: "center", backgroundColor: theme.color.surface },
  resultStep: { fontSize: 11, color: theme.color.muted, textTransform: "uppercase", letterSpacing: 1 },
  busy: { flexDirection: "row", gap: theme.space.sm, alignItems: "center" },
  draft: { gap: theme.space.sm, padding: theme.space.md, borderRadius: theme.radius.lg, borderWidth: 1, borderColor: theme.color.border, backgroundColor: theme.color.surfaceSecondary },
  field: { minHeight: 48, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.md, paddingHorizontal: theme.space.md, fontSize: 15, color: theme.color.onSurface, backgroundColor: theme.color.surface },
  fieldLabel: { fontSize: 13, color: theme.color.onSurfaceSecondary, marginTop: theme.space.xs },
  stepWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  stepChip: { minHeight: 40, paddingHorizontal: 14, borderRadius: theme.radius.pill, borderWidth: 1, borderColor: theme.color.borderStrong, justifyContent: "center", backgroundColor: theme.color.surface },
  stepChipSel: { backgroundColor: theme.color.surfaceInverse, borderColor: theme.color.surfaceInverse },
  stepTxt: { fontSize: 12, color: theme.color.onSurface },
  stepTxtSel: { color: theme.color.onSurfaceInverse },
  saveBtn: { flex: 1.4, minHeight: 52, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceInverse, alignItems: "center", justifyContent: "center" },
  saveTxt: { color: theme.color.onSurfaceInverse, fontWeight: "600", fontSize: 14 },
  error: { color: theme.color.brand, fontSize: 13 },
  item: { padding: theme.space.md, borderRadius: theme.radius.lg, borderWidth: 1, borderColor: theme.color.border, gap: 4 },
  removeBtn: { width: 44, height: 44, alignItems: "center", justifyContent: "center", marginRight: -10 },
  itemHead: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  verdict: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 8, paddingVertical: 4, borderRadius: theme.radius.sm },
  verdictKeep: { backgroundColor: theme.color.surfaceSecondary },
  verdictSwap: { backgroundColor: theme.color.brandTertiary },
  verdictTxt: { fontSize: 10, letterSpacing: 1.2, fontWeight: "700" },
  itemName: { fontSize: 16, fontWeight: "600", color: theme.color.onSurface, marginTop: 4 },
  itemMeta: { fontSize: 12, color: theme.color.muted },
  itemReason: { fontSize: 13, lineHeight: 19, color: theme.color.onSurfaceSecondary, marginTop: 2 },
  alt: { flexDirection: "row", alignItems: "center", gap: theme.space.md, marginTop: theme.space.sm, padding: theme.space.sm, borderRadius: theme.radius.md, backgroundColor: theme.color.surfaceSecondary, minHeight: 64 },
  altImg: { width: 48, height: 48, borderRadius: theme.radius.sm },
  altLabel: { fontSize: 9, letterSpacing: 1.4, color: theme.color.brand, fontWeight: "700" },
  altName: { fontSize: 13, color: theme.color.onSurface, fontWeight: "500" },
  altPrice: { fontFamily: theme.font.serif, fontSize: 13, color: theme.color.brand },
  footer: { padding: theme.space.lg, borderTopWidth: 1, borderTopColor: theme.color.divider },
  cta: { backgroundColor: theme.color.surfaceInverse, borderRadius: theme.radius.pill, minHeight: 52, alignItems: "center", justifyContent: "center", width: "100%", maxWidth: 640, alignSelf: "center" },
});
