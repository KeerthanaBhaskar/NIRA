import { useState } from "react";
import { View, Text, StyleSheet, Modal, Pressable, TextInput, ScrollView, ActivityIndicator, KeyboardAvoidingView, Platform } from "react-native";
import Feather from "@react-native-vector-icons/feather";
import { SafeAreaView } from "react-native-safe-area-context";

import { theme, typography } from "@/src/theme";
import { api, getDeviceId } from "@/src/api";

type Msg = { role: "user" | "nira"; text: string; follow_ups?: string[] };

export default function AskNira({
  visible, onClose, productContext,
}: { visible: boolean; onClose: () => void; productContext?: { product_name: string; brand: string; key_ingredients?: string[] } }) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [loading, setLoading] = useState(false);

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
      setMessages((m) => [...m, { role: "nira", text: "I couldn't reach the coach just now. Try again in a moment." }]);
    }
    setLoading(false);
  };

  const starters = productContext
    ? ["Is this safe for my skin?", "What should I pair this with?", "Any morning or night preference?"]
    : ["Can I mix retinol with BHA?", "Routine for travel to a dry city?", "Why is my skin suddenly oily?"];

  return (
    <Modal visible={visible} animationType="slide" presentationStyle="pageSheet" onRequestClose={onClose}>
      <SafeAreaView style={styles.root} testID="ask-nira-sheet">
        <View style={styles.header}>
          <View>
            <Text style={styles.caption}>ASK NIRA</Text>
            <Text style={styles.title}>Your calm skincare coach.</Text>
          </View>
          <Pressable testID="ask-nira-close" onPress={onClose} style={styles.closeBtn}>
            <Feather name="x" size={20} color={theme.color.onSurface} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.body}>
          {messages.length === 0 && (
            <Text style={styles.hello}>
              Ask me anything about your routine, ingredients, or how your skin&apos;s behaving today.
            </Text>
          )}
          {messages.map((m, i) => (
            <View key={i} style={m.role === "user" ? styles.userBubble : styles.niraBubble} testID={`msg-${i}`}>
              <Text style={m.role === "user" ? styles.userTxt : styles.niraTxt}>{m.text}</Text>
              {m.follow_ups && m.follow_ups.length > 0 && (
                <View style={styles.chipWrap}>
                  {m.follow_ups.map((f, idx) => (
                    <Pressable key={idx} testID={`followup-${i}-${idx}`} onPress={() => send(f)} style={styles.followChip}>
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
                  <Text style={styles.starterTxt}>{s}</Text>
                </Pressable>
              ))}
            </View>
          )}
        </ScrollView>

        <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined}>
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
            />
            <Pressable testID="ask-nira-send" onPress={() => send()} style={styles.sendBtn} disabled={loading || !input.trim()}>
              <Feather name="arrow-up" size={18} color={theme.color.onSurfaceInverse} />
            </Pressable>
          </View>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surfaceSecondary },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start", padding: theme.space.lg, borderBottomWidth: 1, borderBottomColor: theme.color.divider, backgroundColor: theme.color.surface },
  caption: { ...typography.caption },
  title: { ...typography.displayM, marginTop: 4 },
  closeBtn: { width: 36, height: 36, alignItems: "center", justifyContent: "center" },
  body: { padding: theme.space.lg, gap: theme.space.md },
  hello: { ...typography.bodyLg, color: theme.color.onSurfaceSecondary, fontStyle: "italic" },
  userBubble: { alignSelf: "flex-end", maxWidth: "80%", backgroundColor: theme.color.surfaceInverse, padding: theme.space.md, borderRadius: theme.radius.lg },
  userTxt: { color: theme.color.onSurfaceInverse, fontSize: 14, lineHeight: 20 },
  niraBubble: { alignSelf: "flex-start", maxWidth: "90%", backgroundColor: theme.color.surface, padding: theme.space.md, borderRadius: theme.radius.lg, borderWidth: 1, borderColor: theme.color.border },
  niraTxt: { color: theme.color.onSurface, fontSize: 14, lineHeight: 22 },
  chipWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: theme.space.sm },
  followChip: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: theme.radius.pill, backgroundColor: theme.color.brandTertiary },
  followTxt: { fontSize: 11, color: theme.color.onBrandTertiary, fontWeight: "600" },
  starterWrap: { marginTop: theme.space.lg, gap: theme.space.sm },
  starter: { padding: theme.space.md, borderRadius: theme.radius.md, borderWidth: 1, borderColor: theme.color.borderStrong, backgroundColor: theme.color.surface },
  starterTxt: { fontSize: 13, color: theme.color.onSurface },
  inputRow: { flexDirection: "row", padding: theme.space.md, gap: theme.space.sm, borderTopWidth: 1, borderTopColor: theme.color.divider, backgroundColor: theme.color.surface, alignItems: "center" },
  input: { flex: 1, paddingHorizontal: theme.space.md, paddingVertical: 12, borderWidth: 1, borderColor: theme.color.border, borderRadius: theme.radius.pill, fontSize: 14, color: theme.color.onSurface, backgroundColor: theme.color.surface },
  sendBtn: { width: 42, height: 42, borderRadius: 21, backgroundColor: theme.color.surfaceInverse, alignItems: "center", justifyContent: "center" },
});
