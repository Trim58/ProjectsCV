import * as FileSystem from "expo-file-system/legacy";

import { createId } from "@/lib/types";

export async function persistReceipt(uri: string) {
  const directory = `${FileSystem.documentDirectory}receipts`;
  const info = await FileSystem.getInfoAsync(directory);
  if (!info.exists) {
    await FileSystem.makeDirectoryAsync(directory, { intermediates: true });
  }
  const destination = `${directory}/${createId()}.jpg`;
  await FileSystem.copyAsync({ from: uri, to: destination });
  return destination;
}
