import { useState } from "react";
import { View, Text, StyleSheet, Pressable, ScrollView, ActivityIndicator } from "react-native";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import Feather from "@react-native-vector-icons/feather";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";
import { SKIN_TONES } from "@/src/types";

type Q = {
  key: string;
  title: string;
  subtitle?: string;
  multi?: boolean;
  exclusive?: string; // option that clears all others in a multi question
  swatches?: boolean;
  options: { value: string; label: string; color?: string }[];
};

const QUESTIONS: Q[] = [
  {
    key: "skin_type",
    title: "How does your skin feel a few hours after washing?",
    options: [
      { value: "dry", label: "Tight and dry all over" },
      { value: "oily", label: "Shiny across the whole face" },
      { value: "combination", label: "Oily T-zone, drier cheeks" },
      { value: "normal", label: "Comfortable and balanced" },
      { value: "sensitive", label: "Red, itchy, or reactive" },
    ],
  },
  {
    key: "concerns",
    title: "What would you like to work on?",
    subtitle: "Pick all that apply.",
    multi: true,
    options: [
      { value: "acne", label: "Acne / breakouts" },
      { value: "hyperpigmentation", label: "Dark spots / uneven tone" },
      { value: "dryness", label: "Dryness" },
      { value: "oiliness", label: "Excess oil" },
      { value: "wrinkles", label: "Fine lines & wrinkles" },
      { value: "dullness", label: "Dull, tired-looking skin" },
      { value: "redness", label: "Redness" },
      { value: "large_pores", label: "Large pores" },
    ],
  },
  {
    key: "concern_zones",
    title: "Where on your face do you notice it most?",
    subtitle: "We'll circle these on your face map.",
    multi: true,
    options: [
      { value: "forehead", label: "Forehead" },
      { value: "t_zone", label: "T-zone & nose" },
      { value: "cheeks", label: "Cheeks" },
      { value: "under_eyes", label: "Under-eyes" },
      { value: "around_mouth", label: "Around the mouth" },
      { value: "chin", label: "Chin & jaw" },
    ],
  },
  {
    key: "avoid",
    title: "Does anything make your skin react?",
    subtitle: "We'll keep these out of your routine.",
    multi: true,
    exclusive: "none",
    options: [
      { value: "fragrance", label: "Fragrance" },
      { value: "essential_oils", label: "Essential oils" },
      { value: "alcohol", label: "Drying alcohol" },
      { value: "strong_actives", label: "Strong acids or retinoids" },
      { value: "none", label: "Nothing I know of" },
    ],
  },
  {
    key: "climate",
    title: "What's the weather like where you live?",
    options: [
      { value: "humid", label: "Hot and humid" },
      { value: "dry", label: "Hot and dry" },
      { value: "temperate", label: "Mild, a bit of everything" },
      { value: "cold", label: "Cold, long winters" },
      { value: "varies", label: "I travel a lot / it changes" },
    ],
  },
  {
    key: "routine_depth",
    title: "How many steps do you actually want?",
    options: [
      { value: "minimal", label: "Keep it to 3 steps" },
      { value: "balanced", label: "4 steps — a little extra" },
      { value: "full", label: "The full 5-step ritual" },
    ],
  },
  {
    key: "age_range",
    title: "Which age range fits you best?",
    options: [
      { value: "under_25", label: "Under 25" },
      { value: "25_34", label: "25 – 34" },
      { value: "35_44", label: "35 – 44" },
      { value: "45_plus", label: "45+" },
    ],
  },
  {
    key: "avatar_tone",
    title: "Pick the tone for your face map.",
    subtitle: "Only used to draw your avatar — you can change it later.",
    swatches: true,
    options: SKIN_TONES.map((t) => ({ value: t.key, label: t.label, color: t.color })),
  },
];

function sensitivityFrom(avoid: string[]): string {
  const n = avoid.filter((a) => a !== "none").length;
  return n >= 2 ? "high" : n === 1 ? "medium" : "low";
}

