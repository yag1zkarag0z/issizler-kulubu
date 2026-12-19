import {
  createContext,
  useRef,
  useContext,
  useEffect,
  useState,
  ReactNode,
  FormEvent,
} from "react";
import {
  Coffee,
  Search,
  MessagesSquare,
  FileText,
  GraduationCap,
  Wallet,
  Building2,
  BriefcaseBusiness,
  Laptop,
  Globe2,
  CodeXml,
  HeartHandshake,
  CircleCheck,
  UserRound,
  X,
} from "lucide-react";

export const cats = [
  ["İşsizlik ve Gündelik Hayat", Coffee, "#ae673b"],
  ["İş Arama Süreci", Search, "#307ad8"],
  ["Mülakat Deneyimleri", MessagesSquare, "#8552d8"],
  ["CV Değerlendirme", FileText, "#2177cf"],
  ["Staj ve Yeni Mezunlar", GraduationCap, "#d98714"],
  ["Maaş ve Çalışma Koşulları", Wallet, "#168b65"],
  ["Şirket Deneyimleri", Building2, "#61708b"],
  ["İş ve Referans Fırsatları", BriefcaseBusiness, "#e66025"],
  ["Freelance İşler", Laptop, "#9557be"],
  ["Yurt Dışında Kariyer", Globe2, "#1894a9"],
  ["Birlikte Proje Geliştirme", CodeXml, "#5165c7"],
  ["Dertleşme", HeartHandshake, "#d54d7b"],
  ["İş Buldum", CircleCheck, "#148457"],
] as const;
export type User = {
  network?: boolean;
  muted?: boolean;
  days?: number | null;
  workingOnEntry?: boolean;
  employed?: boolean;
  start?: string | null;
  stage?: "" | "interview" | "freelance";
  graduate?: boolean;
  interviews?: number;
  badges?: string[];
  id: number;
  name: string;
  avatar: string;
  job: string;
  bio: string;
  sector: string;
  level: string;
  seeking: string;
  mod: boolean;
  role?: "member" | "moderator" | "admin" | "founder";
  followers?: number;
  following?: number;
};
export type PollResult = {
  deadline?: number;
  options: string[];
  counts: number[];
  choice: number | null;
};
export type BoardKind =
  "review" | "rejection" | "discussion" | "interview" | "confession";
