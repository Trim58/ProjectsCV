import Ionicons from "@expo/vector-icons/Ionicons";
import { Image } from "expo-image";
import { router } from "expo-router";
import { Alert, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";

import { useExpenses } from "@/context/expenses";
import { getApiBaseUrl } from "@/lib/api";
import { categoryMeta, formatMoney, monthKey, todayIso } from "@/lib/types";

export default function HomeScreen() {
  const { expenses, loading, refresh, syncAll } = useExpenses();
  const month = todayIso().slice(0, 7);
  const monthly = expenses.filter((item) => monthKey(item.date) === month);
  const total = monthly.reduce((sum, item) => sum + item.amount, 0);
  const unsynced = expenses.filter((item) => !item.synced).length;

  async function handleSync() {
    const result = await syncAll();
    Alert.alert(
      "Sync",
      result.failed
        ? `Uploaded ${result.ok}. ${result.failed} failed. Is the API running at ${getApiBaseUrl()}?`
        : `Uploaded ${result.ok} expense(s) to the dashboard.`,
    );
  }

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={refresh} tintColor="#2DD4BF" />}>
      <Text style={styles.kicker}>This month</Text>
      <Text style={styles.total}>{formatMoney(total)}</Text>
      <Text style={styles.meta}>
        {monthly.length} receipts · {unsynced} waiting to sync
      </Text>

      <View style={styles.actions}>
        <Pressable style={styles.primary} onPress={() => router.push("/scan")}>
          <Ionicons name="camera" color="#042F2E" size={18} />
          <Text style={styles.primaryText}>Scan receipt</Text>
        </Pressable>
        <Pressable style={styles.ghost} onPress={handleSync}>
          <Ionicons name="cloud-upload-outline" color="#2DD4BF" size={18} />
          <Text style={styles.ghostText}>Sync</Text>
        </Pressable>
      </View>

      {loading ? <Text style={styles.empty}>Loading…</Text> : null}
      {!loading && expenses.length === 0 ? (
        <Text style={styles.empty}>No expenses yet. Scan a receipt or add one manually.</Text>
      ) : null}

      {expenses.map((expense) => {
        const meta = categoryMeta(expense.category);
        return (
          <Pressable
            key={expense.id}
            style={styles.card}
            onPress={() => router.push(`/expense/${expense.id}`)}>
            {expense.receipt_uri ? (
              <Image source={{ uri: expense.receipt_uri }} style={styles.thumb} />
            ) : (
              <View style={[styles.thumb, { backgroundColor: "#1E293B", alignItems: "center", justifyContent: "center" }]}>
                <Text style={{ fontSize: 22 }}>{meta.emoji}</Text>
              </View>
            )}
            <View style={{ flex: 1 }}>
              <Text style={styles.merchant}>{expense.merchant}</Text>
              <Text style={styles.sub}>
                {meta.label} · {expense.date}
                {expense.synced ? "" : " · local"}
              </Text>
            </View>
            <Text style={styles.amount}>{formatMoney(expense.amount)}</Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0B1220" },
  content: { padding: 20, paddingBottom: 48, gap: 12 },
  kicker: { color: "#5EEAD4", fontSize: 13, fontWeight: "700", letterSpacing: 1, textTransform: "uppercase" },
  total: { color: "#F8FAFC", fontSize: 40, fontWeight: "800" },
  meta: { color: "#94A3B8", marginTop: -4 },
  actions: { flexDirection: "row", gap: 10, marginVertical: 8 },
  primary: {
    flex: 1,
    backgroundColor: "#2DD4BF",
    borderRadius: 14,
    paddingVertical: 14,
    flexDirection: "row",
    gap: 8,
    justifyContent: "center",
    alignItems: "center",
  },
  primaryText: { color: "#042F2E", fontWeight: "800" },
  ghost: {
    borderColor: "#1E293B",
    borderWidth: 1,
    borderRadius: 14,
    paddingHorizontal: 16,
    flexDirection: "row",
    gap: 8,
    alignItems: "center",
  },
  ghostText: { color: "#2DD4BF", fontWeight: "700" },
  empty: { color: "#94A3B8", paddingVertical: 24, textAlign: "center" },
  card: {
    backgroundColor: "#151D2E",
    borderRadius: 16,
    padding: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  thumb: { width: 48, height: 48, borderRadius: 10 },
  merchant: { color: "#F8FAFC", fontWeight: "700", fontSize: 16 },
  sub: { color: "#94A3B8", marginTop: 2, fontSize: 12 },
  amount: { color: "#F8FAFC", fontWeight: "800" },
});
