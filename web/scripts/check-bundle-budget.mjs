import { gzipSync } from "node:zlib";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const manifestPath = resolve("dist/.vite/manifest.json");
const manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
const entries = Object.entries(manifest).filter(([, chunk]) => chunk.isEntry);

if (entries.length !== 1) {
  throw new Error(`Expected one Vite entry point, found ${entries.length}.`);
}

if (!Object.values(manifest).some((chunk) => chunk.isDynamicEntry)) {
  throw new Error("No lazy-loaded chunks found in the Vite build manifest.");
}

const initialAssets = new Set();
const visited = new Set();

function collectInitialAssets(key) {
  if (visited.has(key)) {
    return;
  }
  visited.add(key);

  const chunk = manifest[key];
  if (!chunk) {
    throw new Error(`Missing Vite manifest entry for ${key}.`);
  }

  if (/\.(?:js|css)$/.test(chunk.file)) {
    initialAssets.add(chunk.file);
  }
  for (const cssFile of chunk.css ?? []) {
    initialAssets.add(cssFile);
  }
  for (const importedKey of chunk.imports ?? []) {
    collectInitialAssets(importedKey);
  }
}

collectInitialAssets(entries[0][0]);

const totalGzipBytes = [...initialAssets].reduce((total, asset) => {
  const assetPath = resolve("dist", asset);
  const gzipBytes = gzipSync(readFileSync(assetPath)).byteLength;
  return total + gzipBytes;
}, 0);
const budgetBytes = 250 * 1024;

if (totalGzipBytes > budgetBytes) {
  throw new Error(
    `Initial JS/CSS bundle is ${(totalGzipBytes / 1024).toFixed(1)} KiB gzip; ` +
      `budget is ${(budgetBytes / 1024).toFixed(0)} KiB.`,
  );
}

console.log(
  `Initial JS/CSS bundle: ${(totalGzipBytes / 1024).toFixed(1)} KiB gzip ` +
    `(budget: ${(budgetBytes / 1024).toFixed(0)} KiB).`,
);