export type Post = {
  edited?: number;
  deleted?: boolean;
  board?: { kind: BoardKind; rating?: number };
  id: number;
  created: number;
  user: User | null;
  mine: boolean;
  title: string;
  body: string;
  category: number;
  parent: number | null;
  root: number | null;
  count: number;
  score: number;
  vote: number;
  saved: boolean;
  poll?: PollResult;
};
export const roleLabels = {
  member: "Üye",
  moderator: "Moderatör",
  admin: "Admin",
  founder: "Kurucu",
};
export type Site = {
  announcement: string;
  maintenance: boolean;
  registrations: boolean;
  version: number;
};
export type Home = {
  site?: Site;
  operator?: string;
  contact?: string;
  backupDays?: number;
  welcome?: boolean;
  google?: boolean;
  turnstileKey?: string;
  emailAvailable?: boolean;
  privacyDetails?: string;
  localPassword?: boolean;
  me: User | null;
  following: number[];
  alerts: number;
  city: string;
  personal: boolean;
  demo: boolean;
  cognito: boolean;
  stats: number[];
  club?: {
    discussion: { text: string; period: number };
    interview: { text: string; period: number };
    rejection: { id: number; text: string } | null;
    jobs: number;
    average: number | null;
  };
  trends: [string, number][];
  poll: {
    question: string;
    options: string[];
    day: number;
    counts: number[];
    choice: number | null;
  };
};
export type Popup = {
  type: string;
  id?: number | string;
  user?: User;
  category?: number;
  post?: Post;
};
export type Feed = {
  board: "" | BoardKind;
  scope: string;
  category: number;
  sort: string;
  q: string;
  topic: string;
  city: string;
  period: number;
  author: number;
};
export const initial: Feed = {
  board: "",
  scope: "",
  category: -1,
  sort: "popular",
  q: "",
  topic: "",
  city: "",
  period: 0,
  author: 0,
};
export type Controls = {
  home: Home;
  open: (p: Popup | null) => void;
  go: (f?: Partial<Feed>) => void;
  secure: (fn: () => void) => void;
  refresh: () => void;
  patchPost: (id: number, patch: Partial<Post>) => void;
  updatePoll: (id: number, poll: PollResult) => void;
  toast: (s: string) => void;
  revision: number;
};
export const Context = createContext<Controls>(null!);
export const useClub = () => useContext(Context);
export async function api<T = unknown>(
  url: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const r = await fetch("/api/" + url, {
    method,
    headers: data instanceof File ? {} : { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const body = await r.json().catch(() => null);
  if (r.status === 403 && body?.appeal === true) {
    window.dispatchEvent(new Event("club-appeal"));
  }
  if (!r.ok)
    throw Error(
      typeof body?.detail === "string"
        ? body.detail
        : r.status === 422
          ? "Lütfen tüm alanları kontrol et."
          : "Bağlantı kurulamadı. Tekrar dene.",
    );
  return body;
}
export function useData<T>(url: string, version: number | string = 0) {
  const [value, set] = useState<T>();
  const { toast, open } = useClub();
  useEffect(() => {
    let active = true;
    if (url)
      api<T>(url)
        .then((v) => {
          if (active) set(v);
        })
        .catch((e) => {
          if (active) {
            toast(e.message);
            if (!value) open(null);
          }
        });
    return () => {
      active = false;
    };
  }, [url, version]);
  return value;
}
export function ago(time: number) {
  const mins = Math.max(0, Math.floor((Date.now() / 1000 - time) / 60));
  return mins === 0
    ? "az önce"
    : mins < 60
      ? mins + " dk önce"
      : mins < 1440
        ? Math.floor(mins / 60) + " sa önce"
        : Math.floor(mins / 1440) + " gün önce";
}
const tones = [
  "#6347ab",
  "#3e617b",
  "#416b60",
  "#916039",
  "#55556f",
  "#904f64",
  "#3a686e",
  "#694d79",
  "#49576d",
  "#855244",
  "#455f8e",
  "#5f6742",
];
export function Avatar({
  user,
  size = 36,
}: {
  user?: (Pick<User, "avatar"> & { name?: string }) | null;
  size?: number;
}) {
  const name = user?.name?.trim() ?? "";
  const initial =
    name && !/^uye_[0-9a-f]{10}$/.test(name)
      ? name
          .replace(/^[_\.]+/, "")
          .charAt(0)
          .toLocaleUpperCase("tr-TR")
      : "";
  const color = tones[Number(user?.avatar) - 1] ?? tones[0];
  return (
    <span
      aria-hidden="true"
      className="avatar monogram"
      style={{
        width: size,
        height: size,
        fontSize: Math.round(size * 0.39),
        backgroundColor: user ? color : "var(--soft)",
        color: user ? "white" : "var(--muted)",
      }}
    >
      {initial || <UserRound size={Math.round(size * 0.52)} />}
    </span>
  );
}
export function Modal({
  title,
  children,
  wide = false,
}: {
  title: string;
  children: ReactNode;
  wide?: boolean;
}) {
  const { open } = useClub();
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = panel.current!;
    const previous = document.activeElement as HTMLElement | null;
    if (!el.contains(previous))
      el.querySelector<HTMLElement>("button")?.focus({ preventScroll: true });
    const trap = (event: KeyboardEvent) => {
      if (event.key !== "Tab" || document.querySelector("dialog[open]")) return;
      const items = Array.from(
        el.querySelectorAll<HTMLElement>(
          "button,a[href],textarea,input,select,[tabindex]",
        ),
      ).filter(
        (x) =>
          x.tabIndex >= 0 &&
          !x.matches(":disabled") &&
          x.getClientRects().length,
      );
      if (!items.length) return;
      const first = items[0],
        last = items[items.length - 1];
      if (
        !el.contains(document.activeElement) ||
        (event.shiftKey
          ? document.activeElement === first
          : document.activeElement === last)
      ) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    };
    document.addEventListener("keydown", trap);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", trap);
      if (previous?.isConnected && !el.contains(previous))
        previous.focus({ preventScroll: true });
      document.body.style.overflow = "";
    };
  }, []);
  return (
    <div
      className="shade"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) open(null);
      }}
    >
      <section
        ref={panel}
        className={"modal " + (wide ? "wide" : "")}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <header>
          <h2>{title}</h2>
          <button
            className="icon"
            aria-label="Kapat"
            onClick={() => open(null)}
          >
            <X />
          </button>
        </header>
        {children}
      </section>
    </div>
  );
}
export function Form({
  submit,
  children,
  button,
}: {
  submit: (d: Record<string, string>) => Promise<unknown>;
  children: ReactNode;
  button: string;
}) {
  const [busy, set] = useState(false),
    [error, err] = useState("");
  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    set(true);
    err("");
    const f = e.currentTarget;
    try {
      await submit(
        Object.fromEntries(new FormData(f)) as Record<string, string>,
      );
      f.reset();
    } catch (e) {
      err((e as Error).message);
    } finally {
      set(false);
    }
  }
  return (
    <form onSubmit={send} className="stack">
      {children}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button disabled={busy} className="primary">
        {busy ? "Bekle…" : button}
      </button>
    </form>
  );
}
export function Category({ id }: { id: number }) {
  const [name, Icon, color] = cats[id],
    { go } = useClub();
  return (
    <button
      className="badge"
      style={{ "--tag": color } as React.CSSProperties}
      onClick={() => go({ category: id })}
    >
      <Icon size={14} />
      {name}
    </button>
  );
}
