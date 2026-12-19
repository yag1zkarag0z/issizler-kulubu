import {
  ArrowUpRight,
  ChevronRight,
  MessagesSquare,
  MailOpen,
  BriefcaseBusiness,
  CircleCheck,
  EyeOff,
  X,
} from "lucide-react";
import { useState } from "react";
import { boards } from "./club";
import { Avatar, Modal, useClub, useData, User, Feed } from "./shared";

export function Pulse() {
  const { home, go } = useClub();
  const { stats, club } = home;
  if (!club) return null;
  return (
    <section className="panel clubPulse">
      <h2>Topluluk</h2>
      <dl>
        <div>
          <dt>Üye</dt>
          <dd>{stats[0].toLocaleString("tr-TR")}</dd>
        </div>
        <div>
          <dt>
            <b className="online" />
            Son 5 dk aktif
          </dt>
          <dd>{stats[2].toLocaleString("tr-TR")}</dd>
        </div>
        <div>
          <dt>Bu hafta iş bulan</dt>
          <dd>{club.jobs}</dd>
        </div>
        {club.average != null && (
          <div>
            <dt>Ort. iş arama süresi</dt>
            <dd>{club.average} gün</dd>
          </div>
        )}
      </dl>
      <button onClick={() => go({ category: 12, sort: "new" })}>
        <CircleCheck size={17} /> İş bulanlar <ChevronRight size={16} />
      </button>
    </section>
  );
}

export function DailyLink() {
  const { home, open, go } = useClub();
  if (!home.club) return null;
  return (
    <div className="dailyLink">
      <button onClick={() => go({ board: "discussion", sort: "new" })}>
        <span>
          <strong>Günün sorusu</strong>
          {home.club.discussion.text}
        </span>
      </button>
      <button
        onClick={() => open({ type: "daily" })}
        aria-label="Bugün kulüpte"
      >
        Diğerleri <ChevronRight size={15} />
      </button>
    </div>
  );
}
export function Daily() {
  const {
    home: { club },
    go,
    open,
  } = useClub();
  return (
    <Modal title="Bugün kulüpte">
      <div className="dailyList">
        {(["discussion", "interview"] as const).map((kind) => (
          <button key={kind} onClick={() => go({ board: kind, sort: "new" })}>
            {kind === "discussion" ? <MessagesSquare /> : <BriefcaseBusiness />}
            <span>
              <strong>{boards[kind]}</strong>
              {club?.[kind].text}
            </span>
            <ChevronRight />
          </button>
        ))}
        <button
          onClick={() =>
            club?.rejection
              ? open({ type: "thread", id: club.rejection.id })
              : go({ board: "rejection", sort: "new" })
          }
        >
          <MailOpen />
          <span>
            <strong>Bugünün Ret Maili</strong>
            {club?.rejection
              ? "“" + club.rejection.text + "”"
              : "Bugün henüz paylaşım yok."}
          </span>
          <ChevronRight />
        </button>
        <button onClick={() => go({ board: "confession", sort: "new" })}>
          <EyeOff />
          <span>
            <strong>{boards.confession}</strong>Anonim gönderileri gör.
          </span>
          <ChevronRight />
        </button>
        <button onClick={() => go({ category: 12, sort: "new" })}>
          <CircleCheck />
          <span>
            <strong>İş bulanlar</strong>İşe girenlerin hikâyelerini oku.
          </span>
          <ChevronRight />
        </button>
      </div>
      <Pulse />
    </Modal>
  );
}

export function Suggestions({ id }: { id: number }) {
  const { open } = useClub();
  const [hidden, hide] = useState(() => {
    try {
      return sessionStorage.getItem("skipPeers:" + id) === "1";
    } catch {
      return false;
    }
  });
  const people = useData<User[]>(
    hidden ? "" : "network/" + id + "?kind=suggestions",
  );
  if (hidden || !people?.length) return null;
  return (
    <div className="suggestionBar">
      <button onClick={() => open({ type: "suggestions", id })}>
        <span>
          {people.slice(0, 3).map((person) => (
            <Avatar key={person.id} user={person} size={26} />
          ))}
        </span>
        Takip önerilerini gör <ArrowUpRight size={15} />
      </button>
      <button
        aria-label="Önerileri gizle"
        onClick={() => {
          hide(true);
          try {
            sessionStorage.setItem("skipPeers:" + id, "1");
          } catch {}
        }}
      >
        <X size={16} />
      </button>
    </div>
  );
}
export function EmptyFeed({ feed }: { feed: Feed }) {
  const { go, home, open, secure } = useClub();
  if (feed.q || feed.period)
    return (
      <>
        Eşleşen gönderi bulunamadı.
        <button className="secondary" onClick={() => go({ board: feed.board })}>
          Aramayı ve filtreleri temizle
        </button>
      </>
    );
  if (feed.scope === "saved")
    return (
      <>
        Daha sonra okumak istediklerini gönderinin altındaki yer imiyle kaydet.
        <button className="secondary" onClick={() => go()}>
          Akışa dön
        </button>
      </>
    );
  if (feed.scope === "following")
    return (
      <>
        Takip ettiğin kişilerin gönderileri burada görünecek.
        <button
          className="secondary"
          onClick={() =>
            secure(() => open({ type: "suggestions", id: home.me?.id }))
          }
        >
          Takip önerileri
        </button>
      </>
    );
  if (feed.board)
    return {
      review: "Henüz değerlendirme yok. İlk şirket yorumunu sen yaz.",
      rejection: "Henüz ret maili paylaşılmadı.",
      confession: "Henüz anonim gönderi yok.",
      discussion: "Bu soruya henüz yanıt verilmedi.",
      interview: "Bu soruya henüz yanıt verilmedi.",
    }[feed.board];
  return (
    <>
      {feed.category === 12
        ? "Henüz iş bulma hikâyesi paylaşılmadı."
        : "Henüz gönderi yok."}
      <button
        className="secondary"
        onClick={() =>
          secure(() =>
            open({ type: "create", category: Math.max(0, feed.category) }),
          )
        }
      >
        {feed.category === 12 ? "Hikâyeni yaz" : "Gönderi yaz"}
      </button>
    </>
  );
}
