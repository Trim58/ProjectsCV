import { Stack } from "expo-router";
import { SQLiteProvider } from "expo-sqlite";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { Suspense, useEffect } from "react";
import { ActivityIndicator, View } from "react-native";

import { ExpensesProvider } from "@/context/expenses";
import { migrateDb } from "@/lib/db";

SplashScreen.preventAutoHideAsync();

function Loading() {
  return (
    <View style={{ flex: 1, backgroundColor: "#0B1220", alignItems: "center", justifyContent: "center" }}>
      <ActivityIndicator color="#2DD4BF" />
    </View>
  );
}

export default function RootLayout() {
  useEffect(() => {
    SplashScreen.hideAsync();
  }, []);

  return (
    <Suspense fallback={<Loading />}>
      <SQLiteProvider databaseName="expenses.db" onInit={migrateDb} useSuspense>
        <ExpensesProvider>
          <StatusBar style="light" />
          <Stack
            screenOptions={{
              headerStyle: { backgroundColor: "#0B1220" },
              headerTintColor: "#F8FAFC",
              headerTitleStyle: { fontWeight: "700" },
              contentStyle: { backgroundColor: "#0B1220" },
            }}>
            <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
            <Stack.Screen name="expense/[id]" options={{ title: "Expense" }} />
          </Stack>
        </ExpensesProvider>
      </SQLiteProvider>
    </Suspense>
  );
}
