import { ImageManipulator, SaveFormat } from "expo-image-manipulator";

import { storage } from "./storage";

export type ShrunkPhoto = { base64: string; width: number; height: number };

/** Resize a captured photo so it is quick to upload and small enough to keep on the phone. */
export async function shrinkPhoto(uri: string, width = 720): Promise<ShrunkPhoto> {
  const ref = await ImageManipulator.manipulate(uri).resize({ width }).renderAsync();
  const out = await ref.saveAsync({ compress: 0.6, format: SaveFormat.JPEG, base64: true });
  if (!out.base64) throw new Error("Couldn't process the photo");
  return { base64: out.base64, width: out.width, height: out.height };
}

// The scanned face photo never leaves this phone after analysis — it lives only here.
const FACE_KEY = "nira_face_photo";

export async function saveFacePhoto(p: ShrunkPhoto) {
  await storage.setItem(FACE_KEY, JSON.stringify(p));
}

export async function loadFacePhoto(): Promise<ShrunkPhoto | null> {
  const raw = await storage.getItem(FACE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as ShrunkPhoto;
  } catch {
    return null;
  }
}

export async function clearFacePhoto() {
  await storage.removeItem(FACE_KEY);
}
