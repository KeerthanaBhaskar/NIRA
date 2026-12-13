import { View, Text, StyleSheet, Modal, Pressable } from "react-native";
import Feather from "@react-native-vector-icons/feather";
import { SafeAreaView } from "react-native-safe-area-context";

import { theme, typography } from "@/src/theme";
import CoachChat, { type ProductContext } from "@/src/components/CoachChat";

export default function AskNira({
  visible, onClose, productContext,
}: { visible: boolean; onClose: () => void; productContext?: ProductContext }) {
  return (
    <Modal visible={visible} animationType="slide" presentationStyle="pageSheet" onRequestClose={onClose}>
      <SafeAreaView style={styles.root} testID="ask-nira-sheet">
        <View style={styles.header}>
          <View style={{ flex: 1 }}>
            <Text style={styles.caption}>ASK NIRA</Text>
            <Text style={styles.title}>{productContext ? `About ${productContext.product_name}` : "Your calm skincare coach."}</Text>
          </View>
          <Pressable testID="ask-nira-close" onPress={onClose} style={styles.closeBtn}>
            <Feather name="x" size={20} color={theme.color.onSurface} />
          </Pressable>
        </View>
        {visible && <CoachChat productContext={productContext} />}
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.color.surfaceSecondary },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start", padding: theme.space.lg, borderBottomWidth: 1, borderBottomColor: theme.color.divider, backgroundColor: theme.color.surface },
  caption: { ...typography.caption },
  title: { ...typography.displayM, marginTop: 4 },
  closeBtn: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
});
