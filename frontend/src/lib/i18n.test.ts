import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

import { translate, translateServer } from "./i18n";
import { it as italian, serverIt } from "./it";

const placeholders = (text: string) => [...text.matchAll(/\{\w+\}/g)].map((m) => m[0]).sort();

describe("translations", () => {
  it("fill in values in both languages", () => {
    expect(translate("en", "Page {n}", { n: 2 })).toBe("Page 2");
    expect(translate("it", "Page {n}", { n: 2 })).toBe("Pagina 2");
  });

  it("keep every placeholder of the interface text", () => {
    for (const [english, text] of Object.entries(italian)) expect(placeholders(text)).toEqual(placeholders(english));
    for (const [english, text] of Object.entries(serverIt)) {
      expect(placeholders(english)).toEqual(expect.arrayContaining(placeholders(text)));
    }
  });

  it("translate backend messages, alone, nested or joined", () => {
    const say = (message: string) => translateServer("it", message);
    expect(say("Confirm some facts first")).toBe("Prima conferma qualche fatto");
    expect(say("Fix this first: 2 pages (limit 1): drop some facts; x is not in the archive")).toBe(
      "Prima sistema questo: 2 pagine (limite 1): togli qualche fatto; x non è nell'archivio",
    );
    expect(say("Something new")).toBe("Something new");
    expect(translateServer("en", "Confirm some facts first")).toBe("Confirm some facts first");
  });

  it("match messages the backend still sends", () => {
    const folder = `${process.cwd()}/../backend/src/bulletproof/`;
    const source = readdirSync(folder)
      .filter((name) => name.endsWith(".py"))
      .map((name) => readFileSync(folder + name, "utf8"))
      .join("\n")
      .replace(/"\s*\n\s*f?"/g, ""); // Python joins adjacent strings
    const missing = Object.keys(serverIt)
      .flatMap((message) => message.split(/\{\w+\}/))
      .filter((part) => part.trim().length > 2 && !source.includes(part));
    expect(missing).toEqual([]);
  });
});
