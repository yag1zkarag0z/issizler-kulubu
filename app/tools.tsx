import { Pulse } from "./daily";
import { useState } from "react";
import { Trends } from "./trends";
import { ChevronRight } from "lucide-react";
import {
  api,
  cats,
  useClub,
  useData,
  Modal,
  Form,
  Popup,
  Avatar,
  User,
} from "./shared";

type Insights = {
  reviews: { name: string; count: number; rating: number }[];
  hasSalary: boolean;
  cities: Record<string, number>;
  summary: { found: number; jobs: number; members: number; posts: number };
  peers: User[];
  times: Record<string, number>;
  sectors: Record<string, number>;
  salaries: { job: string; sector: string; amount: number }[];
};
function Explore() {
  const { revision, refresh, toast, open, secure, home, go } = useClub();
  const data = useData<Insights>("insights", revision);
  const [tab, choose] = useState(-2);
  return (
    <Modal title="Keşfet" wide>
      <div className="choices">
        <button
          className={tab === -2 ? "primary" : "secondary"}
          onClick={() => choose(-2)}
        >
          Gündem
        </button>
        <button
          className={tab === -1 ? "primary" : "secondary"}
          onClick={() => choose(-1)}
        >
          Konular
        </button>
        {["Maaşlar", "Şirketler", "Sektörler", "Benzer üyeler"].map((s, i) => (
          <button
            key={s}
            onClick={() => choose(i)}
            className={tab === i ? "primary" : "secondary"}
          >
            {s}
          </button>
        ))}
      </div>
      {tab === -2 && data && (
        <>
          <button
            className="dailyEntry"
            onClick={() => open({ type: "daily" })}
          >
            Bugün kulüpte <ChevronRight size={17} />
          </button>
          <Pulse />
          <div className="weekPanel">
            <h3>Kulüpte son 7 gün</h3>
            <div className="adminFigures">
              <span>
                <strong>{data.summary.members}</strong>Yeni üye
              </span>
              <span>
                <strong>{data.summary.posts}</strong>Gönderi
              </span>
              <span>
                <strong>{data.summary.jobs}</strong>İş bulan
              </span>
            </div>
            <p>Şu anda “İş buldum” diyen {data.summary.found} üye var.</p>
          </div>
          <div className="activityTabs">
            <button onClick={() => go({ category: 2, sort: "new" })}>
              Mülakat soruları
            </button>
            <button onClick={() => go({ category: 7, sort: "new" })}>
              Referanslar
            </button>
            <button onClick={() => go({ category: 12, sort: "new" })}>
              İş buldum!
            </button>
          </div>
        </>
      )}
      {tab === -2 && <Trends />}
      {tab === -1 && (
        <div className="exploreTopics">
          {cats.map(([name, Icon, color], i) => (
            <button
              key={name}
              className="row"
              onClick={() => go({ category: i })}
            >
              <Icon size={19} style={{ color }} />
              <span>{name}</span>
              <ChevronRight size={15} />
            </button>
          ))}
        </div>
      )}
      {data &&
        [
          <div key={0}>
            <button
              className="accent mb-4"
              onClick={() => secure(() => choose(4))}
            >
              + Anonim maaş paylaş
            </button>
            {data.hasSalary && (
              <button
                className="danger ml-4"
                onClick={async () => {
                  if (!confirm("Maaş kaydın silinsin mi?")) return;
                  try {
                    await api("salaries", "DELETE");
                    refresh();
                    toast("Maaş kaydın silindi.");
                  } catch (e) {
                    toast((e as Error).message);
                  }
                }}
              >
                Maaşımı sil
              </button>
            )}
            {data.salaries.map((s, i) => (
              <div className="row" key={i}>
                <span>
                  {s.job}
                  <small>{s.sector}</small>
                </span>
                <b>{s.amount.toLocaleString("tr-TR")} ₺</b>
              </div>
            ))}
            {!data.salaries.length && "Henüz maaş paylaşılmadı."}
          </div>,
          <div key={1}>
            <h3>Şirket puanları</h3>
            {data.reviews.map((r) => (
              <button
                className="row"
                key={r.name}
                onClick={() => go({ board: "review", q: r.name, sort: "new" })}
              >
                <span>
                  {r.name}
                  <small>{r.count} değerlendirme</small>
                </span>
                <b className="accent">★ {r.rating.toFixed(1)} / 5</b>
              </button>
            ))}
            {!data.reviews.length && (
              <p className="muted my-3">Henüz değerlendirme yok.</p>
            )}
            <button
              className="accent mt-4"
              onClick={() => go({ board: "review", sort: "new" })}
            >
              Tüm şirket yorumları →
            </button>
          </div>,
          <div key={2}>
            {Object.entries(data.cities).length > 0 && (
              <>
                <h3>Şehirler</h3>
                {Object.entries(data.cities).map(([k, v]) => (
                  <div className="row" key={k}>
                    {k} · {v} üye
                  </div>
                ))}
              </>
            )}
            <h3>Sektörler</h3>
            {Object.entries(data.sectors).map(([k, v]) => (
              <div key={k} className="row">
                <span>{k}</span>
                {v} üye
              </div>
            ))}
          </div>,
          <div key={3}>
            <button
              className="accent mb-4"
              onClick={() =>
                secure(() => open({ type: "suggestions", id: home.me?.id }))
              }
            >
              Takip önerileri →
            </button>
            {data.peers.map((u) => (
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
              </button>
            ))}
            {!data.peers.length && (
              <p>
                Henüz eşleşme yok. Profilinde meslek ve sektör bilgilerini
                doldurabilirsin.
              </p>
            )}
          </div>,
          <Form
            key={4}
            button="Anonim paylaş"
            submit={async (d) => {
              await api("salaries", "POST", { ...d, amount: +d.amount });
              refresh();
              choose(0);
              toast("Maaş bilgisi güncellendi.");
            }}
          >
            <label>
              Meslek
              <input name="job" defaultValue={home.me?.job} required />
            </label>
            <label>
              Sektör
              <input name="sector" defaultValue={home.me?.sector} required />
            </label>
            <label>
              Aylık net maaş (₺)
              <input type="number" min={1} name="amount" required />
            </label>
            <small>Önceki maaş kaydının yerini alır. İsim gösterilmez.</small>
          </Form>,
        ][tab]}
      <button className="secondary mt-5" onClick={() => go({ category: 12 })}>
        Başarı hikâyeleri →
      </button>
    </Modal>
  );
}
export function Tools({ p }: { p: Popup }) {
  return p.type === "explore" ? <Explore /> : null;
}
