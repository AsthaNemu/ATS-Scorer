// Per-browser preferences. The backend stores no profile, so they live here.
const read = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const write = (key, value) => { try { localStorage.setItem(key, value); } catch { /* storage blocked */ } };

export const getTheme = () => read("ats.theme") || "light";
export function setTheme(theme) {
  write("ats.theme", theme);
  document.documentElement.dataset.theme = theme;
}

/** "jordan.sample@x.com" -> "Jordan Sample", until the user sets a name. */
function nameFromEmail(email) {
  return email.split("@")[0].split(/[._\-+\d]+/).filter(Boolean)
    .map((w) => w[0].toUpperCase() + w.slice(1)).join(" ") || email;
}
export const getName = (email) => read(`ats.name.${email}`) || nameFromEmail(email);
export const setName = (email, name) => write(`ats.name.${email}`, name.trim());

export const getSeen = (email) => read(`ats.seen.${email}`) || "";
export const setSeen = (email, date) => write(`ats.seen.${email}`, date);
