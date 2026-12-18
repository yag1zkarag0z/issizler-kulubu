import { Pager } from "./member";
import { useState, ReactNode } from "react";
import { ShieldCheck, Search } from "lucide-react";
import {
  Modal,
  Form,
  useData,
  useClub,
  Avatar,
  User,
  Site,
  roleLabels,
  api,
  ago,
} from "./shared";
type Member = User & { until: number | null; banned: boolean };
type Info = {
  settings: Site & { registrationSetting: boolean };
  appeals: {
    id: number;
    name: string;
    message: string;
    created: number;
    permanent: boolean;
  }[];
  removed: { id: number; title?: string; body: string }[];
  tickets: { id: number; name: string; target: number; reason: string }[];
  members: Member[];
  users: number;
  posts: number;
  reports: number;
  history: {
    created: number;
    actor: string;
    target: string;
    reason: string;
    action: string;
  }[];
};
export function Admin({
  children,
  search,
  find,
}: {
  children: ReactNode;
  search: string;
  find: (q: string) => void;
}) {
  const { home, refresh, revision, toast } = useClub();
  const founder = home.me?.role === "founder";
  const manager = founder || home.me?.role === "admin";
  const [term, set] = useState(""),
    [tab, select] = useState(0),
    [target, choose] = useState<Member>();
  const [page, flip] = useState(0);
  const data = useData<Info>(
    "admin?q=" + encodeURIComponent(search) + "&page=" + page,
    revision,
  );
  return (
    <Modal title="Yönetici paneli" wide>
      <div className="adminFigures">
        <span>
          <strong>{data?.users ?? "…"}</strong>Üye
        </span>
        <span>
          <strong>{data?.posts ?? "…"}</strong>Gönderi
        </span>
        <span>
          <strong>{data?.reports ?? "…"}</strong>Açık şikâyet
        </span>
      </div>
      <div className="adminTabs">
        {[
          "Şikâyetler",
          "Üyeler",
          "İşlem geçmişi",
          "Kaldırılanlar",
          ...(manager ? ["İtirazlar", "Kulüp ayarları"] : []),
        ].map((name, i) => (
          <button
            key={name}
            aria-pressed={i === tab}
            onClick={() => {
              select(i);
              set("");
              find("");
              flip(0);
              choose(undefined);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      {!target && tab !== 5 && (
        <form
          className="adminSearch"
          onSubmit={(e) => {
            e.preventDefault();
            find(term);
            flip(0);
          }}
        >
          <input
            placeholder={
              [
                "Şikâyet ara",
                "Takma ad ara",
                "İşlem veya üye ara",
                "Kaldırılan içeriği ara",
                "İtiraz veya üye ara",
              ][tab]
            }
            aria-label={
              [
                "Şikâyet ara",
                "Takma ad ara",
                "İşlem veya üye ara",
                "Kaldırılan içeriği ara",
                "İtiraz veya üye ara",
              ][tab]
            }
            value={term}
            maxLength={80}
            onChange={(e) => set(e.target.value)}
          />
          <button aria-label="Ara">
            <Search size={18} />
          </button>
        </form>
      )}
      {tab === 5 && manager ? (
        data && (
          <SitePanel
            key={data.settings.version}
            site={data.settings}
            founder={founder}
          />
        )
      ) : tab === 4 && manager ? (
        <>
          {data?.appeals.map((item) => (
            <div className="adminLog" key={item.id}>
              <strong>
                @{item.name} · {item.permanent ? "Kalıcı" : "Geçici"}{" "}
                uzaklaştırma
              </strong>
              <small>{ago(item.created)}</small>
              <p>{item.message}</p>
              <Form
                button="Kararı kaydet"
                submit={async (d) => {
                  const accept = d.result === "accept";
                  if (
                    !confirm(
                      accept
                        ? "Üyenin erişimi açılsın mı?"
                        : "İtiraz reddedilsin mi?",
                    )
                  )
                    throw Error("İşlem iptal edildi.");
                  await api("admin/appeals/" + item.id, "POST", {
                    accept,
                    reason: d.reason,
                  });
                  refresh();
                  toast("Karar kaydedildi.");
                }}
              >
                <label>
                  Karar
                  <select name="result" required defaultValue="">
                    <option disabled value="">
                      Seç
                    </option>
                    <option value="accept">Kabul et ve erişimi aç</option>
                    <option value="deny">Reddet</option>
                  </select>
                </label>
                <label>
                  Üyenin göreceği gerekçe
                  <textarea
                    name="reason"
                    required
                    minLength={3}
                    maxLength={250}
                  />
                </label>
              </Form>
            </div>
          ))}
          {data && !data.appeals.length && <p>Bekleyen itiraz yok.</p>}
          <Pager page={page} set={flip} more={data?.appeals.length === 20} />
        </>
      ) : tab === 0 ? (
        <>
          {data?.tickets.map((t) => (
            <div className="stack mb-6" key={t.id}>
              <h3>Üye bildirimi · @{t.name}</h3>
              <p>{t.reason}</p>
              <div className="clubActions">
                {[
                  ["dismiss", "Reddet"],
                  ["warn", "Üyeyi uyar"],
                  ["week", "7 gün uzaklaştır"],
                ].map(([action, label]) => (
                  <button
                    key={action}
                    className="secondary"
                    onClick={async () => {
                      if (
                        action === "week" &&
                        !confirm("Üye 7 gün uzaklaştırılsın mı?")
                      )
                        return;
                      try {
                        await api(
                          "tickets/" + t.id + "?action=" + action,
                          "POST",
                        );
                        refresh();
                      } catch (e) {
                        toast((e as Error).message);
                      }
                    }}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <Pager page={page} set={flip} more={data?.tickets.length === 20} />
          {children}
        </>
      ) : tab === 3 ? (
        <>
          {data?.removed.map((item) => (
            <div className="stack mb-6" key={item.id}>
              <strong>
                #{item.id} {item.title}
              </strong>
              <p>{item.body}</p>
              <button
                className="secondary"
                onClick={async () => {
                  if (
                    !confirm(
                      "İçerik ve bu işlemle gizlenen yanıtlar geri getirilsin mi? Hesap cezası değişmez.",
                    )
                  )
                    return;
                  try {
                    await api("admin/restore/" + item.id, "POST");
                    refresh();
                    toast("İçerik geri getirildi.");
                  } catch (e) {
                    toast((e as Error).message);
                  }
                }}
              >
                İçeriği geri getir
              </button>
            </div>
          ))}
          <Pager page={page} set={flip} more={data?.removed.length === 20} />
          {!data?.removed.length && <p>Geri alınabilecek içerik yok.</p>}
        </>
      ) : tab === 2 ? (
        <>
          {data?.history.map((item, i) => (
            <div className="adminLog" key={i}>
              <b>{item.action}</b>
              <small>
                {item.actor} → {item.target} · {ago(item.created)}
              </small>
              <p>{item.reason}</p>
            </div>
          ))}
          <Pager page={page} set={flip} more={data?.history.length === 50} />
          {!data?.history.length && <p>Henüz işlem yok.</p>}
        </>
      ) : target ? (
        <div className="stack">
          <button
            type="button"
            className="accent"
            onClick={() => choose(undefined)}
          >
            ← Üyelere dön
          </button>
          <h3>
            @{target.name} · {roleLabels[target.role ?? "member"]}
          </h3>
          {founder && !target.banned && !target.until && (
            <Form
              button="Rolü güncelle"
              submit={async (d) => {
                if (
                  !confirm(
                    "@" +
                      target.name +
                      " için rol değiştirilsin mi? Mevcut oturumları kapanacak.",
                  )
                )
                  throw Error("İşlem iptal edildi.");
                await api("admin/roles/" + target.id, "PUT", d);
                choose(undefined);
                refresh();
                toast("Rol güncellendi.");
              }}
            >
              <label>
                Yeni rol
                <select name="role" defaultValue={target.role}>
                  <option value="member">Üye</option>
                  <option value="moderator">Moderatör</option>
                  <option value="admin">Admin</option>
                </select>
              </label>
              <label>
                Değişiklik gerekçesi
                <input name="reason" required minLength={3} maxLength={250} />
              </label>
            </Form>
          )}
          {!target.mod && (
            <Form
              button="İşlemi uygula"
              submit={async (d) => {
                if (!confirm(target.name + " için bu işlem uygulansın mı?"))
                  throw Error("İşlem iptal edildi.");
                await api("admin/" + target.id, "POST", {
                  days: Number(d.days),
                  reason: d.reason,
                });
                choose(undefined);
                refresh();
                toast("Üyelik durumu güncellendi.");
              }}
            >
              <h3>Hesap erişimi</h3>
              <label>
                İşlem
                <select name="days">
                  {(target.banned || target.until) && (
                    <option value="0">Erişimi geri aç</option>
                  )}
                  <option value="1">1 gün uzaklaştır</option>
                  <option value="7">7 gün uzaklaştır</option>
                  <option value="30">30 gün uzaklaştır</option>
                  {manager && (
                    <option value="-1">Kalıcı olarak uzaklaştır</option>
                  )}
                </select>
              </label>
              <label>
                Gerekçe
                <textarea
                  name="reason"
                  minLength={3}
                  maxLength={250}
                  required
                />
              </label>
            </Form>
          )}
        </div>
      ) : (
        <>
          {data?.members.map((m) => (
            <button
              key={m.id}
              className="row"
              disabled={
                m.role === "founder" ||
                (m.mod && !founder) ||
                (m.banned && !manager)
              }
              onClick={() => choose(m)}
            >
              <Avatar user={m} />
              <span>
                {m.name}
                <small>
                  {m.mod
                    ? roleLabels[m.role ?? "moderator"]
                    : m.banned
                      ? "Kalıcı uzaklaştırma"
                      : m.until
                        ? "Bitiş · " +
                          new Date(m.until * 1000).toLocaleString("tr-TR")
                        : "Aktif"}
                </small>
              </span>
              {m.mod && (!founder || m.role === "founder") ? (
                <ShieldCheck size={18} />
              ) : (
                <b className="accent">Yönet</b>
              )}
            </button>
          ))}
          <Pager page={page} set={flip} more={data?.members.length === 40} />
          {!data?.members.length && <p>Üye bulunamadı.</p>}
        </>
      )}
    </Modal>
  );
}

function SitePanel({
  site,
  founder,
}: {
  site: Info["settings"];
  founder: boolean;
}) {
  const { refresh, toast } = useClub();
  return (
    <Form
      button="Ayarları kaydet"
      submit={async (d) => {
        const maintenance = founder ? !!d.maintenance : site.maintenance;
        const registrations = founder
          ? !!d.registrations
          : site.registrationSetting;
        if (
          (maintenance !== site.maintenance ||
            registrations !== site.registrationSetting) &&
          !confirm("Kayıt veya bakım ayarı tüm topluluk için değiştirilsin mi?")
        )
          throw Error("İşlem iptal edildi.");
        await api("admin/settings", "PUT", {
          version: site.version,
          announcement: d.announcement,
          maintenance,
          registrations,
        });
        refresh();
        toast("Kulüp ayarları güncellendi.");
      }}
    >
      <label>
        Kulüp duyurusu
        <textarea
          rows={4}
          name="announcement"
          maxLength={500}
          defaultValue={site.announcement}
          placeholder="Akışın üstünde herkese görünür."
        />
      </label>
      <small>Duyuruyu kaldırmak için alanı boş bırakıp kaydet.</small>
      {founder && (
        <>
          <label className="check">
            <input
              type="checkbox"
              name="registrations"
              defaultChecked={site.registrationSetting}
            />
            Yeni üyeliklere izin ver
          </label>
          <label className="check">
            <input
              type="checkbox"
              name="maintenance"
              defaultChecked={site.maintenance}
            />
            Bakım modunu aç
          </label>
          <small>
            Bakımda üyeler akışı okuyabilir. Yeni kayıtlar ve üyelerin
            paylaşımları durur. Bakım bittiğinde kayıt tercihin yeniden
            uygulanır.
          </small>
        </>
      )}
    </Form>
  );
}
