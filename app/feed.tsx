"use client";
import { useEffect, useRef, useState } from "react";
import {
  House,
  MailOpen,
  Building2,
  LockKeyhole,
  CalendarDays,
  Compass,
  Bookmark,
  Sun,
  Moon,
  Search,
  SquarePen,
  Hash,
  EyeOff,
  Menu,
  X,
  ChevronDown,
  ChevronRight,
  Bell,
  SlidersHorizontal,
  ChartNoAxesColumn,
  LogOut,
  Shield,
  Megaphone,
  UserRound,
  ArrowLeft,
  ArrowUp,
} from "lucide-react";
import {
  api,
  initial,
  cats,
  Context,
  useClub,
  Avatar,
  Home,
  Post,
  Feed,
  Popup,
  User,
} from "./shared";
import { Card, Overlays, PollEditor } from "./forum";
import { Trends } from "./trends";
import { Pulse, DailyLink, Suggestions, EmptyFeed } from "./daily";
import { useDraft, clearDrafts, claimGuestDrafts } from "./drafts";
import { BoardHeader, boards, boardAction } from "./club";
import { Welcome } from "./member";
import { Tools } from "./tools";

function Left({
  feed,
  drawer,
  close,
}: {
  feed: Feed;
  drawer: boolean;
  close: () => void;
}) {
  const { home, open, go, secure } = useClub();
  const links = [
    ["Ana Sayfa", House, ""],
    ["Keşfet", Compass, "explore"],
    ["Ret maili duvarı", MailOpen, "rejection"],
    ["Şirket yorumları", Building2, "review"],
    ["Bildirimler", Bell, "notes"],

    ["Kaydedilenler", Bookmark, "saved"],

    ["Profilim", UserRound, "user"],
  ] as const;
  return (
    <>
      {drawer && <div className="veil" onClick={close} />}
      <aside className={"left " + (drawer ? "shown" : "")}>
        <div className="mobileTitle">
          <Brand />
          <button onClick={close} aria-label="Menüyü kapat">
            <X />
          </button>
        </div>
        <nav>
          {!home.me && (
            <button
              className="drawerLogin"
              onClick={() => open({ type: "login" })}
            >
              <UserRound size={24} />
              Giriş Yap
            </button>
          )}
          {links.map(([name, Icon, key]) => (
            <button
              key={name}
              className={
                (
                  feed.board
                    ? feed.board === key
                    : feed.scope === key && feed.category === -1 && !feed.q
                )
                  ? "selected"
                  : ""
              }
              onClick={() => {
                if (key === "rejection" || key === "review") {
                  go({ board: key, sort: "new" });
                  return;
                }
                const action = () =>
                  key === "" || key === "saved"
                    ? go({ scope: key })
                    : open({
                        type: key,
                        id: key === "user" ? home.me?.id : undefined,
                      });
                if (key === "" || key === "explore") action();
                else secure(action);
              }}
            >
              <Icon size={24} />
              {key === "notes" && home.alerts > 0 && <i>{home.alerts}</i>}
              {name}
            </button>
          ))}
        </nav>
        <button
          className="primary longpost"
          aria-label="Gönderi Oluştur"
          onClick={() =>
            secure(() =>
              open({
                type: feed.board || "create",
                category: Math.max(0, feed.category),
              }),
            )
          }
        >
          <SquarePen size={20} />
          {feed.board ? boardAction[feed.board] : "Gönderi yaz"}
        </button>
        {home.me && (
          <button
            className="quickCareer"
            data-found={!!home.me.employed && !home.me.workingOnEntry}
            onClick={() => open({ type: "user", id: home.me!.id })}
          >
            <CalendarDays size={18} />
            {home.me.employed
              ? home.me.workingOnEntry
                ? "Çalışıyorum"
                : "İş buldum"
              : home.me.days != null
                ? home.me.days + " gündür iş arıyorum"
                : "İşsizlik sayacı"}
          </button>
        )}
        <div className="divider" />
        <button className="muted" onClick={() => open({ type: "about" })}>
          Kurallar ve gizlilik
        </button>
        {home.demo && <small>Yerel önizleme · Örnek içerik</small>}
      </aside>
    </>
  );
}
function Brand() {
  const { go } = useClub();
  return (
    <button className="brand" onClick={() => go()}>
      <img src="/icon.png" width="40" height="40" alt="" />
      İşsizler Kulübü
    </button>
  );
}
function Header({ feed, showDrawer }: { feed: Feed; showDrawer: () => void }) {
  const { home, go, open, refresh, toast } = useClub();
  const { me } = home;
  const [drop, setDrop] = useState(false),
    [dark, toggle] = useState(false),
    [q, setQ] = useState(feed.q),
    [searching, search] = useState(false);
  const field = useRef<HTMLInputElement>(null);
  useEffect(() => setQ(feed.q), [feed.q]);
  useEffect(() => {
    toggle(document.documentElement.dataset.theme === "dark");
    function shortcut(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setDrop(false);
        search(false);
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        search(true);
        setTimeout(() => field.current?.focus(), 10);
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  return (
    <header className="top">
      <div className="layout">
        <div className="flex items-center gap-2">
          <button
            className="icon hamburger"
            aria-label="Menü"
            onClick={showDrawer}
          >
            <Menu />
          </button>
          <Brand />
        </div>
        <form
          className={"searchbox " + (searching ? "searching" : "")}
          onSubmit={(e) => {
            e.preventDefault();
            go({ q: q.trim() });
            search(false);
            field.current?.blur();
          }}
        >
          <button aria-label="Ara">
            <Search size={20} />
          </button>
          <input
            ref={field}
            aria-label="Toplulukta ara"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Gönderi veya kullanıcı ara"
          />
          {q || searching ? (
            <button
              type="button"
              aria-label="Aramayı temizle"
              onClick={() => {
                setQ("");
                search(false);
                if (feed.q) go();
              }}
            >
              <X size={18} />
            </button>
          ) : (
            <kbd>Ctrl K</kbd>
          )}
        </form>
        <div className="actions">
          <button
            className="icon mobileSearch"
            aria-label="Ara"
            onClick={() => {
              search(true);
              setTimeout(() => field.current?.focus(), 10);
            }}
          >
            <Search />
          </button>
          <button
            className="icon theme"
            aria-label={dark ? "Açık tema" : "Koyu tema"}
            onClick={() => {
              document.documentElement.dataset.theme = localStorage.theme = dark
                ? "light"
                : "dark";
              toggle(!dark);
            }}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
          <i className="sep" />
          {me ? (
            <>
              <button
                className="flex items-center gap-1"
                aria-label="Hesabım"
                onClick={() => setDrop(!drop)}
              >
                <Avatar user={me} />
                <ChevronDown size={16} />
              </button>
              {drop && (
                <>
                  <div className="catch" onClick={() => setDrop(false)} />
                  <div className="dropdown" onClick={() => setDrop(false)}>
                    <button onClick={() => open({ type: "user", id: me.id })}>
                      <UserRound />
                      {me.name}
                    </button>
                    <button onClick={() => open({ type: "security" })}>
                      <LockKeyhole />
                      Güvenlik ve gizlilik
                    </button>
                    {me.mod && (
                      <button onClick={() => open({ type: "reports" })}>
                        <Shield />
                        Yönetici paneli
                      </button>
                    )}
                    <button
                      onClick={async () => {
                        const r = await api<{ redirect: string | null }>(
                          "logout",
                          "POST",
                        );
                        clearDrafts();
                        if (r.redirect) location.assign(r.redirect);
                        else {
                          go();
                          refresh();
                          toast("Çıkış yaptın.");
                        }
                      }}
                    >
                      <LogOut />
                      Çıkış yap
                    </button>
                  </div>
                </>
              )}
            </>
          ) : (
            <>
              <button className="login" onClick={() => open({ type: "login" })}>
                Giriş Yap
              </button>
              {home.site?.registrations !== false && (
                <button
                  className="primary register"
                  onClick={() => open({ type: "register" })}
                >
                  Üye Ol
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </header>
  );
}
function Right() {
  const { home, refresh, secure, toast } = useClub();
  const { poll } = home;
  const sum = poll.counts.reduce((a, b) => a + b, 0);
  return (
    <aside className="right">
      <Trends />
      <Pulse />
      <section className="panel poll">
        <h2>Günün anketi</h2>
        <h3>{poll.question}</h3>
        {poll.options.map((option, i) => {
          const percent = Math.round((poll.counts[i] * 100) / (sum || 1));
          return (
            <button
              key={option}
              disabled={poll.choice !== null}
              className={poll.choice === i ? "voted" : ""}
              onClick={() =>
                secure(async () => {
                  try {
                    await api(
                      "poll?day_id=" + poll.day + "&choice=" + i,
                      "POST",
                    );
                    refresh();
                  } catch (e) {
                    toast((e as Error).message);
                  }
                })
              }
            >
              {poll.choice === null ? (
                <i />
              ) : (
                <span style={{ width: percent + "%" }} />
              )}
              {option}
              {poll.choice !== null && <b>%{percent}</b>}
            </button>
          );
        })}
        <small>{sum} oy · Anonim</small>
      </section>
    </aside>
  );
}

function Composer({ category }: { category: number }) {
  const { home, refresh, go, secure, toast } = useClub();
  const { value, patch, setOptions, setDuration, discard } = useDraft(
    "quick:" + category,
  );
  const { body: draft, anon, options, duration } = value;
  const setDraft = (body: string) => patch({ body });
  const [picker, show] = useState(""),
    [sending, setSending] = useState(false);
  const field = useRef<HTMLTextAreaElement>(null);
  const resize = () => {
    const el = field.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = el.scrollHeight + "px";
    }
  };
  useEffect(resize, [draft]);
  const add = (text: string) => {
    const box = field.current!;
    const start = box.selectionStart;
    const next = draft.slice(0, start) + text + draft.slice(box.selectionEnd);
    if (next.length > 8000) return;
    setDraft(next);
    show("");
    requestAnimationFrame(() => {
      box.focus();
      box.setSelectionRange(start + text.length, start + text.length);
    });
  };
  const send = () =>
    secure(async () => {
      if (draft.trim().length < 2) {
        field.current?.focus();
        toast("En az iki karakter yaz.");
        return;
      }
      if (options.some((o) => !o.trim())) {
        toast("Tüm anket seçeneklerini doldur.");
        return;
      }
      if (sending) return;
      setSending(true);
      try {
        await api("posts", "POST", {
          body: draft,
          duration: options.length ? duration : undefined,
          poll: options.length ? options : undefined,
          anon,
          category: Math.max(0, category),
        });
        discard();
        show("");
        go({ sort: "new" });
        refresh();
        toast("Gönderin paylaşıldı.");
      } catch (e) {
        toast((e as Error).message);
      } finally {
        setSending(false);
      }
    });
  return (
    <section className="composer">
      <Avatar user={anon ? null : home.me} size={40} />
      <div className="writing">
        <textarea
          ref={field}
          value={draft}
          placeholder={
            category === 12
              ? "İşe alım sürecini anlat…"
              : "Ne paylaşmak istersin?"
          }
          aria-label="Kısa gönderi"
          rows={1}
          maxLength={8000}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === "Enter") send();
          }}
        />
        {!!options.length && (
          <PollEditor
            duration={duration}
            setDuration={setDuration}
            options={options}
            change={setOptions}
          />
        )}
        {anon && (
          <small className="anonHint">
            Adın diğer üyelere görünmez. Gönderi, moderasyon için hesabınla
            ilişkilendirilir.
          </small>
        )}
        <div className="writeTools">
          <button
            className="icon"
            aria-label="Etiket ekle"
            title="Etiket ekle"
            aria-expanded={picker === "tag"}
            onClick={() => show(picker ? "" : "tag")}
          >
            <Hash />
          </button>
          <button
            className="icon"
            aria-expanded={!!options.length}
            aria-label={options.length ? "Anketi kapat" : "Anket ekle"}
            title={options.length ? "Anketi kapat" : "Anket ekle"}
            onClick={() => {
              show("");
              setOptions(options.length ? [] : ["", ""]);
            }}
          >
            <ChartNoAxesColumn />
          </button>
          <button
            className="incognito"
            aria-pressed={anon}
            onClick={() => patch({ anon: !anon })}
            title="Takma adını gizle"
          >
            <EyeOff size={19} />
            Anonim
          </button>
          <button
            aria-label="Paylaş"
            className="primary"
            onClick={send}
            disabled={sending}
          >
            Paylaş
          </button>
        </div>
        {(draft || options.length > 0) && (
          <button className="draftClear" onClick={discard} disabled={sending}>
            Taslağı sil
          </button>
        )}
        {picker && (
          <div className="picklist">
            {[
              "#İşsizlikGünlüğü",
              "#İşArıyorum",
              "#Mülakat",
              "#YeniMezun",
              "#İşBuldum",
            ].map((t) => (
              <button
                key={t}
                onClick={() =>
                  add((draft && !/\s$/.test(draft) ? " " : "") + t + " ")
                }
              >
                {t}
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
const empty: Home = {
  me: null,
  demo: false,
  cognito: false,
  stats: [],
  trends: [],
  alerts: 0,
  city: "",
  personal: true,
  following: [],
  poll: { question: "", options: [], counts: [], choice: null, day: 0 },
};
type FeedPageData = {
  posts: Post[];
  users: User[];
  more: boolean;
  latest: number;
};

export default function FeedPage() {
  const [members, setMembers] = useState<User[]>([]);
  const [home, setHome] = useState(empty),
    [feed, setFeed] = useState(initial),
    [posts, setPosts] = useState<Post[]>([]),
    [revision, update] = useState(0),
    [popup, modal] = useState<Popup | null>(null),
    [drawer, setDrawer] = useState(false),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(true),
    [more, setMore] = useState(false),
    [filters, filter] = useState(false),
    [failed, fail] = useState(false);
  const [loading, setLoading] = useState<"older" | "newer" | null>(null);
  const [fresh, setFresh] = useState(false);
  const page = useRef<{
    through: number;
    latest: number;
    offset: number;
    watch: boolean;
  } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  function toast(s: string) {
    setNotice(s);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setNotice(""), 3400);
  }
  function refresh() {
    update((x) => x + 1);
  }
  function secure(fn: () => void) {
    if (home.me) fn();
    else open({ type: "login" });
  }
  function open(p: Popup | null) {
    setDrawer(false);
    modal(p);
    const path = p?.type === "thread" ? "/?gonderi=" + p.id : "/";
    if (location.search || p?.type === "thread" || p?.type === "about")
      history.replaceState(null, "", p?.type === "about" ? "/?kurallar" : path);
  }
  function go(f: Partial<Feed> = {}) {
    open(null);
    setFeed({ ...initial, ...f });
    filter(false);
    window.scrollTo(0, 0);
  }
  useEffect(() => {
    const id = Number(new URLSearchParams(location.search).get("gonderi"));
    if (id) modal({ type: "thread", id });
    else if (new URLSearchParams(location.search).has("kurallar"))
      modal({ type: "about" });
    const appeal = () => open({ type: "appeal" });
    if (new URLSearchParams(location.search).has("itiraz")) appeal();
    window.addEventListener("club-appeal", appeal);
    const loginError = new URLSearchParams(location.search).get("login");
    if (loginError) {
      toast(
        loginError === "closed"
          ? "Yeni üyelikler geçici olarak kapalı."
          : loginError === "existing"
            ? "Bu e-posta kayıtlı. Mevcut giriş yöntemini kullan."
            : "Google girişi tamamlanamadı.",
      );
      history.replaceState(null, "", "/");
    }
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") open(null);
    };
    window.addEventListener("keydown", esc);
    return () => {
      window.removeEventListener("keydown", esc);
      window.removeEventListener("club-appeal", appeal);
    };
  }, []);
  useEffect(() => {
    let active = true;
    const localDay = () => Math.floor((Date.now() / 1000 + 10800) / 86400);
    let signedIn = false;
    let loadedDay: number | undefined;
    const load = () =>
      api<Home>(
        "home?" +
          new URLSearchParams({
            city: localStorage.getItem("clubCity") || "",
            personal: localStorage.getItem("clubPersonal") || "true",
          }),
      )
        .then((h) => {
          if (active) {
            signedIn = !!h.me;
            loadedDay = signedIn ? h.poll.day : localDay();
            if (h.me) claimGuestDrafts(h.me);
            setHome(h);
          }
        })
        .catch(() => {
          if (active) fail(true);
        });
    load();
    const pulse = async () => {
      if (document.hidden || !active || loadedDay === undefined) return;
      if (!signedIn && loadedDay !== localDay()) return refresh();
      try {
        const current = page.current;
        const after = current?.watch ? current.latest : undefined;
        const info = await api<{
          uid: number | null;
          alerts: number;
          day: number;
          fresh: boolean;
        }>(after === undefined ? "pulse" : "pulse?after=" + after);
        if (
          active &&
          current &&
          page.current === current &&
          current.latest === after
        )
          setFresh(info.fresh);
        if (
          active &&
          signedIn &&
          loadedDay !== undefined &&
          loadedDay !== info.day
        ) {
          refresh();
          return;
        }
        if (active)
          setHome((h) => {
            if ((h.me?.id ?? null) !== info.uid) {
              location.reload();
              return h;
            }
            return info.alerts === h.alerts ? h : { ...h, alerts: info.alerts };
          });
      } catch {}
    };
    const idleAfter = 5 * 60000;
    let lastActivity = Date.now();
    const resume = () => {
      if (document.hidden) return;
      const idle = Date.now() - lastActivity >= idleAfter;
      lastActivity = Date.now();
      if (idle && signedIn) void pulse();
    };
    const id = setInterval(() => {
      if (document.hidden || loadedDay === undefined) return;
      if (!signedIn) {
        if (loadedDay !== localDay()) refresh();
      } else if (Date.now() - lastActivity < idleAfter) void pulse();
    }, 60000);
    const events = ["pointerdown", "keydown", "scroll"];
    for (const event of events)
      window.addEventListener(event, resume, { passive: true });
    document.addEventListener("visibilitychange", pulse);
    return () => {
      active = false;
      clearInterval(id);
      for (const event of events) window.removeEventListener(event, resume);
      document.removeEventListener("visibilitychange", pulse);
    };
  }, [revision]);
  const url =
    "posts?" +
    new URLSearchParams(
      Object.entries({
        ...feed,
        sort:
          home.me &&
          feed.sort === "popular" &&
          !feed.scope &&
          !feed.board &&
          !feed.q &&
          feed.category === -1
            ? "personal"
            : feed.sort,
      }).map(([k, v]) => [k, String(v)]),
    );
  useEffect(() => {
    let active = true;
    setBusy(true);
    fail(false);
    setFresh(false);
    setLoading(null);
    api<FeedPageData>(url)
      .then((v) => {
        if (active) {
          page.current = {
            through: v.latest,
            latest: v.latest,
            offset: v.posts.length,
            watch:
              !feed.scope &&
              !feed.q &&
              !feed.topic &&
              !feed.board &&
              !feed.author &&
              !feed.period &&
              feed.category === -1,
          };
          setPosts(v.posts);
          setMore(v.more);
          setMembers(v.users);
        }
      })
      .catch(() => {
        if (active) fail(true);
      })
      .finally(() => {
        if (active) setBusy(false);
      });
    return () => {
      active = false;
      page.current = null;
    };
  }, [url, revision]);
  async function loadPage(direction: "older" | "newer") {
    const current = page.current;
    if (!current || loading || busy) return;
    const newer = direction === "newer";
    const params = newer
      ? "&after=" + current.latest
      : "&offset=" +
        (feed.scope === "saved" ? posts.length : current.offset) +
        (feed.scope === "saved" ? "" : "&through=" + current.through);
    setLoading(direction);
    try {
      const data = await api<Pick<FeedPageData, "posts" | "more">>(
        url + params,
      );
      if (page.current !== current) return;
      if (newer) {
        current.latest = data.posts[0]?.id ?? current.latest;
        setFresh(data.more);
        if (!data.posts.length) toast("Yeni gönderi yok.");
      } else {
        current.offset += data.posts.length;
        setMore(data.more);
      }
      setPosts((prev) => {
        const seen = new Set(prev.map((post) => post.id));
        const items = data.posts.filter((post) => !seen.has(post.id));
        return newer ? [...items, ...prev] : [...prev, ...items];
      });
    } catch {
      if (page.current === current)
        toast("Gönderiler yüklenemedi. Tekrar dene.");
    } finally {
      if (page.current === current) setLoading(null);
    }
  }
  const tabs = [
    [
      "popular",
      feed.sort === "rising"
        ? "Yükselen"
        : feed.category >= 0 || feed.scope === "saved" || feed.q
          ? "Popüler"
          : home.me
            ? "Sana Özel"
            : "İşsizlik Günlüğü",
    ],
    ["new", "En Yeni"],
    ["following", "Takip Ettiklerim"],
  ] as const;
  const heading = feed.board
    ? boards[feed.board]
    : feed.q
      ? "“" + feed.q + "”"
      : feed.scope === "saved"
        ? "Kaydedilenler"
        : feed.category >= 0
          ? feed.category === 12
            ? "İş bulanlar"
            : cats[feed.category][0]
          : "Topluluk Akışı";
  return (
    <Context.Provider
      value={{
        home,
        open,
        go,
        secure,
        refresh,
        toast,
        revision,
        patchPost: (id, patch) =>
          setPosts((prev) =>
            feed.scope === "saved" && patch.saved === false
              ? prev.filter((p) => p.id !== id)
              : prev.map((p) => (p.id === id ? { ...p, ...patch } : p)),
          ),
        updatePoll: (id, poll) =>
          setPosts((prev) =>
            prev.map((p) => (p.id === id ? { ...p, poll } : p)),
          ),
      }}
    >
      {home.me && home.welcome && !popup && !home.site?.maintenance && (
        <Welcome
          finish={() => {
            setHome((h) => ({ ...h, welcome: false }));
            refresh();
          }}
        />
      )}
      <Header feed={feed} showDrawer={() => setDrawer(true)} />
      <div className="layout main">
        <Left feed={feed} drawer={drawer} close={() => setDrawer(false)} />
        <main>
          {home.site?.maintenance && (
            <div className="clubNotice" role="status">
              <Shield size={18} />
              <div>
                <strong>Bakım sürüyor</strong>
                <p>
                  Akışı okuyabilirsin. Yeni üyelik ve paylaşım geçici olarak
                  kapalı.
                </p>
              </div>
            </div>
          )}
          {home.site?.announcement && (
            <aside className="clubNotice">
              <Megaphone size={18} />
              <div>
                <strong>Kulüp duyurusu</strong>
                <p>{home.site.announcement}</p>
              </div>
            </aside>
          )}
          {heading !== "Topluluk Akışı" && (
            <div className="heading">
              <h1>
                <button aria-label="Ana sayfaya dön" onClick={() => go()}>
                  <ArrowLeft />
                </button>
                {heading}
              </h1>
            </div>
          )}
          {feed.board ? (
            <BoardHeader
              key={feed.board}
              board={feed.board}
              query={feed.q}
              search={(q) => setFeed({ ...feed, q })}
            />
          ) : (
            <div className="tabs">
              {tabs.map(([value, label]) =>
                value === "following" && feed.scope === "saved" ? null : (
                  <button
                    key={value}
                    className={
                      (
                        feed.scope === "following"
                          ? value === "following"
                          : feed.sort === value ||
                            (value === "popular" && feed.sort === "rising")
                      )
                        ? "active"
                        : ""
                    }
                    onClick={() => {
                      const change = () =>
                        setFeed({
                          ...feed,
                          scope:
                            value === "following"
                              ? "following"
                              : feed.scope === "saved"
                                ? "saved"
                                : "",
                          sort: value === "following" ? "new" : value,
                        });
                      if (value === "following") secure(change);
                      else change();
                    }}
                  >
                    {label}
                  </button>
                ),
              )}
              <button
                className={filters || feed.period ? "on" : "filter"}
                aria-label="Filtreler"
                onClick={() => filter(!filters)}
              >
                <SlidersHorizontal size={18} />
              </button>
            </div>
          )}
          {filters && !feed.board && (
            <div className="filterbar">
              {feed.scope !== "following" && (
                <select
                  aria-label="Sıralama"
                  value={feed.sort}
                  onChange={(e) => setFeed({ ...feed, sort: e.target.value })}
                >
                  <option value="popular">Popüler</option>
                  <option value="new">En yeni</option>
                  <option value="rising">Yükselen</option>
                </select>
              )}
              <select
                aria-label="Kategori filtresi"
                value={feed.category}
                onChange={(e) =>
                  setFeed({ ...feed, category: +e.target.value })
                }
              >
                <option value="-1">Tüm kategoriler</option>
                {cats.map(([c], i) => (
                  <option value={i} key={c}>
                    {c}
                  </option>
                ))}
              </select>
              <select
                aria-label="Zaman filtresi"
                value={feed.period}
                onChange={(e) => setFeed({ ...feed, period: +e.target.value })}
              >
                <option value={0}>Tüm zamanlar</option>
                <option value={1}>Bugün</option>
                <option value={7}>Son 7 gün</option>
                <option value={30}>Son 30 gün</option>
              </select>
            </div>
          )}
          {(!home.site?.maintenance || home.me?.mod) &&
            !feed.board &&
            !feed.q &&
            feed.scope !== "saved" &&
            home.club && (
              <Composer
                key={[
                  home.me?.id,
                  home.me?.name,
                  home.club ? "loaded" : "loading",
                  feed.category,
                ].join(":")}
                category={feed.category}
              />
            )}
          {!feed.q && !feed.scope && !feed.board && feed.category === -1 && (
            <>
              <DailyLink />
              {home.me && !home.welcome && !home.following.length && (
                <Suggestions key={home.me.id} id={home.me.id} />
              )}
            </>
          )}
          {feed.q && members?.length > 0 && (
            <section className="panel mb-4 px-5">
              <h3 className="mt-4">Üyeler</h3>
              {members.map((u) => (
                <button
                  className="row"
                  key={u.id}
                  onClick={() => open({ type: "user", id: u.id })}
                >
                  <Avatar user={u} />
                  <span>
                    {u.name}
                    <small>{u.job}</small>
                  </span>
                  <ChevronRight size={16} />
                </button>
              ))}
            </section>
          )}
          {!failed && !busy && feed.scope !== "saved" && (
            <button
              className={fresh ? "feedPage fresh" : "feedPage"}
              onClick={() => loadPage("newer")}
              disabled={!!loading}
              aria-live="polite"
            >
              <ArrowUp size={16} />
              {loading === "newer"
                ? "Kontrol ediliyor…"
                : fresh
                  ? "Yeni gönderiler var · Göster"
                  : "Yeni gönderileri göster"}
            </button>
          )}
          {failed ? (
            <div className="panel empty">
              Akış yüklenemedi.
              <button className="secondary" onClick={refresh}>
                Yeniden dene
              </button>
            </div>
          ) : !posts.length ? (
            <div className="panel empty">
              {busy ? "Akış yükleniyor…" : <EmptyFeed feed={feed} />}
            </div>
          ) : (
            posts.map((p) => <Card key={p.id} p={p} />)
          )}
          {more && !busy && !failed && (
            <button
              className="feedPage"
              onClick={() => loadPage("older")}
              disabled={!!loading}
            >
              <ChevronDown size={17} />
              {loading === "older"
                ? "Yükleniyor…"
                : "Daha fazla gönderi göster"}
            </button>
          )}
        </main>
        <Right />
      </div>
      <div className="mobileNav">
        <button aria-label="Ana Sayfa" onClick={() => go()}>
          <House />
        </button>
        <button aria-label="Keşfet" onClick={() => open({ type: "explore" })}>
          <Compass />
        </button>
        <button
          aria-label="Gönderi Oluştur"
          onClick={() =>
            secure(() =>
              open({
                type: feed.board || "create",
                category: Math.max(0, feed.category),
              }),
            )
          }
        >
          <SquarePen />
        </button>
        <button
          aria-label="Bildirimler"
          onClick={() => secure(() => open({ type: "notes" }))}
        >
          <Bell />
          {!!home.alerts && <i />}
        </button>
        <button
          aria-label="Profilim"
          onClick={() => secure(() => open({ type: "user", id: home.me?.id }))}
        >
          <UserRound />
        </button>
      </div>
      {popup && (
        <Overlays
          key={[popup.type, popup.id, home.me?.id, popup.category].join(":")}
          p={popup}
        >
          <Tools p={popup} />
        </Overlays>
      )}
      {notice && (
        <div className="toast" role="status">
          {notice}
        </div>
      )}
    </Context.Provider>
  );
}
