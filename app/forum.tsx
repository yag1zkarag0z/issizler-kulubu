import { Daily } from "./daily";
import { useDraft, clearDrafts } from "./drafts";
import { PreferencesForm, Sessions, Network, EmailForm, Pager } from "./member";
import { Account, Security, UserFilter, AppealForm } from "./access";
import { BoardTag, BoardForm, Career, Counter } from "./club";
import { Admin } from "./admin";
import { ReactNode, useState, useEffect } from "react";
import {
  Heart,
  ChartNoAxesColumn,
  Plus,
  X,
  Check,
  Upload,
  ArrowDown,
  Bookmark,
  MessageCircle,
  Ellipsis,
  Flag,
  Trash2,
  Link2,
  ShieldCheck,
  PenLine,
} from "lucide-react";
import {
  api,
  ago,
  User,
  Post,
  PollResult,
  roleLabels,
  Popup,
  Avatar,
  Category,
  Form,
  Modal,
  useClub,
  useData,
  cats,
} from "./shared";

function Badge({ user }: { user?: User | null }) {
  if (!user?.mod) return null;
  return (
    <span className="roleMark" data-role={user.role}>
      <ShieldCheck size={13} />
      {roleLabels[user.role ?? "moderator"]}
    </span>
  );
}

export function PollEditor({
  duration,
  setDuration,
  options,
  change,
}: {
  duration: number;
  setDuration: (n: number) => void;
  options: string[];
  change: (opts: string[]) => void;
}) {
  return (
    <fieldset className="pollEditor">
      <legend>Anket seçenekleri</legend>
      {options.map((text, i) => (
        <div key={i}>
          <input
            required
            value={text}
            maxLength={60}
            aria-label={i + 1 + ". seçenek"}
            placeholder={i + 1 + ". seçenek"}
            onChange={(e) =>
              change(options.map((v, k) => (k === i ? e.target.value : v)))
            }
          />
          {options.length > 2 && (
            <button
              type="button"
              aria-label={i + 1 + ". seçeneği sil"}
              onClick={() => change(options.filter((_, k) => k !== i))}
            >
              <X size={16} />
            </button>
          )}
        </div>
      ))}
      <label className="pollTime">
        Süre
        <select
          aria-label="Anket süresi"
          value={duration}
          onChange={(e) => setDuration(+e.target.value)}
        >
          {[1, 24, 72, 168].map((n) => (
            <option key={n} value={n}>
              {n === 1 ? "1 saat" : n / 24 + " gün"}
            </option>
          ))}
        </select>
      </label>
      <footer>
        {options.length < 4 && (
          <button type="button" onClick={() => change([...options, ""])}>
            <Plus size={15} />
            Seçenek ekle
          </button>
        )}
        <button type="button" onClick={() => change([])}>
          Anketi kaldır
        </button>
      </footer>
    </fieldset>
  );
}

function PostPoll({ id, poll }: { id: number; poll: PollResult }) {
  const { secure, toast, updatePoll } = useClub();
  const [answer, setAnswer] = useState<PollResult>();
  const [busy, setBusy] = useState(false);
  const { counts, choice, options } =
    poll.choice !== null ? poll : (answer ?? poll);
  const deadline = poll.deadline || answer?.deadline;
  const closed = !!deadline && Date.now() >= deadline * 1000;
  const reveal = closed || choice !== null;
  const total = counts.reduce((sum, n) => sum + n, 0);
  function vote(i: number) {
    secure(async () => {
      if (busy || reveal) return;
      setBusy(true);
      try {
        const result = await api<PollResult>(
          "posts/" + id + "/poll?choice=" + i,
          "POST",
        );
        setAnswer(result);
        updatePoll(id, result);
      } catch (e) {
        toast((e as Error).message);
      } finally {
        setBusy(false);
      }
    });
  }
  return (
    <div className="postPoll" role="group" aria-label="Gönderi anketi">
      {options.map((label, i) => {
        const percent = total ? Math.round((100 * counts[i]) / total) : 0;
        return (
          <button
            key={i}
            disabled={busy || reveal}
            className={reveal ? "result" : ""}
            aria-pressed={choice === i}
            onClick={() => vote(i)}
          >
            {reveal && <i style={{ width: percent + "%" }} />}
            <span>
              {label}
              {choice === i && <Check size={16} aria-label="Seçimin" />}
            </span>
            {reveal && <b>%{percent}</b>}
          </button>
        );
      })}
      <small aria-live="polite">
        {total} oy ·{" "}
        {closed
          ? "Anket sona erdi"
          : choice === null
            ? "Tek seçenek"
            : "Oy verdin"}
        {!closed && deadline
          ? " · Bitiş " +
            new Date(deadline * 1000).toLocaleString("tr-TR", {
              day: "numeric",
              month: "short",
              hour: "2-digit",
              minute: "2-digit",
            })
          : ""}
      </small>
    </div>
  );
}

