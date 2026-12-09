// NFR-001: the built app fetches nothing from the internet. Every asset is bundled (fonts, icons,
// the CBD logo under public/), so the only absolute URL the app may name is on this machine.
import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, it } from "vitest";

const root = process.cwd();
const sources = [
  resolve(root, "index.html"),
  ...readdirSync(resolve(root, "src"), { recursive: true, encoding: "utf-8" })
    .filter((f) => /\.(tsx?|css|json|html)$/.test(f) && !/(__tests__|[\\/]test[\\/]|^test[\\/])/.test(f))
    .map((f) => join(root, "src", f)),
];

describe("offline at runtime", () => {
  it("NFR-001: the app names no URL outside this machine, so nothing is loaded from the internet", () => {
    const urls = sources.flatMap((file) =>
      [...readFileSync(file, "utf-8").matchAll(/https?:\/\/[^\s"'`)<>]+/g)].map((m) => `${file.slice(root.length + 1)}: ${m[0]}`),
    );
    expect(sources.length).toBeGreaterThan(20);
    expect(urls.filter((u) => !/: https?:\/\/(localhost|127\.0\.0\.1)[:/]/.test(u))).toEqual([]);
  });
});
