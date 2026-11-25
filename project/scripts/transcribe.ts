#!/usr/bin/env npx tsx
/**
 * Transcribe audio using Whisper.cpp with word-level timestamps.
 * Usage: npx tsx scripts/transcribe.ts [audio-path]
 * Default audio: public/assets/audio.wav
 * Output: public/captions.json
 */
import path from "path";
import {writeFileSync, existsSync} from "fs";

const inputPath = process.argv[2] || path.join("public", "assets", "audio.wav");
// Whisper install lives inside the project by default. Set WHISPER_PATH env var
// to point at a shared install (e.g. if you have multiple Remotion projects).
const whisperPath = process.env.WHISPER_PATH || path.join(process.cwd(), "whisper.cpp");
// Model defaults to medium.en (1.5GB, ~97% accuracy). Override with WHISPER_MODEL env var.
const whisperModel = (process.env.WHISPER_MODEL || "medium.en") as "small.en" | "medium.en";
const outputPath = path.join("public", "captions.json");

if (!existsSync(inputPath)) {
  console.error(`Audio file not found: ${inputPath}`);
  console.error("Run extract-audio.ts first.");
  process.exit(1);
}

async function main() {
  const {
    installWhisperCpp,
    downloadWhisperModel,
    transcribe,
    toCaptions,
  } = await import("@remotion/install-whisper-cpp");

  // Step 1: Install Whisper.cpp
  console.log("Installing Whisper.cpp (first time only)...");
  const {alreadyExisted} = await installWhisperCpp({
    to: whisperPath,
    version: "1.5.5",
  });
  console.log(alreadyExisted ? "Whisper.cpp already installed" : "Whisper.cpp installed");

  // Step 2: Download model
  console.log("Downloading model (medium.en)...");
  await downloadWhisperModel({
    model: whisperModel,
    folder: whisperPath,
  });
  console.log("Model ready");

  // Step 3: Transcribe
  console.log(`Transcribing: ${inputPath}`);
  const whisperOutput = await transcribe({
    model: whisperModel,
    whisperPath,
    whisperCppVersion: "1.5.5",
    inputPath,
    tokenLevelTimestamps: true,
  });

  // Step 4: Convert to captions
  const {captions} = toCaptions({whisperCppOutput: whisperOutput});

  writeFileSync(outputPath, JSON.stringify(captions, null, 2));
  console.log(`\nCaptions saved to ${outputPath}`);
  console.log(`  ${captions.length} caption segments`);
  if (captions.length > 0) {
    console.log(`  First: "${captions[0].text.trim()}" (${captions[0].startMs}ms)`);
    const last = captions[captions.length - 1];
    console.log(`  Last: "${last.text.trim()}" (${last.endMs}ms)`);
  }
}

main().catch((err) => {
  console.error("Transcription failed:", err.message);
  process.exit(1);
});
