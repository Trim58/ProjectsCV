import { Image } from "expo-image";
import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { useExpenses } from "@/context/expenses";
import { CATEGORIES, todayIso } from "@/lib/types";

export default function AddScreen() {
  const params = useLocalSearchParams<{
    merchant?: string;
    amount?: string;
    category?: string;
    date?: string;
    receiptUri?: string;
    ocrText?: string;
  }>();
  const { save } = useExpenses();

  const [merchant, setMerchant] = useState(params.merchant ?? "");
  const [amount, setAmount] = useState(params.amount ?? "");
  const [category, setCategory] = useState(params.category ?? "other");
  const [date, setDate] = useState(params.date ?? todayIso());
  const [note, setNote] = useState("");
  const receiptUri = typeof params.receiptUri === "string" ? params.receiptUri : undefined;

  useEffect(() => {
    if (params.merchant) setMerchant(params.merchant);
    if (params.amount) setAmount(params.amount);
    if (params.category) setCategory(params.category);
    if (params.date) setDate(params.date);
  }, [params.merchant, params.amount, params.category, params.date]);

  const parsedAmount = useMemo(() => Number.parseFloat(amount), [amount]);

  async function onSave() {
    if (!merchant.trim() || Number.isNaN(parsedAmount) || parsedAmount <= 0) {
      Alert.alert("Check the form", "Merchant and a positive amount are required.");
      return;
    }
    await save({
      merchant,
      amount: parsedAmount,
      category,
      date,
      note,
      receipt_uri: receiptUri ?? null,
      ocr_text: params.ocrText ?? null,
    });
    router.replace("/");
  }

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
        {receiptUri ? <Image source={{ uri: receiptUri }} style={styles.preview} /> : null}

        <Text style={styles.label}>Merchant</Text>
        <TextInput
          value={merchant}
          onChangeText={setMerchant}
          placeholder="Store or restaurant"
          placeholderTextColor="#64748B"
          style={styles.input}
        />

        <Text style={styles.label}>Amount (USD)</Text>
        <TextInput
          value={amount}
          onChangeText={setAmount}
          keyboardType="decimal-pad"
          placeholder="0.00"
          placeholderTextColor="#64748B"
          style={styles.input}
        />

        <Text style={styles.label}>Category</Text>
        <View style={styles.chips}>
          {CATEGORIES.map((item) => {
            const selected = item.id === category;
            return (
              <Pressable
                key={item.id}
                onPress={() => setCategory(item.id)}
                style={[styles.chip, selected && { backgroundColor: item.color }]}>
                <Text style={[styles.chipText, selected && { color: "#042F2E" }]}>
                  {item.emoji} {item.label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        <Text style={styles.label}>Date (YYYY-MM-DD)</Text>
        <TextInput value={date} onChangeText={setDate} placeholder={todayIso()} placeholderTextColor="#64748B" style={styles.input} />

        <Text style={styles.label}>Note</Text>
        <TextInput
          value={note}
          onChangeText={setNote}
          placeholder="Optional"
          placeholderTextColor="#64748B"
          style={[styles.input, { minHeight: 80, textAlignVertical: "top" }]}
          multiline
        />

        <Pressable style={styles.save} onPress={onSave}>
          <Text style={styles.saveText}>Save expense</Text>
        </Pressable>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0B1220" },
  content: { padding: 20, gap: 10, paddingBottom: 48 },
  preview: { width: "100%", height: 180, borderRadius: 16, backgroundColor: "#151D2E" },
  label: { color: "#94A3B8", fontWeight: "700", marginTop: 8 },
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
  save: {
    marginTop: 16,
    backgroundColor: "#2DD4BF",
    borderRadius: 14,
    paddingVertical: 16,
    alignItems: "center",
  },
  saveText: { color: "#042F2E", fontWeight: "800", fontSize: 16 },
});
