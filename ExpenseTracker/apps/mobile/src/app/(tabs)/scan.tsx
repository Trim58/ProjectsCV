import { CameraView, useCameraPermissions } from "expo-camera";
import * as ImagePicker from "expo-image-picker";
import { router } from "expo-router";
import { useRef, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { analyzeReceipt } from "@/lib/api";
import { persistReceipt } from "@/lib/receipts";
import { todayIso } from "@/lib/types";

export default function ScanScreen() {
  const cameraRef = useRef<CameraView>(null);
  const [permission, requestPermission] = useCameraPermissions();
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("Point the camera at a receipt");

  async function handleImage(uri: string) {
    setBusy(true);
    setStatus("Saving locally…");
    try {
      const localUri = await persistReceipt(uri);
      setStatus("Reading receipt (needs the API on your computer)…");
      try {
        const result = await analyzeReceipt(localUri);
        router.push({
          pathname: "/add",
          params: {
            merchant: result.suggested.merchant,
            amount: result.suggested.amount != null ? String(result.suggested.amount) : "",
            category: result.suggested.category,
            date: result.suggested.date,
            receiptUri: localUri,
            ocrText: result.ocr.full_text,
          },
        });
      } catch {
        router.push({
          pathname: "/add",
          params: {
            merchant: "",
            amount: "",
            category: "other",
            date: todayIso(),
            receiptUri: localUri,
            ocrText: "",
          },
        });
      }
    } finally {
      setBusy(false);
      setStatus("Point the camera at a receipt");
    }
  }

  async function takePhoto() {
    const photo = await cameraRef.current?.takePictureAsync({ quality: 0.7 });
    if (photo?.uri) await handleImage(photo.uri);
  }

  async function pickFromLibrary() {
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      quality: 0.7,
    });
    if (!result.canceled && result.assets[0]) {
      await handleImage(result.assets[0].uri);
    }
  }

  if (!permission) {
    return <View style={styles.screen} />;
  }

  if (!permission.granted) {
    return (
      <View style={styles.centered}>
        <Text style={styles.title}>Camera access</Text>
        <Text style={styles.body}>The scanner needs the camera to photograph receipts. You can also pick a photo.</Text>
        <Pressable style={styles.primary} onPress={requestPermission}>
          <Text style={styles.primaryText}>Allow camera</Text>
        </Pressable>
        <Pressable style={styles.ghost} onPress={pickFromLibrary}>
          <Text style={styles.ghostText}>Choose from gallery</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <View style={styles.screen}>
      <CameraView ref={cameraRef} style={styles.camera} facing="back" />
      <View style={styles.overlay}>
        <Text style={styles.status}>{status}</Text>
        <View style={styles.row}>
          <Pressable style={styles.ghost} onPress={pickFromLibrary} disabled={busy}>
            <Text style={styles.ghostText}>Gallery</Text>
          </Pressable>
          <Pressable style={styles.shutter} onPress={takePhoto} disabled={busy}>
            {busy ? <ActivityIndicator color="#042F2E" /> : <View style={styles.shutterInner} />}
          </Pressable>
          <View style={{ width: 88 }} />
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#000" },
  camera: { flex: 1 },
  overlay: {
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    padding: 24,
    gap: 16,
    backgroundColor: "rgba(11,18,32,0.72)",
  },
  status: { color: "#E2E8F0", textAlign: "center" },
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  shutter: {
    width: 74,
    height: 74,
    borderRadius: 37,
    backgroundColor: "#2DD4BF",
    alignItems: "center",
    justifyContent: "center",
  },
  shutterInner: { width: 28, height: 28, borderRadius: 8, backgroundColor: "#042F2E" },
  centered: {
    flex: 1,
    backgroundColor: "#0B1220",
    padding: 24,
    justifyContent: "center",
    gap: 12,
  },
  title: { color: "#F8FAFC", fontSize: 24, fontWeight: "800" },
  body: { color: "#94A3B8", lineHeight: 22 },
  primary: {
    backgroundColor: "#2DD4BF",
    borderRadius: 14,
    paddingVertical: 14,
    alignItems: "center",
  },
  primaryText: { color: "#042F2E", fontWeight: "800" },
  ghost: {
    borderColor: "#334155",
    borderWidth: 1,
    borderRadius: 14,
    paddingVertical: 12,
    paddingHorizontal: 16,
    alignItems: "center",
  },
  ghostText: { color: "#E2E8F0", fontWeight: "700" },
});
