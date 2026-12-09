// Checks for the Arabic interface (AS-7.1, AS-7.2).

/** Words that stay as they are in Arabic: the MOCK marker the spec names, and the currency code. */
const KEPT = /\b(MOCK|AED)\b/g;

/** Interface text still in English: Latin words in a text node or label that isn't marked as
 *  English data (`dir="ltr"`, `lang="en"`, `translate="no"`). `data` lists seeded values
 *  (names, codes) that a translated sentence may quote. */
export function untranslated(root: ParentNode, data: string[] = []): string[] {
  const found: string[] = [];
  const skip = (el: Element | null) => !!el?.closest('[dir="ltr"], [lang="en"], [translate="no"], script, style');
  const check = (text: string) => {
    let rest = text;
    for (const value of data) rest = rest.split(value).join(" ");
    rest = rest.replace(KEPT, " ");
    if (/[A-Za-z]{2,}/.test(rest)) found.push(text.trim());
  };
  const walker = document.createTreeWalker(root as Node, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (node.textContent?.trim() && !skip(node.parentElement)) check(node.textContent);
  }
  for (const el of Array.from((root as Element).querySelectorAll?.("[aria-label], [title], [placeholder]") ?? [])) {
    if (skip(el)) continue;
    for (const attr of ["aria-label", "title", "placeholder"]) {
      const value = el.getAttribute(attr);
      if (value) check(value);
    }
  }
  return found;
}

/** The direction an element is laid out in, from its nearest `dir`. */
export const directionOf = (el: Element) => el.closest("[dir]")?.getAttribute("dir");