export default function Quiz() {
  const router = useRouter();
  const [i, setI] = useState(0);
  const [answers, setAnswers] = useState<Record<string, any>>({ concerns: [], concern_zones: [], avoid: [] });
  const [submitting, setSubmitting] = useState(false);
  const q = QUESTIONS[i];

  const pick = (val: string) => {
    if (q.multi) {
      const cur: string[] = answers[q.key] || [];
      let next = cur.includes(val) ? cur.filter((v) => v !== val) : [...cur, val];
      if (q.exclusive) next = val === q.exclusive ? (next.includes(val) ? [val] : []) : next.filter((v) => v !== q.exclusive);
      setAnswers({ ...answers, [q.key]: next });
    } else {
      setAnswers({ ...answers, [q.key]: val });
    }
  };

  const canNext = q.multi ? (answers[q.key] || []).length > 0 : !!answers[q.key];
  const isLast = i === QUESTIONS.length - 1;

  const submit = async () => {
    setSubmitting(true);
    try {
      const id = await getDeviceId();
      const avoid = (answers.avoid || []).filter((a: string) => a !== "none");
      await api("/quiz", {
        method: "POST",
        body: JSON.stringify({
          device_id: id,
          skin_type: answers.skin_type,
          concerns: answers.concerns || [],
          sensitivity: answers.skin_type === "sensitive" ? "high" : sensitivityFrom(avoid),
          age_range: answers.age_range,
          concern_zones: answers.concern_zones || [],
          avoid,
          climate: answers.climate,
          routine_depth: answers.routine_depth,
          avatar_tone: answers.avatar_tone,
        }),
      });
      router.replace("/(tabs)");
    } catch {
      setSubmitting(false);
    }
  };

  const selected = answers[q.key];
  const isSelected = (v: string) => (q.multi ? (selected || []).includes(v) : selected === v);

  return (
    <SafeAreaView style={styles.root} edges={["top", "bottom"]} testID="quiz-screen">
      <View style={styles.header}>
        <Pressable testID="quiz-close" onPress={() => router.back()} style={styles.close}>
          <Feather name="x" size={22} color={theme.color.onSurface} />
        </Pressable>
        <View style={styles.progressWrap}>
          {QUESTIONS.map((_, idx) => (
            <View key={idx} style={[styles.progressDot, idx <= i && styles.progressDotActive]} />
          ))}
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.body}>
        <Text style={styles.step} testID="quiz-step">QUESTION {i + 1} OF {QUESTIONS.length}</Text>
        <Text style={styles.title}>{q.title}</Text>
        {q.subtitle && <Text style={styles.subtitle}>{q.subtitle}</Text>}

        {q.swatches ? (
          <View style={styles.swatchGrid}>
            {q.options.map((opt, idx) => {
              const sel = isSelected(opt.value);
              return (
                <Pressable key={opt.value} testID={`quiz-opt-${idx}`} onPress={() => pick(opt.value)} style={styles.swatchItem}>
                  <View style={[styles.swatch, { backgroundColor: opt.color }, sel && styles.swatchSel]}>
                    {sel && <Feather name="check" size={20} color={theme.color.onSurfaceInverse} />}
                  </View>
                  <Text style={[styles.swatchLabel, sel && { color: theme.color.onSurface, fontWeight: "600" }]}>{opt.label}</Text>
                </Pressable>
              );
            })}
          </View>
        ) : (
          <View style={{ marginTop: theme.space.xl }}>
            {q.options.map((opt, idx) => {
              const sel = isSelected(opt.value);
              return (
                <Pressable
                  key={opt.value}
                  testID={`quiz-opt-${idx}`}
                  style={[styles.option, sel && styles.optionSel]}
                  onPress={() => pick(opt.value)}
                >
                  <Text style={[styles.optionTxt, sel && styles.optionTxtSel]}>{opt.label}</Text>
                  {sel && <Feather name="check" size={18} color={theme.color.brand} />}
                </Pressable>
              );
            })}
          </View>
        )}
      </ScrollView>

      <View style={styles.footer}>
        {i > 0 && (
          <Pressable testID="quiz-back" onPress={() => setI(i - 1)} style={styles.backBtn}>
            <Feather name="arrow-left" size={18} color={theme.color.onSurface} />
          </Pressable>
        )}
        <Pressable
          testID="quiz-next"
          onPress={isLast ? submit : () => setI(i + 1)}
          disabled={!canNext || submitting}
          style={[styles.nextBtn, (!canNext || submitting) && { opacity: 0.4 }]}
        >
          {submitting ? (
            <ActivityIndicator color={theme.color.onBrandPrimary} />
          ) : (
            <>
              <Text style={styles.nextTxt}>{isLast ? "Build my routine" : "Continue"}</Text>
              <Feather name="arrow-right" size={16} color={theme.color.onBrandPrimary} />
            </>
          )}
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surface },
  header: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: theme.space.lg,
    paddingTop: theme.space.sm,
    paddingBottom: theme.space.md,
    gap: theme.space.md,
  },
  close: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  progressWrap: { flex: 1, flexDirection: "row", gap: 4, alignItems: "center" },
  progressDot: { flex: 1, height: 3, borderRadius: 2, backgroundColor: theme.color.surfaceTertiary },
  progressDotActive: { backgroundColor: theme.color.surfaceInverse },
  body: { paddingHorizontal: theme.space.lg, paddingBottom: theme.space.xl, width: "100%", maxWidth: 640, alignSelf: "center" },
  step: { fontSize: 11, letterSpacing: 1.8, color: theme.color.muted, fontWeight: "600", marginBottom: theme.space.md },
  title: { ...typography.displayL, fontSize: 30, lineHeight: 36 },
  subtitle: { ...typography.body, marginTop: theme.space.sm },
  option: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    minHeight: 52,
    paddingVertical: theme.space.md,
    paddingHorizontal: theme.space.lg,
    borderWidth: 1,
    borderColor: theme.color.border,
    borderRadius: theme.radius.md,
    marginBottom: theme.space.sm,
  },
  optionSel: { borderColor: theme.color.brand, backgroundColor: theme.color.brandTertiary },
  optionTxt: { fontSize: 15, color: theme.color.onSurface, flex: 1 },
  optionTxtSel: { color: theme.color.onBrandTertiary, fontWeight: "600" },
  swatchGrid: { flexDirection: "row", flexWrap: "wrap", gap: theme.space.lg, marginTop: theme.space.xl, justifyContent: "center" },
  swatchItem: { alignItems: "center", width: 88, gap: theme.space.sm },
  swatch: { width: 64, height: 64, borderRadius: 32, alignItems: "center", justifyContent: "center", borderWidth: 3, borderColor: "transparent" },
  swatchSel: { borderColor: theme.color.surfaceInverse },
  swatchLabel: { fontSize: 13, color: theme.color.muted },
  footer: {
    flexDirection: "row",
    padding: theme.space.lg,
    gap: theme.space.md,
    borderTopWidth: 1,
    borderTopColor: theme.color.divider,
  },
  backBtn: {
    width: 52,
    height: 52,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.color.borderStrong,
    alignItems: "center",
    justifyContent: "center",
  },
  nextBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: theme.space.sm,
    backgroundColor: theme.color.surfaceInverse,
    borderRadius: theme.radius.pill,
    paddingVertical: 16,
  },
  nextTxt: { color: theme.color.onSurfaceInverse, fontWeight: "600", fontSize: 15 },
});
