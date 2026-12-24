export const lines = (text: string) =>
  text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

export const slug = (text: string) =>
  text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .slice(0, 60)
    .replace(/^-+|-+$/g, "") || "item";

/** Turn what people type as a contact into a label with the link it implies. */
export function parseContact(label: string): { label: string; url: string | null } {
  if (/^[^\s@/]+@[^\s@/]+\.[^\s@/]+$/.test(label)) return { label, url: `mailto:${label}` };
  if (/^https?:\/\/\S+$/i.test(label)) return { label: label.replace(/^https?:\/\//i, ""), url: label };
  if (/^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(label) && /[a-z]/i.test(label)) return { label, url: `https://${label}` };
  return { label, url: null };
}