function careerLabel(user: User) {
  if (user.employed) return user.workingOnEntry ? "Çalışıyor" : "İş buldu";
  if (user.stage === "interview") return "Mülakat bekliyor";
  if (user.stage === "freelance") return "Freelance çalışıyor";
  if (user.days != null)
    return user.days === 0
      ? "Bugün iş aramaya başladı"
      : user.days + " gündür işsiz";
  if (user.badges?.includes("Yeni mezun")) return "Yeni mezun";
  if (!user.seeking) return "";
  if (user.seeking.endsWith("gün")) return user.seeking + "dür iş arıyor";
  if (user.seeking.endsWith("ay") || user.seeking.endsWith("yıl"))
    return user.seeking + "dır iş arıyor";
  return user.seeking;
}

function Author({ user, comment }: { user: User | null; comment: boolean }) {
  const { open } = useClub();
  const [preview, show] = useState(false);
  const label = user ? careerLabel(user) : "";
  const found = user?.employed && !user.workingOnEntry;
  return (
    <>
      <button
        className="author"
        disabled={!user}
        onPointerEnter={(e) => {
          if (e.pointerType === "mouse") show(true);
        }}
        onPointerLeave={() => show(false)}
        onFocus={(e) => {
          if (e.currentTarget.matches(":focus-visible")) show(true);
        }}
        onBlur={() => show(false)}
        onKeyDown={(e) => {
          if (e.key === "Escape" && preview) {
            show(false);
            e.stopPropagation();
          }
        }}
        onClick={() => user && open({ type: "user", id: user.id })}
      >
        <Avatar user={user} size={comment ? 32 : 46} />
        <span>{user?.name || "Anonim"}</span>
        <Badge user={user} />
        {preview && user && (
          <span className="profilePreview" aria-hidden="true">
            <b>{user.name}</b>
            {[user.job, user.sector].filter(Boolean).join(" · ")}
            {label && <small>{label}</small>}
            {user.bio && <span>{user.bio}</span>}
          </span>
        )}
      </button>
      {!comment && label && (
        <span className="seeking">
          <span className={found ? "jobFound" : ""}>{label}</span>
        </span>
      )}
    </>
  );
}

