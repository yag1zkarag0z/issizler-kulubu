import { useBotCheck } from "./bot-check";
import { useState, useRef, useEffect } from "react";
import {
  CalendarDays,
  ArrowRight,
  UsersRound,
  Settings2,
  Download,
  Monitor,
  Mail,
  Check,
  LockKeyhole,
  Minus,
  Plus,
  BriefcaseBusiness,
} from "lucide-react";
import { Modal, useClub, api, Form, User, useData, Avatar } from "./shared";

export function Welcome({ finish }: { finish: () => void }) {
  const [months, set] = useState(""),
    [share, display] = useState(false),
    [graduate, grad] = useState(false);
  const [pending, busy] = useState(false),
    [error, fail] = useState("");
  const { toast } = useClub();
  const ref = useRef<HTMLDialogElement>(null);
  async function save(action: "skip" | "working" | "search") {
    if (pending) return;
    if (
      action === "search" &&
      (!months || !Number.isInteger(+months) || +months < 0 || +months > 600)
    ) {
      fail("0 ile 600 arasında bir ay sayısı gir.");
      return;
    }
    busy(true);
    try {
      await api("welcome", "POST", {
        action,
        months: action === "search" ? +months : null,
        share,
        graduate,
      });
      finish();
      if (action === "search")
        toast("Sayacın başladı. Profilden tarihi değiştirebilirsin.");
    } catch (e) {
      fail((e as Error).message);
      busy(false);
    }
  }
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      className="welcome"
      aria-labelledby="welcome-question"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        save("skip");
      }}
    >
      <div className="welcomeTop">
        <span>
          <CalendarDays size={21} />
        </span>
        <button disabled={pending} onClick={() => save("skip")}>
          Şimdilik geç
        </button>
      </div>
      <h2 id="welcome-question">Kaç aydır işsizsin?</h2>
      <p>
        İşsizlik sayacını bu bilgiyle başlatalım. Tam tarihi daha sonra
        profilinden seçebilirsin.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save("search");
        }}
      >
        <div className="monthInput">
          <button
            type="button"
            aria-label="Bir ay azalt"
            onClick={() => set(String(Math.max(0, +months - 1)))}
          >
            <Minus size={19} />
          </button>
          <label>
            <input
              name="months"
              aria-label="İşsizlik süresi, ay"
              type="number"
              inputMode="numeric"
              min="0"
              max="600"
              required
              placeholder="0"
              value={months}
              onChange={(e) => set(e.target.value)}
            />{" "}
            ay
          </label>
          <button
            type="button"
            aria-label="Bir ay artır"
            onClick={() => set(String(Math.min(600, +months + 1)))}
          >
            <Plus size={19} />
          </button>
        </div>
        <div className="monthOptions">
          {[0, 1, 3, 6, 12].map((n) => (
            <button
              type="button"
              key={n}
              aria-pressed={months === String(n)}
              onClick={() => set(String(n))}
            >
              {n === 0 ? "Yeni başladım" : n + " ay"}
            </button>
          ))}
        </div>
        <label className="check">
          <input
            type="checkbox"
            checked={graduate}
            onChange={(e) => grad(e.target.checked)}
          />
          Yeni mezunum
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={share}
            onChange={(e) => display(e.target.checked)}
          />
          Süremi, durumumu ve rozetlerimi profilimde göster
        </label>
        <small className="flex items-center gap-2">
          <LockKeyhole size={14} />
          {share
            ? "Başlangıç tarihi gizli kalır."
            : "Bu bilgiler yalnızca sana görünür."}
        </small>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button className="primary" disabled={pending}>
          Sayacı başlat <ArrowRight size={18} />
        </button>
        <button
          className="working"
          type="button"
          disabled={pending}
          onClick={() => save("working")}
        >
          <BriefcaseBusiness size={16} />
          Şu an çalışıyorum
        </button>
      </form>
    </dialog>
  );
}

