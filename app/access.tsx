import { useBotCheck } from "./bot-check";
import { SettingsLinks } from "./member";
import { useState } from "react";
import { KeyRound, ShieldCheck, BellOff, UserRoundX } from "lucide-react";
import { api, Form, Modal, useClub, Avatar, User, useData } from "./shared";

function Password({ current = false }: { current?: boolean }) {
  return (
    <label>
      {current ? "Mevcut şifre" : "Yeni şifre"}
      <input
        type="password"
        required
        minLength={8}
        maxLength={128}
        name={current ? "current" : "password"}
        autoComplete={current ? "current-password" : "new-password"}
        placeholder="En az 8 karakter"
      />
    </label>
  );
}
export function Trap() {
  return (
    <div className="botTrap" aria-hidden="true">
      <label>
        Web sitesi
        <input tabIndex={-1} autoComplete="off" name="website" />
      </label>
    </div>
  );
}
type Challenge = { pending?: boolean; local?: boolean };
export function Account({ mode }: { mode: string }) {
  const { home, open, refresh, toast } = useClub();
  const [pending, setPending] = useState<{
    data: Record<string, string>;
    local?: boolean;
  }>();
  const [resending, busy] = useState(false);
  const register = mode === "register",
    forgot = mode === "forgot";
  const check = useBotCheck(mode);
  const url = forgot ? "access/forgot" : "auth/" + mode;
  function done() {
    refresh();
    open(null);
    toast(register ? "Kulübe hoş geldin!" : "Tekrar hoş geldin!");
  }
  if (pending)
    return (
      <Modal title={forgot ? "Şifreni sıfırla" : "E-postanı doğrula"}>
        <Form
          button={forgot ? "Şifreyi sıfırla" : "Doğrula ve giriş yap"}
          submit={async (d) => {
            if (forgot) {
              await api("access/reset", "POST", {
                email: pending.data.email,
                ...check.proof(),
                ...d,
              });
              refresh();
              open({ type: "login" });
              toast("Şifren değişti. Yeni şifrenle giriş yap.");
            } else {
              await api(url, "POST", {
                ...pending.data,
                ...d,
                ...check.proof(),
              });
              done();
            }
          }}
        >
          <p>
            {forgot
              ? "Kayıtlı bir hesap varsa sıfırlama kodunu gönderdik."
              : "Doğrulama kodunu gönderdik."}{" "}
            <b>{pending.data.email}</b>
          </p>
          {pending.local && (
            <small className="localMail">
              Yerel deneme · Kodu sunucudaki data/mailbox klasöründe,{" "}
              {forgot ? "reset" : "verify"} ile başlayan son dosyada
              bulabilirsin.
            </small>
          )}
          <label>
            Doğrulama kodu
            <input
              autoFocus
              name="code"
              autoComplete="one-time-code"
              placeholder="8 haneli kod"
              inputMode="numeric"
              pattern="[0-9]{8}"
              required
              maxLength={8}
            />
            <small>Kod 10 dakika geçerli.</small>
          </label>
          {forgot && <Password />}
          {check.widget}
        </Form>
        <div className="clubActions">
          <button
            className="accent"
            disabled={resending}
            onClick={async () => {
              busy(true);
              try {
                await api(url, "POST", { ...pending.data, ...check.proof() });
                toast("Son bir dakikada gelen kodu kullanabilirsin.");
              } catch (e) {
                toast((e as Error).message);
              } finally {
                busy(false);
              }
            }}
          >
            Tekrar kod iste
          </button>
          <button onClick={() => setPending(undefined)}>Geri dön</button>
        </div>
      </Modal>
    );
  return (
    <Modal
      title={
        register ? "Kulübe katıl" : forgot ? "Şifremi unuttum" : "Giriş yap"
      }
    >
      {home.google && !forgot && (
        <a className="secondary mb-4 w-full" href="/api/google">
          Google ile devam et
        </a>
      )}
      {home.cognito ? (
        <div className="stack">
          <a className="secondary" href="/api/oauth?google=true">
            Google ile devam et
          </a>
          <a className="primary" href="/api/oauth">
            E-posta ile devam et
          </a>
        </div>
      ) : (
        <Form
          button={register ? "Üye Ol" : forgot ? "Kod gönder" : "Giriş Yap"}
          submit={async (data) => {
            const result = await api<Challenge>(url, "POST", {
              ...data,
              ...check.proof(),
            });
            if (result.pending) setPending({ data, local: result.local });
            else done();
          }}
        >
          <Trap />
          {home.emailAvailable === false && (register || forgot) && (
            <p role="status">
              E-posta gönderimi henüz açık değil. Kod gerektiren işlemler şu
              anda kullanılamıyor.
            </p>
          )}
          {register && (
            <label>
              Takma ad
              <input
                autoFocus
                name="name"
                placeholder="örn. kahvesizolmaz"
                minLength={3}
                maxLength={24}
                required
              />
              <small>3–24 karakter · a-z, 0-9, nokta veya alt çizgi</small>
            </label>
          )}
          <label>
            E-posta
            <input
              autoFocus={!register}
              type="email"
              name="email"
              autoComplete="email"
              required
            />
          </label>
          {!forgot && (
            <label>
              Şifre
              <input
                type="password"
                name="password"
                minLength={8}
                maxLength={128}
                required
                placeholder="En az 8 karakter"
                autoComplete={register ? "new-password" : "current-password"}
              />
            </label>
          )}
          {!register && !forgot && (
            <button
              type="button"
              className="accent text-right"
              onClick={() => open({ type: "forgot" })}
            >
              Şifremi unuttum
            </button>
          )}
          {check.widget}
        </Form>
      )}
      <button
        className="muted mt-4 w-full"
        type="button"
        onClick={() => open({ type: "about" })}
      >
        Kurallar, gizlilik ve itiraz
      </button>
      {home.site?.registrations === false && !forgot ? (
        <p className="muted mt-4">
          Yeni üyelikler geçici olarak kapalı. Mevcut hesabınla giriş
          yapabilirsin.
        </p>
      ) : (
        <p className="text-center mt-5">
          {forgot
            ? ""
            : register
              ? "Zaten üye misin? "
              : "Henüz üye değil misin? "}
          <button
            className="accent"
            onClick={() =>
              open({ type: register || forgot ? "login" : "register" })
            }
          >
            {register || forgot ? "Giriş yap" : "Üye ol"}
          </button>
        </p>
      )}
    </Modal>
  );
}

