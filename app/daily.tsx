import {
  Activity,
  ArrowUpRight,
  ChevronRight,
  MessagesSquare,
  MailOpen,
  BriefcaseBusiness,
  PartyPopper,
  VenetianMask,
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
      <h2>
        <Activity size={20} />
        Kulübün Nabzı
      </h2>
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
        <div>
          <dt>Ort. işsizlik süresi</dt>
          <dd>{club.average == null ? "—" : club.average + " gün"}</dd>
        </div>
      </dl>
      <small>
        {club.average == null
          ? "Ortalama için en az 5 açık sayaç gerekiyor."
          : "Süre ve iş bulma verileri açık profillerden."}
      </small>
      <button onClick={() => go({ category: 12, sort: "new" })}>
        <PartyPopper size={17} /> İş Buldum Duvarı <ChevronRight size={16} />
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
        <MessagesSquare size={18} />
        <span>
          <strong>Günün Tartışması</strong>
          {home.club.discussion.text}
        </span>
      </button>
      <button
        onClick={() => open({ type: "daily" })}
        aria-label="Bugün kulüpte"
      >
        Tümü <ChevronRight size={15} />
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
              : "Bugün duvar boş. İlk ret mailini anonim paylaş."}
          </span>
          <ChevronRight />
        </button>
        <button onClick={() => go({ board: "confession", sort: "new" })}>
          <VenetianMask />
          <span>
            <strong>{boards.confession}</strong>İçinde kalanları anonim anlat.
          </span>
          <ChevronRight />
        </button>
        <button onClick={() => go({ category: 12, sort: "new" })}>
          <PartyPopper />
          <span>
            <strong>İş Buldum Duvarı</strong>İşe girenlerin hikâyelerini oku.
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
      confession: "İlk itirafını anonim paylaşabilirsin.",
      discussion: "Bugünün tartışmasını ilk sen başlat.",
      interview: "Bu haftanın sorusunu ilk sen yanıtla.",
    }[feed.board];
  return (
    <>
      {feed.category === 12
        ? "İlk iş bulma hikâyesini sen paylaş."
        : "Henüz gönderi yok. İlk sözü sen al."}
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
