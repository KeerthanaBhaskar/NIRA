import { useRef, useState } from "react";
import { View, Text, StyleSheet, Pressable, TextInput, ScrollView, ActivityIndicator, KeyboardAvoidingView, Platform } from "react-native";
import Feather from "@react-native-vector-icons/feather";

import { theme } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";

type Msg = { role: "user" | "nira"; text: string; follow_ups?: string[] };
export type ProductContext = { product_name: string; brand: string; key_ingredients?: string[] };

const GENERAL_STARTERS = [
  "Can I mix retinol with BHA?",
  "What should I change for humid weather?",
  "Why is my T-zone oily but cheeks dry?",
  "Is my routine too long?",
];
const PRODUCT_STARTERS = ["Is this safe for my skin?", "What should I pair this with?", "Morning or night?"];

/** The conversation itself — shared by the full-screen Ask NIRA tab and the
 *  floating sheet used on other screens. */
export default function CoachChat({ productContext, keyboardOffset = 0 }: { productContext?: ProductContext; keyboardOffset?: number }) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<any>(null);

  const send = async (text?: string) => {
    const q = (text ?? input).trim();
    if (!q || loading) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setLoading(true);
    try {
      const id = await getDeviceId();
      const r = await api<{ answer: string; follow_ups: string[] }>("/coach/ask", {
        method: "POST",
        body: JSON.stringify({ device_id: id, question: q, context: productContext }),
      });
      setMessages((m) => [...m, { role: "nira", text: r.answer, follow_ups: r.follow_ups }]);
    } catch (e: any) {
      const limited = /429|breather/.test(String(e?.message || ""));
      setMessages((m) => [...m, {
        role: "nira",
        text: limited ? "You've asked a lot this hour — give me a short breather and try again soon." : "I couldn't reach the coach just now. Try again in a moment.",
      }]);
    }
    setLoading(false);
  };

  const starters = productContext ? PRODUCT_STARTERS : GENERAL_STARTERS;

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={keyboardOffset}>
      <ScrollView
        ref={scrollRef}
        contentContainerStyle={styles.body}
        keyboardShouldPersistTaps="handled"
        onContentSizeChange={() => scrollRef.current?.scrollToEnd({ animated: true })}
      >
        {messages.length === 0 && (
          <Text style={styles.hello}>
            Ask me anything about your routine, ingredients, or how your skin&apos;s behaving today. I already know your skin profile.
          </Text>
        )}
        {messages.map((m, i) => (
          <View key={i} style={m.role === "user" ? styles.userBubble : styles.niraBubble} testID={`msg-${i}`}>
            <Text style={m.role === "user" ? styles.userTxt : styles.niraTxt}>{m.text}</Text>
            {m.follow_ups && m.follow_ups.length > 0 && (
              <View style={styles.chipWrap}>
                {m.follow_ups.map((f, idx) => (
                  <Pressable key={idx} testID={`followup-${i}-${idx}`} onPress={() => send(f)} style={styles.followChip} hitSlop={6}>
                    <Text style={styles.followTxt}>{f}</Text>
                  </Pressable>
                ))}
              </View>
            )}
          </View>
        ))}
        {loading && <ActivityIndicator color={theme.color.brand} style={{ marginTop: theme.space.md }} />}
        {messages.length === 0 && (
          <View style={styles.starterWrap}>
            {starters.map((s, i) => (
              <Pressable key={i} testID={`starter-${i}`} onPress={() => send(s)} style={styles.starter}>
                <Feather name="message-circle" size={14} color={theme.color.brand} />
                <Text style={styles.starterTxt}>{s}</Text>
              </Pressable>
            ))}
          </View>
        )}
      </ScrollView>

      <View style={styles.inputRow}>
        <TextInput
          testID="ask-nira-input"
          style={styles.input}
          placeholder="Ask NIRA…"
          placeholderTextColor={theme.color.muted}
          value={input}
          onChangeText={setInput}
          onSubmitEditing={() => send()}
          returnKeyType="send"
          editable={!loading}
          maxLength={600}
        />
        <Pressable
          testID="ask-nira-send"
          onPress={() => send()}
          style={[styles.sendBtn, (loading || !input.trim()) && { opacity: 0.4 }]}
          disabled={loading || !input.trim()}
        >
          <Feather name="arrow-up" size={18} color={theme.color.onSurfaceInverse} />
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  body: { padding: theme.space.lg, gap: theme.space.md, width: "100%", maxWidth: 720, alignSelf: "center" },
  hello: { fontSize: 16, lineHeight: 24, color: theme.color.onSurfaceSecondary, fontStyle: "italic" },
  userBubble: { alignSelf: "flex-end", maxWidth: "80%", backgroundColor: theme.color.surfaceInverse, padding: theme.space.md, borderRadius: theme.radius.lg },
  userTxt: { color: theme.color.onSurfaceInverse, fontSize: 14, lineHeight: 20 },
  niraBubble: { alignSelf: "flex-start", maxWidth: "90%", backgroundColor: theme.color.surface, padding: theme.space.md, borderRadius: theme.radius.lg, borderWidth: 1, borderColor: theme.color.border },
  niraTxt: { color: theme.color.onSurface, fontSize: 14, lineHeight: 22 },
  chipWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: theme.space.sm },
  followChip: { paddingHorizontal: 12, minHeight: 32, justifyContent: "center", borderRadius: theme.radius.pill, backgroundColor: theme.color.brandTertiary },
  followTxt: { fontSize: 12, color: theme.color.onBrandTertiary, fontWeight: "600" },
  starterWrap: { marginTop: theme.space.lg, gap: theme.space.sm },
  starter: { flexDirection: "row", alignItems: "center", gap: theme.space.sm, minHeight: 48, paddingHorizontal: theme.space.md, borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.borderStrong, backgroundColor: theme.color.surface },
  starterTxt: { fontSize: 14, color: theme.color.onSurface, flex: 1 },
  inputRow: { flexDirection: "row", padding: theme.space.md, gap: theme.space.sm, borderTopWidth: 1, borderTopColor: theme.color.divider, backgroundColor: theme.color.surface, alignItems: "center" },
  input: { flex: 1, paddingHorizontal: theme.space.md, minHeight: 44, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.pill, fontSize: 15, color: theme.color.onSurface, backgroundColor: theme.color.surface },
  sendBtn: { width: 44, height: 44, borderRadius: 22, backgroundColor: theme.color.surfaceInverse, alignItems: "center", justifyContent: "center" },
});
