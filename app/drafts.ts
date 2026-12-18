import { useRef, useState } from "react";
import { useClub, User } from "./shared";

const prefix = "club:draft:";
type Draft = {
  title: string;
  body: string;
  category?: number;
  anon: boolean;
  rating: number;
  options: string[];
  duration: number;
};
const blank: Draft = {
  title: "",
  body: "",
  anon: false,
  rating: 0,
  options: [],
  duration: 24,
};

export function clearDrafts() {
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith(prefix)) sessionStorage.removeItem(key);
    }
  } catch {
    /* Storage may be disabled. */
  }
}

// Only guest quick posts can be composed before authentication.
export function claimGuestDrafts(me: User) {
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (!key.startsWith(prefix + "guest:quick:")) continue;
      const destination =
        prefix + me.id + "-" + me.name + key.slice(prefix.length + 5);
      if (!sessionStorage.getItem(destination))
        sessionStorage.setItem(destination, sessionStorage.getItem(key)!);
      sessionStorage.removeItem(key);
    }
  } catch {}
}

function load(key: string): Draft {
  try {
    const raw = sessionStorage.getItem(key);
    if (raw) return { ...blank, ...JSON.parse(raw) };
  } catch {}
  return blank;
}

// Only the current tab keeps draft text. The editor is keyed by account and destination.
export function useDraft(destination: string) {
  const {
    home: { me },
  } = useClub();
  const key =
    prefix + (me ? me.id + "-" + me.name : "guest") + ":" + destination;
  const [value, set] = useState(() => load(key));
  const current = useRef(value);
  function patch(change: Partial<Draft>) {
    const next = { ...current.current, ...change };
    current.current = next;
    set(next);
    try {
      if (
        next.body ||
        next.title ||
        next.options.length ||
        next.rating ||
        next.anon ||
        next.category != null
      )
        sessionStorage.setItem(key, JSON.stringify(next));
      else sessionStorage.removeItem(key);
    } catch {}
  }
  return {
    value,
    patch,
    discard: () => patch({ ...blank, category: undefined }),
    setOptions: (options: string[]) => patch({ options }),
    setDuration: (duration: number) => patch({ duration }),
  };
}