export function UserFilter({ user }: { user: User }) {
  const { secure, open, refresh, toast } = useClub();
  const change = (mode: string) =>
    secure(async () => {
      if (
        mode === "block" &&
        !confirm(
          user.name +
            " engellensin mi? Karşılıklı takipler kaldırılır ve birbirinizin profilini ve gönderilerini göremezsiniz.",
        )
      )
        return;
      try {
        await api("filters/" + user.id + "?mode=" + mode, "PUT");
        if (mode === "block") open(null);
        refresh();
        toast(
          mode === "block"
            ? "Kullanıcı engellendi."
            : mode === "mute"
              ? "Kullanıcı sessize alındı."
              : "Sessize alma kaldırıldı.",
        );
      } catch (e) {
        toast((e as Error).message);
      }
    });
  return (
    <>
      <button
        className="secondary"
        onClick={() => change(user.muted ? "clear" : "mute")}
      >
        <BellOff size={16} />
        {user.muted ? "Sesi aç" : "Sessize al"}
      </button>
      <button className="secondary danger" onClick={() => change("block")}>
        <UserRoundX size={16} />
        Engelle
      </button>
    </>
  );
}

export function Security() {
  const { home, revision, refresh, toast } = useClub();
  const list = useData<(User & { mode: string })[]>("filters", revision);
  const [edit, set] = useState(false);
  return (
    <Modal title="Güvenlik ve gizlilik">
      <SettingsLinks />
      {home.localPassword && (
        <>
          <button className="row" onClick={() => set(!edit)}>
            <KeyRound size={18} /> Şifre değiştir
          </button>
          {edit && (
            <Form
              button="Yeni şifreyi kaydet"
              submit={async (d) => {
                await api("access/change", "POST", d);
                set(false);
                toast("Şifren değişti. Diğer oturumlar kapatıldı.");
              }}
            >
              <Password current />
              <Password />
            </Form>
          )}
        </>
      )}
      <h3 className="mt-5 mb-3 flex gap-2 items-center">
        <ShieldCheck size={19} />
        Engellenen ve sessize alınanlar
      </h3>
      <p className="muted mb-3">
        Sessize aldığın üyelerin gönderileri ve bildirimleri gizlenir. Engelleme
        profillerin karşılıklı görünürlüğünü ve takibi kapatır. Yazarın
        kimliğini korumak için anonim paylaşımlar bu filtrelerin dışında kalır.
        Herkese açık içerikler oturum açmadan okunabilir.
      </p>
      {list?.map((x) => (
        <div className="row" key={x.id}>
          <Avatar user={x} />
          <span>
            {x.name}
            <small>{x.mode === "mute" ? "Sessizde" : "Engellendi"}</small>
          </span>
          <button
            className="accent"
            onClick={async () => {
              try {
                await api("filters/" + x.id + "?mode=clear", "PUT");
                refresh();
                toast("Kısıtlama kaldırıldı.");
              } catch (e) {
                toast((e as Error).message);
              }
            }}
          >
            {x.mode === "mute" ? "Sesi aç" : "Engeli kaldır"}
          </button>
        </div>
      ))}
      {list?.length === 0 && <p>Henüz kısıtladığın bir üye yok.</p>}
    </Modal>
  );
}

export function AppealForm() {
  const [version, update] = useState(0);
  const status = useData<{
    until: number | null;
    sent: boolean;
    denial: string | null;
  }>("appeal", version);
  return (
    <Modal title="Uzaklaştırmaya itiraz">
      {!status ? (
        <p>Yükleniyor…</p>
      ) : (
        <div className="stack">
          <p>
            Hesabın{" "}
            {status.until
              ? new Date(status.until * 1000).toLocaleString("tr-TR") +
                " tarihine kadar"
              : "süresiz olarak"}{" "}
            askıya alındı.
          </p>
          {status.denial ? (
            <p>İtirazın reddedildi. {status.denial}</p>
          ) : status.sent ? (
            <p role="status">
              İtirazın incelemede. Sonucu tekrar giriş yaparak öğrenebilirsin.
            </p>
          ) : (
            <Form
              button="İtirazı gönder"
              submit={async (d) => {
                await api("appeal", "POST", d);
                update((x) => x + 1);
              }}
            >
              <label>
                Kararın neden tekrar incelenmesini istiyorsun?
                <textarea
                  name="message"
                  rows={5}
                  required
                  minLength={10}
                  maxLength={1000}
                />
              </label>
              <small>
                Bu karar için bir kez itiraz edebilirsin. Şifre, kimlik veya
                iletişim bilgilerini ekleme.
              </small>
            </Form>
          )}
        </div>
      )}
    </Modal>
  );
}
