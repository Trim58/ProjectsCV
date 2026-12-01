import { Image } from "expo-image";
import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { Alert, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useSQLiteContext } from "expo-sqlite";

import { useExpenses } from "@/context/expenses";
import { getExpense } from "@/lib/db";
import { CATEGORIES, formatMoney } from "@/lib/types";

export default function ExpenseDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const db = useSQLiteContext();
  const { save, remove } = useExpenses();
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [category, setCategory] = useState("other");
  const [date, setDate] = useState("");
  const [note, setNote] = useState("");
  const [receiptUri, setReceiptUri] = useState<string | null>(null);
  const [ocrText, setOcrText] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    getExpense(db, id).then((row) => {
      if (!row) return;
      setMerchant(row.merchant);
      setAmount(String(row.amount));
      setCategory(row.category);
      setDate(row.date);
      setNote(row.note);
      setReceiptUri(row.receipt_uri);
      setOcrText(row.ocr_text);
    });
  }, [db, id]);

  async function onSave() {
    const parsed = Number.parseFloat(amount);
    if (!id || Number.isNaN(parsed)) return;
    await save({ merchant, amount: parsed, category, date, note, receipt_uri: receiptUri, ocr_text: ocrText }, id);
    router.back();
  }

  function onDelete() {
    Alert.alert("Delete expense?", merchant, [
      { text: "Cancel", style: "cancel" },
      {
        text: "Delete",
        style: "destructive",
        onPress: async () => {
          if (id) await remove(id);
          router.back();
        },
      },
    ]);
  }

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      {receiptUri ? <Image source={{ uri: receiptUri }} style={styles.preview} /> : null}
      <Text style={styles.hero}>{merchant || "Expense"}</Text>
      <Text style={styles.sub}>{amount ? formatMoney(Number.parseFloat(amount) || 0) : ""}</Text>

      <TextInput value={merchant} onChangeText={setMerchant} style={styles.input} />
      <TextInput value={amount} onChangeText={setAmount} keyboardType="decimal-pad" style={styles.input} />
      <View style={styles.chips}>
        {CATEGORIES.map((item) => (
          <Pressable
            key={item.id}
            onPress={() => setCategory(item.id)}
            style={[styles.chip, item.id === category && { backgroundColor: item.color }]}>
            <Text style={[styles.chipText, item.id === category && { color: "#042F2E" }]}>{item.label}</Text>
          </Pressable>
        ))}
      </View>
      <TextInput value={date} onChangeText={setDate} style={styles.input} />
      <TextInput value={note} onChangeText={setNote} style={styles.input} placeholder="Note" placeholderTextColor="#64748B" />
      {ocrText ? <Text style={styles.ocr}>{ocrText}</Text> : null}

      <Pressable style={styles.save} onPress={onSave}>
        <Text style={styles.saveText}>Save changes</Text>
      </Pressable>
      <Pressable style={styles.delete} onPress={onDelete}>
        <Text style={styles.deleteText}>Delete</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0B1220" },
  content: { padding: 20, gap: 10, paddingBottom: 48 },
  preview: { width: "100%", height: 180, borderRadius: 16, backgroundColor: "#151D2E" },
  hero: { color: "#F8FAFC", fontSize: 24, fontWeight: "800" },
  sub: { color: "#2DD4BF", fontSize: 18, fontWeight: "700", marginTop: -6 },
  input: {
    backgroundColor: "#151D2E",
    color: "#F8FAFC",
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderWidth: 1,
    borderColor: "#1E293B",
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    backgroundColor: "#151D2E",
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderWidth: 1,
    borderColor: "#1E293B",
  },
  chipText: { color: "#E2E8F0", fontWeight: "700", fontSize: 12 },
  ocr: { color: "#64748B", fontSize: 12, lineHeight: 18 },
  save: { backgroundColor: "#2DD4BF", borderRadius: 14, paddingVertical: 16, alignItems: "center", marginTop: 8 },
  saveText: { color: "#042F2E", fontWeight: "800" },
  delete: { paddingVertical: 14, alignItems: "center" },
  deleteText: { color: "#F87171", fontWeight: "700" },
});