export function Card({
  p: original,
  onReply,
}: {
  p: Post;
  onReply?: (p: Post) => void;
}) {
  const { open, secure, home, toast, patchPost, go } = useClub();
  const [local, apply] = useState<Partial<Post>>({});
  useEffect(() => apply({}), [original]);
  const p = { ...original, ...local };

  const [menu, show] = useState(false),
    [wait, busy] = useState(false);
  const comment = !!p.parent;
  const visit = () => open({ type: "thread", id: p.id });
  async function act(data: { vote?: number; saved?: boolean }) {
    if (wait) return;
    busy(true);
    try {
      await api("posts/" + p.id, "PUT", data);
      const patch = {
        ...data,
        score: p.score + (data.vote ?? p.vote) - p.vote,
      };
      patchPost(p.id, patch);
      apply(patch);
      if (data.saved !== undefined)
        toast(data.saved ? "Gönderi kaydedildi." : "Kayıtlardan kaldırıldı.");
    } catch (e) {
      toast((e as Error).message);
    } finally {
      busy(false);
    }
  }
  const vote = (n: number) => secure(() => act({ vote: p.vote === n ? 0 : n }));

  if (p.deleted)
    return <article className="comment muted">[İçerik silindi]</article>;
  return (
    <article
      data-entry={p.id}
      className={comment ? "comment" : "panel card"}
      onClick={(e) => {
        if (
          !onReply &&
          !(e.target as HTMLElement).closest("button,.dropdown,.catch") &&
          !window.getSelection()?.toString()
        )
          visit();
      }}
    >
      <div className="byline">
        <Author user={p.user} comment={comment} />
        {p.edited && <small>Düzenlendi</small>}
        <time>· {ago(p.created).replace(" önce", "")}</time>
        {!comment && onReply && <Category id={p.category} />}
        <button
          aria-label="Diğer işlemler"
          className="dots icon"
          onClick={() => show(!menu)}
        >
          <Ellipsis />
        </button>
        {menu && (
          <>
            <div className="catch" onClick={() => show(false)} />
            <div className="dropdown" onClick={() => show(false)}>
              <button
                onClick={() => open({ type: "share", id: p.root || p.id })}
              >
                <Link2 />
                Bağlantıyı paylaş
              </button>
              <button aria-pressed={p.vote === -1} onClick={() => vote(-1)}>
                <ArrowDown />
                {p.vote === -1 ? "Eksi oyu kaldır" : "Eksi oy"}
              </button>
              {!p.mine && (
                <button
                  onClick={() =>
                    secure(() => open({ type: "report", id: p.id }))
                  }
                >
                  <Flag />
                  Bildir
                </button>
              )}
              {p.mine && (
                <button
                  onClick={() => open({ type: "revise", post: p, id: p.id })}
                >
                  <PenLine />
                  Düzenle
                </button>
              )}
              {p.mine && (
                <button
                  className="danger"
                  onClick={() => open({ type: "delete", id: p.id, post: p })}
                >
                  <Trash2 />
                  Sil
                </button>
              )}
            </div>
          </>
        )}
      </div>
      <BoardTag post={p} />
      {!p.board || ["review", "interview", "discussion"].includes(p.board.kind)
        ? !comment &&
          p.title && (
            <h2>
              <button onClick={visit}>{p.title}</button>
            </h2>
          )
        : null}
      <p className={"body " + (onReply ? "" : "clipped")}>
        {p.body
          .split(/(@[a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)*|#[\p{L}\p{N}_]{2,50})/gu)
          .map((t, i) =>
            i % 2 ? (
              <button
                key={i}
                className="hashtag"
                onClick={() =>
                  t.startsWith("#")
                    ? go({ q: t })
                    : open({ type: "user", id: t.toLowerCase() })
                }
              >
                {t}
              </button>
            ) : (
              t
            ),
          )}
      </p>
      {p.poll && (
        <PostPoll key={p.id + "-" + home.me?.id} id={p.id} poll={p.poll} />
      )}
      <div className="tools">
        <button
          title="Yanıtla"
          aria-label={comment ? "Yanıtla" : p.count + " Yorum"}
          onClick={() => (onReply ? onReply(p) : visit())}
        >
          <MessageCircle />
          {comment ? "Yanıtla" : p.count}
        </button>
        <button
          aria-pressed={p.vote === 1}
          aria-label="Artı oy"
          title="Beğen"
          className={p.vote === 1 ? "liked" : p.vote === -1 ? "down" : ""}
          onClick={() => vote(1)}
        >
          <Heart fill={p.vote === 1 ? "currentColor" : "none"} />
          {p.score}
        </button>
        {!comment && (
          <>
            <button
              className={p.saved ? "accent" : ""}
              title="Kaydet"
              aria-label={p.saved ? "Kaydı kaldır" : "Kaydet"}
              onClick={() => secure(() => act({ saved: !p.saved }))}
            >
              <Bookmark fill={p.saved ? "currentColor" : "none"} />
            </button>
            <button
              title="Paylaş"
              aria-label="Bağlantıyı paylaş"
              onClick={() => open({ type: "share", id: p.id })}
            >
              <Upload />
            </button>
          </>
        )}
      </div>
    </article>
  );
}

function Reply({
  parent,
  done,
}: {
  parent: number;
  done: (id: number) => void;
}) {
  const { value, patch, discard } = useDraft("reply:" + parent);
  return (
    <Form
      button="Yorum yap"
      submit={async () => {
        const id = await api<number>("posts", "POST", {
          parent,
          body: value.body,
          anon: value.anon,
        });
        discard();
        done(id);
      }}
    >
      <textarea
        id="reply"
        name="body"
        value={value.body}
        onChange={(e) => patch({ body: e.target.value })}
        placeholder="Düşüncelerini paylaş…"
        rows={2}
        required
        minLength={2}
        maxLength={8000}
      />
      <label className="check">
        <input
          type="checkbox"
          name="anon"
          checked={value.anon}
          onChange={(e) => patch({ anon: e.target.checked })}
        />
        Anonim paylaş
      </label>
      <small>
        Anonim yanıtında adın gizlenir. Hesap bağlantın sistemde kalır.
      </small>
    </Form>
  );
}
function Thread({ id }: { id: Popup["id"] }) {
  const { secure, revision, refresh, home, open } = useClub(),
    data = useData<Post[]>("posts/" + id, revision);
  const [target, set] = useState<Post>();
  const [extra, append] = useState<Post[]>([]);
  const [loading, busy] = useState(false);
  const { toast } = useClub();
  useEffect(() => {
    if (!data || data[0]?.id === id) return;
    const el = document.querySelector('.modal [data-entry="' + id + '"]');
    el?.scrollIntoView({ block: "center" });
    el?.classList.add("focusComment");
  }, [data, id]);

  if (!data)
    return (
      <Modal title="Gönderi">
        <p>Gönderi yükleniyor…</p>
      </Modal>
    );
  const [post, ...first] = data;
  const comments = Array.from(
    new Map([...first, ...extra].map((c) => [c.id, c])).values(),
  );
  const groups = new Map<number, Post[]>();
  const ids = new Set(comments.map((c) => c.id));
  for (const child of comments) {
    const parent = ids.has(child.parent!) ? child.parent! : post.id;
    const list = groups.get(parent) || [];
    list.push(child);
    groups.set(parent, list);
  }

  const reply = (p: Post) =>
    secure(() => {
      set(p);
      setTimeout(() => document.getElementById("reply")?.focus(), 30);
    });
  const tree = (pid: number, depth = 0): ReactNode =>
    (groups.get(pid) ?? []).map((x) => (
      <div key={x.id} className={depth && depth < 5 ? "nest" : ""}>
        <Card p={x} onReply={reply} />
        {tree(x.id, depth + 1)}
      </div>
    ));
  return (
    <Modal title="Gönderi" wide>
      <Card p={post} onReply={reply} />
      <h3 className="my-4">{post.count} Yorum</h3>
      {target && (
        <div className="replying">
          Yanıtlanan · {target.user?.name || "Anonim"}
          <button onClick={() => set(undefined)}>Vazgeç</button>
        </div>
      )}
      {post.deleted && !target ? null : !home.me ? (
        <button
          className="secondary w-full"
          onClick={() => open({ type: "login" })}
        >
          Yorum yapmak için giriş yap
        </button>
      ) : (
        <Reply
          key={target?.id || post.id}
          parent={target?.id || post.id}
          done={(created) => {
            set(undefined);
            if (post.count >= 40) open({ type: "thread", id: created });
            refresh();
          }}
        />
      )}
      {tree(post.id)}
      {comments.length < post.count && (
        <button
          className="secondary mt-4"
          disabled={loading}
          onClick={async () => {
            busy(true);
            try {
              const chunk = await api<Post[]>(
                "posts/" + post.id + "?offset=" + (40 + extra.length),
              );
              append((rows) => [...rows, ...chunk.slice(1)]);
            } catch (e) {
              toast((e as Error).message);
            } finally {
              busy(false);
            }
          }}
        >
          Daha fazla yorum
        </button>
      )}
    </Modal>
  );
}
function Edit({ u }: { u: User }) {
  const { open, refresh, toast } = useClub(),
    [avatar, choose] = useState(u.avatar.endsWith(".webp") ? "1" : u.avatar);
  return (
    <Modal title="Profili düzenle">
      <Form
        button="Kaydet"
        submit={async (d) => {
          await api("profile", "PUT", { ...d, avatar });
          refresh();
          open({ type: "user", id: u.id });
        }}
      >
        <div className="stack">
          <span>Profil rengi</span>
          <div className="flex gap-2 flex-wrap">
            {Array.from({ length: 12 }, (_, i) => String(i + 1)).map((s) => (
              <button
                key={s}
                className={"pick " + (s === avatar ? "chosen" : "")}
                type="button"
                aria-label={"Profil rengi " + s}
                aria-pressed={s === avatar}
                onClick={() => choose(s)}
              >
                <Avatar user={{ avatar: s, name: u.name }} size={40} />
              </button>
            ))}
          </div>
        </div>
        <label>
          Takma ad
          <input name="name" defaultValue={u.name} required />
        </label>
        <label>
          Biyografi
          <textarea name="bio" maxLength={400} defaultValue={u.bio} />
        </label>
        <div className="pair">
          <label>
            Meslek
            <input name="job" defaultValue={u.job} />
          </label>
          <label>
            Sektör
            <input name="sector" defaultValue={u.sector} />
          </label>
        </div>
        <div className="pair">
          <label>
            Deneyim
            <input name="level" defaultValue={u.level} placeholder="1-3 yıl" />
          </label>
          <input type="hidden" name="seeking" value={u.seeking} />
          <button
            type="button"
            className="accent"
            onClick={() => open({ type: "career" })}
          >
            Sayaç ve rozetler →
          </button>
        </div>
      </Form>
      <button className="danger mt-5" onClick={() => open({ type: "erase" })}>
        Hesabımı sil
      </button>
    </Modal>
  );
}
function Profile({ id }: { id: Popup["id"] }) {
  const { revision, home, secure, open, refresh, toast } = useClub();
  const profile = useData<User>("users/" + id, revision);
  const self =
    home.me && (home.me.id === id || "@" + home.me.name === id)
      ? home.me
      : undefined;
  const user = profile ?? self;
  const author = typeof id === "number" ? id : user?.id;
  const [scope, tab] = useState("posts"),
    [page, flip] = useState(0);
  const data = useData<{ posts: Post[]; more: boolean }>(
    author
      ? "posts?sort=new&author=" +
          author +
          "&scope=" +
          scope +
          "&offset=" +
          20 * page
      : "",
    revision,
  );
  if (!user)
    return (
      <Modal title="Profil">
        <div
          className="profileSkeleton"
          role="status"
          aria-label="Profil yükleniyor"
        >
          <i />
          <span />
          <span />
        </div>
      </Modal>
    );
  const mine = user.id === home.me?.id,
    following = home.following.includes(user.id);
  return (
    <Modal title="Profil" wide>
      <div className="profile">
        <Avatar user={user} size={68} />
        <div>
          <h2>
            {user.name} <Badge user={user} />
          </h2>
          <p>
            {user.job} {user.sector && "· " + user.sector}
          </p>
          {user.network && (
            <small>
              <button
                onClick={() =>
                  secure(() => open({ type: "followers", id: user.id }))
                }
              >
                {user.followers} takipçi
              </button>{" "}
              ·{" "}
              <button
                onClick={() =>
                  secure(() => open({ type: "following", id: user.id }))
                }
              >
                {user.following} takip
              </button>
            </small>
          )}
        </div>
      </div>
      <p className="my-3">{user.bio}</p>
      <div className="muted">
        {user.level && "Deneyim · " + user.level}{" "}
        {user.seeking && " | İş arama süresi · " + user.seeking}
      </div>
      <Counter user={user} mine={mine} />
      <div className="flex gap-2 flex-wrap my-5">
        {mine ? (
          <>
            <button
              className="secondary"
              onClick={() => open({ type: "edit" })}
            >
              <PenLine size={16} />
              Profili düzenle
            </button>
            <button
              className="secondary"
              onClick={() => open({ type: "security" })}
            >
              Güvenlik ve gizlilik
            </button>
          </>
        ) : (
          <>
            <button
              className="primary"
              onClick={() =>
                secure(async () => {
                  try {
                    await api("follow/" + user.id, "POST");
                    refresh();
                  } catch (e) {
                    toast((e as Error).message);
                  }
                })
              }
            >
              {following ? "Takibi bırak" : "Takip et"}
            </button>
            <UserFilter user={user} />
            <button
              className="secondary"
              onClick={() =>
                secure(() => open({ type: "complaint", id: user.id }))
              }
            >
              Üyeyi bildir
            </button>
          </>
        )}
      </div>
      <div className="activityTabs">
        <button
          aria-pressed={scope === "posts"}
          onClick={() => {
            tab("posts");
            flip(0);
          }}
        >
          Gönderiler
        </button>
        <button
          aria-pressed={scope === "comments"}
          onClick={() => {
            tab("comments");
            flip(0);
          }}
        >
          Yorumlar
        </button>
        {mine && (
          <button onClick={() => open({ type: "suggestions", id: user.id })}>
            Takip önerileri
          </button>
        )}
      </div>
      {data?.posts.map((p) => (
        <Card p={p} key={p.id} />
      ))}
      {!data && (
        <div
          className="postSkeleton"
          role="status"
          aria-label="Gönderiler yükleniyor"
        >
          <span />
          <span />
        </div>
      )}
      {data && !data.posts.length && (
        <p className="muted">
          {scope === "comments" ? "Henüz yorum yok." : "Henüz paylaşım yok."}
        </p>
      )}
      <Pager page={page} set={flip} more={!!data?.more} />
    </Modal>
  );
}
type Note = {
  seen: boolean;
  id: number;
  created: number;
  text: string;
  post: number | null;
};
function Notifications() {
  const { revision, refresh, open, toast, home } = useClub();
  const notes = useData<Note[]>("inbox", revision + ":" + home.alerts);
  async function mark(n?: Note) {
    try {
      if (!n?.seen) {
        await api("read" + (n ? "?note_id=" + n.id : ""), "POST");
        refresh();
      }
      if (n?.post) open({ type: "thread", id: n.post });
    } catch (e) {
      toast((e as Error).message);
    }
  }
  return (
    <Modal title="Bildirimler">
      {home.alerts > 0 && (
        <button className="markRead" onClick={() => mark()}>
          Tümünü okundu işaretle
        </button>
      )}
      {notes?.map((n) => (
        <button
          key={n.id}
          className={"row" + (n.seen ? "" : " unread")}
          disabled={n.seen && !n.post}
          onClick={() => mark(n)}
        >
          <span>
            {!n.seen && <b className="unreadDot" aria-label="Okunmadı" />}
            {n.text}
            <small>{ago(n.created)}</small>
          </span>
        </button>
      ))}
      {!notes ? (
        <p>Bildirimler yükleniyor…</p>
      ) : (
        !notes.length && (
          <>
            <p>Henüz bildirim yok.</p>
            <small>
              Yanıtlar ve etiketlendiğin gönderiler burada görünecek.
            </small>
          </>
        )
      )}
    </Modal>
  );
}
function Reports() {
  const { revision, refresh, toast, home } = useClub();
  const [page, flip] = useState(0);
  const [search, find] = useState("");
  const list = useData<
    { id: number; reason: string; title: string; body: string }[]
  >(
    "reports?offset=" + page * 20 + "&q=" + encodeURIComponent(search),
    revision,
  );
  return (
    <Admin
      search={search}
      find={(q) => {
        find(q);
        flip(0);
      }}
    >
      {list?.map((r) => (
        <div className="stack mb-6" key={r.id}>
          <b>{r.title}</b>
          <p>{r.body}</p>
          <strong>Bildirim · {r.reason}</strong>
          <div className="flex gap-3 flex-wrap">
            {[
              ["dismiss", "Reddet"],
              ["remove", "İçeriği kaldır"],
              ...(home.me?.role === "moderator"
                ? []
                : [["ban", "Kaldır ve kalıcı uzaklaştır"]]),
            ].map(([a, t]) => (
              <button
                className="secondary"
                key={a}
                onClick={async () => {
                  if (
                    a === "ban" &&
                    !confirm("Hesap kalıcı olarak uzaklaştırılsın mı?")
                  )
                    return;
                  try {
                    await api("reports/" + r.id + "?action=" + a, "POST");
                    refresh();
                  } catch (e) {
                    toast((e as Error).message);
                  }
                }}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      ))}
      {!list?.length && "Bekleyen içerik şikâyeti yok."}
      <Pager page={page} set={flip} more={list?.length === 20} />
    </Admin>
  );
}
const templates: Record<number, string> = {
  2: "Pozisyon · \nMülakat sorusu · \nDeneyimim · ",
  7: "Pozisyon · \nÇalışma şekli · \nBaşvuru veya referans koşulları · ",
  12: "İş arama sürecim · \nİşe yarayanlar · ",
};
export function Overlays({ p, children }: { p: Popup; children: ReactNode }) {
  const { open, refresh, home, toast, go } = useClub();
  const { value, patch, discard, setOptions, setDuration } = useDraft(
    "create:" + (p.category ?? 0),
  );
  const { options, duration } = value;
  const template = templates[value.category ?? p.category ?? 0];
  const url = location.origin + "/?gonderi=" + p.id;
  switch (p.type) {
    case "login":
    case "register":
    case "forgot":
      return <Account key={p.type} mode={p.type} />;
    case "settings":
      return <PreferencesForm />;
    case "email":
      return <EmailForm />;
    case "sessions":
      return <Sessions />;
    case "followers":
    case "following":
    case "suggestions":
      return <Network kind={p.type} id={Number(p.id)} />;
    case "revise":
      return (
        <Modal
          title={p.post?.parent ? "Yorumu düzenle" : "Gönderiyi düzenle"}
          wide
        >
          <Form
            button="Değişiklikleri kaydet"
            submit={async (d) => {
              await api("posts/" + p.id, "PATCH", d);
              refresh();
              open({ type: "thread", id: p.id });
            }}
          >
            {!p.post?.board && !p.post?.parent && (
              <label>
                Başlık
                <input
                  name="title"
                  maxLength={160}
                  defaultValue={p.post?.title}
                />
              </label>
            )}
            <label>
              Metin
              <textarea
                rows={6}
                required
                name="body"
                minLength={2}
                maxLength={p.post?.board ? 2000 : 8000}
                defaultValue={p.post?.body}
              />
            </label>
          </Form>
        </Modal>
      );
    case "security":
      return <Security />;
    case "career":
      return <Career />;
    case "daily":
      return <Daily />;
    case "discussion":
    case "interview":
    case "confession":
    case "review":
    case "rejection":
      return <BoardForm board={p.type} />;
    case "user":
      return <Profile id={p.id} />;
    case "edit":
      return home.me && <Edit u={home.me} />;
    case "notes":
      return <Notifications />;
    case "thread":
      return <Thread id={p.id} />;
    case "appeal":
      return <AppealForm />;
    case "reports":
      return <Reports />;
    case "create":
      return (
        <Modal title="Gönderi oluştur" wide>
          <Form
            button="Paylaş"
            submit={async (d) => {
              const id = await api<number>("posts", "POST", {
                ...d,
                anon: !!d.anon,
                category: +d.category,
                duration: options.length ? duration : undefined,
                poll: options.length ? options : undefined,
              });
              discard();
              go({ sort: "new" });
              refresh();
              open({ type: "thread", id });
            }}
          >
            <label>
              Kategori
              <select
                name="category"
                value={value.category ?? p.category ?? 0}
                onChange={(e) => patch({ category: +e.target.value })}
              >
                {cats.map(([name], i) => (
                  <option value={i} key={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Başlık (isteğe bağlı)
              <input
                autoFocus
                name="title"
                value={value.title}
                onChange={(e) => patch({ title: e.target.value })}
                placeholder="Ne hakkında konuşmak istiyorsun?"
                minLength={3}
                maxLength={160}
              />
            </label>
            <label>
              İçerik
              <textarea
                value={value.body}
                onChange={(e) => patch({ body: e.target.value })}
                rows={6}
                name="body"
                placeholder="Deneyimini paylaş, soru sor veya @ ile bir üyeyi etiketle…"
                minLength={2}
                maxLength={8000}
                required
              />
            </label>
            {!value.body && template && (
              <button
                type="button"
                className="addPoll"
                onClick={() => patch({ body: template })}
              >
                Yazı şablonunu kullan
              </button>
            )}
            {options.length ? (
              <PollEditor
                duration={duration}
                setDuration={setDuration}
                options={options}
                change={setOptions}
              />
            ) : (
              <button
                type="button"
                className="addPoll"
                onClick={() => setOptions(["", ""])}
              >
                <ChartNoAxesColumn size={18} />
                Anket ekle
              </button>
            )}
            {(value.body || value.title || options.length > 0) && (
              <button type="button" className="draftClear" onClick={discard}>
                Taslağı sil
              </button>
            )}
            <label className="check">
              <input
                type="checkbox"
                name="anon"
                checked={value.anon}
                onChange={(e) => patch({ anon: e.target.checked })}
              />
              Anonim paylaş
            </label>
            <small>
              Anonim içerikte takma adın ve profil simgen gizlenir. Hesap
              bağlantısı moderasyon için saklanır.
            </small>
          </Form>
        </Modal>
      );
    case "share":
      return (
        <Modal title="Gönderiyi paylaş">
          <div className="stack">
            <input
              readOnly
              value={url}
              onClick={(e) => e.currentTarget.select()}
            />
            <button
              className="primary"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(url);
                  toast("Bağlantı kopyalandı.");
                  open(null);
                } catch {
                  toast("Bağlantıyı seçip kopyalayabilirsin.");
                }
              }}
            >
              Bağlantıyı kopyala
            </button>
          </div>
        </Modal>
      );
    case "complaint":
    case "report":
      return (
        <Modal title={p.type === "report" ? "İçeriği bildir" : "Üyeyi bildir"}>
          <Form
            button="Bildir"
            submit={async (d) => {
              const reason = d.kind + " · " + d.text;
              if (p.type === "report")
                await api("report/" + p.id, "POST", { text: reason });
              else await api("complaints/" + p.id, "POST", { reason });
              open(null);
              toast("Bildirimin moderasyona iletildi.");
            }}
          >
            <label>
              Konu
              <select name="kind">
                {[
                  "Spam",
                  "Dolandırıcılık",
                  "Taciz",
                  "Kişisel bilgi",
                  "Ayrımcılık",
                  "Diğer",
                ].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <textarea
              required
              minLength={2}
              maxLength={900}
              name="text"
              placeholder="Neden bildirmek istiyorsun?"
            />
          </Form>
        </Modal>
      );
    case "erase":
    case "delete":
      return (
        <Modal
          title={
            p.type === "erase"
              ? "Hesabını silmek istiyor musun?"
              : "İçerik silinsin mi?"
          }
        >
          <Form
            button="Kalıcı olarak sil"
            submit={async () => {
              await api(
                p.type === "erase" ? "account" : "posts/" + p.id,
                "DELETE",
              );
              if (p.type === "erase") clearDrafts();
              go();
              refresh();
            }}
          >
            <p>
              {p.type === "erase"
                ? "Hesabın, kişisel kayıtların ve paylaşımların silinecek. "
                : ""}
              Diğer üyelerin yanıtları korunur. Bu işlem geri alınamaz.
            </p>
          </Form>
        </Modal>
      );
    case "about":
      return (
        <Modal title="Kurallar ve gizlilik">
          <div className="stack">
            <p>
              İnsanlara saygılı ol. Hakaret, ayrımcılık, spam ve para isteyen iş
              ilanlarına izin vermiyoruz. Şüpheli paylaşımları üç nokta
              menüsünden bildir.
            </p>
            <p>
              Yalnızca paylaşma hakkın olan içerikleri yayımla. Ret
              e-postalarından kişilerin adlarını, iletişim bilgilerini ve özel
              bağlantıları çıkar. Şirketlerle ilgili kendi deneyimini anlat.
              Kural ihlalinde içerik kaldırılabilir veya hesabın askıya
              alınabilir.
            </p>
            <h3>Hesap ve görünürlük</h3>
            <p>
              Takma adını ve paylaşımlarını herkes okuyabilir. Anonim
              gönderilerde adını okuyuculardan gizleriz. Şikâyetleri incelemek
              ve tekrar oy verilmesini önlemek için içerik ve oyları hesapla
              ilişkilendiririz. Metinde kimliğini açığa çıkarabilecek
              ayrıntılara dikkat et.
            </p>
            <p>
              Süre, rozet, meslek bilgileri ve takip listelerinin görünürlüğünü
              ayarlardan değiştirebilirsin. Şirket puanları üye
              değerlendirmelerinin ortalamasıdır. Maaşlar meslek ve sektörle
              isimsiz yayımlanır. Şehir istatistiklerine katılım isteğe
              bağlıdır.
            </p>
            <h3>Verilerin nasıl kullanılıyor?</h3>
            <p>
              E-posta adresini giriş, doğrulama ve hesap kurtarma için
              kullanırız. Google ile giriş yaparsan Google hesap kimliğini ve
              doğrulanmış e-postanı alırız. Takiplerin ve etkileşimlerin akışını
              kişiselleştirir.
            </p>
            <p>
              Oturum çerezi en fazla 7 gün geçerlidir. Oturumlarını yönetebilmen
              için cihaz türünü kaydederiz. Tema, gündem şehri ve
              kişiselleştirme tercihin bu tarayıcıda saklanır. Gönderi ve yorum
              taslakların bu sekmede tutulur. Sayfayı yenilediğinde geri gelir,
              paylaşınca veya bu sekmeden çıkış yapınca silinir.
            </p>
            <h3>Veri işleme ve hizmet sağlayıcılar</h3>
            <p>
              Bilgileri formlardan, isteğe bağlı giriş sağlayıcından ve tarayıcı
              isteklerinden elektronik olarak alırız. Kötüye kullanımı
              sınırlamak için bağlantı adresinden kısa süreli bir sayaç anahtarı
              üretiriz. Doğrulama kodları 10 dakika geçerlidir.
            </p>
            {home.turnstileKey && (
              <p>
                Güvenlik kontrolünde tarayıcın Cloudflare Turnstile hizmetine
                bağlanır.
              </p>
            )}
            {home.privacyDetails && (
              <p className="whitespace-pre-line">{home.privacyDetails}</p>
            )}
            {(!home.privacyDetails || !home.contact || !home.operator) && (
              <small>
                Taslak · Veri sorumlusu, iletişim veya veri işleme açıklamaları
                henüz tamamlanmadı.
              </small>
            )}
            <h3>Silme ve itiraz</h3>
            <p>
              KVKK kapsamında verilerinin işlenip işlenmediğini, amacını ve
              kimlere aktarıldığını öğrenmeyi, yanlış bilgilerin düzeltilmesini,
              şartları oluştuğunda silme veya yok etmeyi ve bu işlemlerin
              alıcılara bildirilmesini isteyebilirsin. Yalnızca otomatik
              analizle aleyhine oluşan sonuca itiraz edebilir, hukuka aykırı
              işlemden doğan zararın giderilmesini talep edebilirsin.
            </p>
            <p>
              Hesap ayarlarından verilerini indirebilirsin. Profilini
              düzenleyerek hesabını sildiğinde içeriklerin ve bağlı kayıtların
              kaldırılır. Diğer üyelerin yanıtları kalır. Bildirimler 90 gün
              sonra temizlenir. Günlük yerel yedekleme açıksa son{" "}
              {home.backupDays || 7} yedek tutulur.
            </p>
            {home.operator && <p>Veri sorumlusu · {home.operator}</p>}
            {home.contact && (
              <p>
                Veri talepleri, şirket itirazları ve moderasyon kararlarının
                incelenmesi için{" "}
                <a className="accent" href={"mailto:" + home.contact}>
                  {home.contact}
                </a>{" "}
                adresine yaz. İlgili bağlantıyı ve takma adını ekle. Şifre veya
                giriş kodu gönderme.
              </p>
            )}
          </div>
        </Modal>
      );
    default:
      return children;
  }
}