type Preferences = {
  career: boolean;
  details: boolean;
  network: boolean;
  replies: boolean;
  mentions: boolean;
  follows: boolean;
  goal: string;
  city: string;
};
export function PreferencesForm() {
  const { refresh, toast, open, home } = useClub();
  const data = useData<{ values: Preferences; email: string }>("settings");
  const flags = [
    ["career", "İş arama süremi, durumumu ve rozetlerimi göster"],
    ["details", "Biyografimi ve meslek bilgilerimi göster"],
    ["network", "Takip listelerimi diğer üyelere göster"],
    ["replies", "Yanıt bildirimleri"],
    ["mentions", "Etiket bildirimleri"],
    ["follows", "Takip bildirimleri"],
  ] as const;
  return (
    <Modal title="Profil ve bildirimler">
      {data && (
        <Form
          button="Tercihleri kaydet"
          submit={async (d) => {
            await api("settings", "PUT", {
              ...Object.fromEntries(flags.map(([key]) => [key, !!d[key]])),
              goal: d.goal,
              city: d.city,
            });
            refresh();
            toast("Tercihlerin kaydedildi.");
            open({ type: "security" });
          }}
        >
          {flags.map(([key, label], i) => (
            <div key={key}>
              {i === 0 && <h3 className="mb-3">Görünürlük</h3>}
              {i === 3 && <h3 className="mb-3">Bildirimler</h3>}
              <label className="check">
                <input
                  type="checkbox"
                  name={key}
                  defaultChecked={data.values[key]}
                />
                {label}
              </label>
            </div>
          ))}
          <label>
            Kariyer hedefi
            <input
              name="goal"
              defaultValue={data.values.goal}
              maxLength={80}
              placeholder="Örn. veri analisti"
            />
            <small>Üye önerilerini kişiselleştirir.</small>
          </label>
          <label>
            Şehir (isteğe bağlı)
            <input name="city" defaultValue={data.values.city} maxLength={50} />
            <small>
              En az 5 üye aynı şehri girdiğinde yalnızca toplam sayı görünür.
            </small>
          </label>
          <small>Takma adın ve normal gönderilerin herkese açıktır.</small>
        </Form>
      )}
    </Modal>
  );
}
export function Sessions() {
  const { refresh, revision, toast } = useClub();
  const list = useData<
    { id: string; device: string; current: boolean; expires: number }[]
  >("sessions", revision);
  async function revoke(id: string) {
    try {
      await api("sessions/" + id, "DELETE");
      refresh();
      toast("Oturumlar güncellendi.");
    } catch (e) {
      toast((e as Error).message);
    }
  }
  return (
    <Modal title="Aktif oturumlar">
      {list?.map((x) => (
        <div className="row" key={x.id}>
          <Monitor size={18} />
          <span>
            {x.device}
            <small>
              Bitiş · {new Date(x.expires * 1000).toLocaleString("tr-TR")}
            </small>
          </span>
          {x.current ? (
            <strong>Bu oturum</strong>
          ) : (
            <button className="danger" onClick={() => revoke(x.id)}>
              Kapat
            </button>
          )}
        </div>
      ))}
      {list && list.length > 1 && (
        <button className="secondary mt-4" onClick={() => revoke("others")}>
          Diğer tüm oturumları kapat
        </button>
      )}
    </Modal>
  );
}

export function EmailForm() {
  const check = useBotCheck("email");
  const [step, set] = useState<Record<string, string>>();
  const { open, refresh, toast } = useClub();
  const settings = useData<{ email: string }>("settings");
  return (
    <Modal title="E-posta değiştir">
      <Form
        key={step ? "code" : "email"}
        button={step ? "Adresi doğrula" : "Kod gönder"}
        submit={async (d) => {
          const result = await api<{ pending?: boolean }>(
            "access/email",
            "POST",
            { ...step, ...d, ...check.proof() },
          );
          if (result.pending) set(d);
          else {
            refresh();
            open({ type: "security" });
            toast("Adres güncellendi. Diğer oturumlar kapatıldı.");
          }
        }}
      >
        {step ? (
          <label>
            {step.email} için doğrulama kodu
            <input
              name="code"
              pattern="[0-9]{8}"
              autoComplete="one-time-code"
              inputMode="numeric"
              required
            />
          </label>
        ) : (
          <>
            <small>Mevcut adres · {settings?.email}</small>
            <label>
              Yeni e-posta
              <input type="email" name="email" required />
            </label>
            <label>
              Mevcut şifre
              <input
                type="password"
                name="password"
                required
                autoComplete="current-password"
              />
            </label>
          </>
        )}
        {check.widget}
      </Form>
    </Modal>
  );
}

export function SettingsLinks() {
  const { open, home } = useClub();
  return (
    <div className="settingsList">
      <button className="row" onClick={() => open({ type: "settings" })}>
        <Settings2 size={18} />
        Profil ve bildirimler
      </button>
      <button className="row" onClick={() => open({ type: "sessions" })}>
        <Monitor size={18} />
        Aktif oturumlar
      </button>
      {home.localPassword && (
        <button className="row" onClick={() => open({ type: "email" })}>
          <Mail size={18} />
          E-posta değiştir
        </button>
      )}
      <a className="row" href="/api/export" download>
        <Download size={18} />
        Verilerimi indir
      </a>
    </div>
  );
}

export function Network({ kind, id }: { kind: string; id: number }) {
  const { revision, open, home, refresh, toast } = useClub();
  const [page, set] = useState(0);
  const users = useData<User[]>(
    "network/" + id + "?kind=" + kind + "&offset=" + 20 * page,
    revision,
  );
  return (
    <Modal
      title={
        kind === "suggestions"
          ? "Takip önerileri"
          : kind === "followers"
            ? "Takipçiler"
            : "Takip edilenler"
      }
    >
      {users?.map((user) => (
        <div className="row" key={user.id}>
          <button
            onClick={() => open({ type: "user", id: user.id })}
            className="flex items-center gap-2"
          >
            <Avatar user={user} />
            {user.name}
          </button>
          {user.id !== home.me?.id && (
            <button
              className="accent ml-auto"
              onClick={async () => {
                try {
                  await api("follow/" + user.id, "POST");
                  refresh();
                } catch (e) {
                  toast((e as Error).message);
                }
              }}
            >
              {home.following.includes(user.id) ? "Takibi bırak" : "Takip et"}
            </button>
          )}
        </div>
      ))}
      {!users?.length && <p className="muted">Gösterilecek üye yok.</p>}
      <Pager page={page} set={set} more={users?.length === 20} />
    </Modal>
  );
}
export function Pager({
  page,
  set,
  more,
}: {
  page: number;
  set: (n: number) => void;
  more: boolean;
}) {
  if (!page && !more) return null;
  return (
    <div className="clubActions">
      <button disabled={!page} onClick={() => set(page - 1)}>
        ← Önceki
      </button>
      <span>{page + 1}</span>
      <button disabled={!more} onClick={() => set(page + 1)}>
        Sonraki →
      </button>
    </div>
  );
}
