import { useState } from "react";
import {
  CalendarDays,
  PartyPopper,
  ArrowRight,
  Star,
  LockKeyhole,
  MailOpen,
  Building2,
  Search,
} from "lucide-react";
import { api, Form, Modal, useClub, User, Post } from "./shared";
import { Trap } from "./access";

export const boards = {
  rejection: "Ret maili duvarı",
  review: "Şirket değerlendirmeleri",
};
export type BoardKey = keyof typeof boards;

export function Counter({ user, mine }: { user: User; mine: boolean }) {
  const { open, refresh, toast } = useClub();
  const [busy, set] = useState(false);
  const status = async () => {
    if (
      busy ||
      !confirm(
        user.employed
          ? "Yeni bir arama başlatılsın mı? Sayaç ve mülakat sayısı sıfırlanır."
          : "Durumunu “İş buldum” olarak güncelleyelim mi? Sayaç bugün durur.",
      )
    )
      return;
    set(true);
    try {
      await api("career/" + (user.employed ? "restart" : "found"), "POST");
      refresh();
      toast(
        user.employed
          ? "Yeni sayaç başladı."
          : "Tebrikler! Durumun güncellendi.",
      );
    } catch (e) {
      toast((e as Error).message);
    } finally {
      set(false);
    }
  };
  if (!mine && !user.employed && user.days == null && !user.badges?.length)
    return null;
  return (
    <section className="counterBox">
      <div className="counterTitle">
        {user.employed ? <PartyPopper /> : <CalendarDays />}
        <div>
          <strong>
            {user.employed
              ? user.workingOnEntry
                ? mine
                  ? "Çalışıyorum"
                  : "Çalışıyor"
                : mine
                  ? "İş buldum"
                  : "İş buldu"
              : user.days != null
                ? user.days === 0
                  ? mine
                    ? "Bugün iş aramaya başladım"
                    : "Bugün iş aramaya başladı"
                  : user.days +
                    (mine ? " gündür iş arıyorum" : " gündür iş arıyor")
                : mine
                  ? "İşsizlik sayacı"
                  : "Rozetler"}
          </strong>
          {user.employed && user.days != null ? (
            <small>Arama süresi · {user.days} gün</small>
          ) : mine && !user.employed && user.days == null ? (
            <small>Başlangıç tarihi seçerek sayacını başlat.</small>
          ) : null}
        </div>
      </div>
      {!!user.badges?.length && (
        <div className="clubBadges">
          {user.badges.map((b) => (
            <span key={b}>{b}</span>
          ))}
        </div>
      )}
      {mine && (
        <div className="clubActions">
          <button
            className="secondary"
            onClick={() => open({ type: "career" })}
          >
            Sayaç ve rozetler
          </button>
          <button disabled={busy} className="primary" onClick={status}>
            {user.employed ? "Yeniden iş arıyorum" : "İş buldum"}
          </button>
        </div>
      )}
    </section>
  );
}

export function Career() {
  const { home, open, refresh, toast } = useClub();
  const me = home.me;
  if (!me) return null;
  const today = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Europe/Istanbul",
  }).format(new Date());
  return (
    <Modal title="Sayaç ve rozetler">
      <Form
        button="Kaydet"
        submit={async (d) => {
          await api("career", "PUT", {
            start: d.start || null,
            graduate: !!d.graduate,
            interviews: Number(d.interviews),
          });
          refresh();
          open({ type: "user", id: me.id });
          toast("Profilin güncellendi.");
        }}
      >
        <label>
          İşsiz kaldığın tarih
          <input
            name="start"
            type="date"
            min="1950-01-01"
            max={today}
            defaultValue={me.start || ""}
          />
          <small>
            Boş bırakırsan sayaç görünmez. 100. günde “100 gün” rozeti
            kazanırsın.
          </small>
        </label>
        <label>
          Mülakat sayısı
          <input
            type="number"
            name="interviews"
            min="0"
            max="10000"
            defaultValue={me.interviews ?? 0}
            required
          />
          <small>10 mülakatta “Mülakat gazisi” rozeti açılır.</small>
        </label>
        <label className="check">
          <input type="checkbox" name="graduate" defaultChecked={me.graduate} />
          Yeni mezunum
        </label>
        <small>
          Gün sayısı, iş durumun ve rozetlerinin görünürlüğünü{" "}
          <button
            type="button"
            className="accent"
            onClick={() => open({ type: "settings" })}
          >
            gizlilik ayarlarından
          </button>{" "}
          seçebilirsin. Tarih ve mülakat sayısı yalnızca sana gösterilir.
        </small>
      </Form>
    </Modal>
  );
}

export function BoardHeader({
  board,
  query,
  search,
}: {
  board: BoardKey;
  query: string;
  search: (q: string) => void;
}) {
  const { open, secure } = useClub();
  const review = board === "review";
  const [term, set] = useState(query);
  return (
    <section className="boardIntro">
      <div>
        {review ? <Building2 /> : <MailOpen />}
        <p>
          {review
            ? "Mülakat ve çalışma deneyimlerini anonim olarak paylaş."
            : "Aldığın ret yanıtını kişisel bilgileri çıkararak anonim paylaş."}
        </p>
      </div>
      <div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            search(term.trim());
          }}
        >
          <button aria-label="Ara">
            <Search size={17} />
          </button>
          <input
            type="search"
            placeholder={review ? "Şirket ara" : "Duvarda ara"}
            aria-label={review ? "Şirket ara" : "Duvarda ara"}
            value={term}
            maxLength={80}
            onChange={(e) => {
              set(e.target.value);
              if (!e.target.value) search("");
            }}
          />
        </form>
        <button
          className="primary"
          onClick={() => secure(() => open({ type: board }))}
        >
          {review ? "Şirketi değerlendir" : "Ret maili ekle"}
          <ArrowRight size={16} />
        </button>
      </div>
    </section>
  );
}

export function BoardForm({ board }: { board: BoardKey }) {
  const review = board === "review";
  const { go, refresh, toast } = useClub();
  const [rating, set] = useState(0);
  return (
    <Modal title={review ? "Şirketi değerlendir" : "Ret maili ekle"} wide>
      <Form
        button="Anonim paylaş"
        submit={async (d) => {
          if (review && !rating) throw Error("Şirket için bir puan seç.");
          await api("posts", "POST", {
            ...d,
            anon: true,
            board,
            rating: review ? rating : undefined,
          });
          go({ board, sort: "new" });
          refresh();
          toast("Anonim olarak paylaşıldı.");
        }}
      >
        <Trap />
        {review && (
          <>
            <label>
              Şirket adı
              <input
                name="title"
                autoFocus
                minLength={2}
                maxLength={80}
                placeholder="Şirketin adını yaz"
                required
              />
            </label>
            <div className="rating" role="group" aria-label="Şirket puanı">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  type="button"
                  key={n}
                  aria-label={n + " yıldız"}
                  aria-pressed={rating === n}
                  onClick={() => set(n)}
                >
                  <Star
                    size={24}
                    fill={rating >= n ? "currentColor" : "none"}
                  />
                </button>
              ))}
              <span>{rating ? rating + " / 5" : "Puan seç"}</span>
            </div>
          </>
        )}
        <label>
          {review ? "Deneyimin" : "Ret maili metni"}
          <textarea
            name="body"
            rows={6}
            autoFocus={!review}
            required
            minLength={2}
            maxLength={2000}
            placeholder={
              review
                ? "Neler iyi gitti, neler daha iyi olabilirdi?"
                : "Başvurunuza gösterdiğiniz ilgi için teşekkür ederiz…"
            }
          />
        </label>
        <p className="privacyHint">
          <LockKeyhole size={17} />
          Adın gizli kalır. Kişi adlarını, imzaları, telefonları ve e-posta
          adreslerini metinden çıkar. Hesap bağlantısı moderasyon için saklanır.
        </p>
      </Form>
    </Modal>
  );
}

export function BoardTag({ post }: { post: Post }) {
  const { go } = useClub();
  if (!post.board) return null;
  const { kind, rating } = post.board;
  return (
    <button
      className="boardTag"
      onClick={() => go({ board: kind, sort: "new" })}
    >
      {rating ? (
        <>
          <Star size={14} fill="currentColor" />
          {rating}/5 · Şirket değerlendirmesi
        </>
      ) : (
        <>
          <MailOpen size={15} />
          Ret maili duvarı
        </>
      )}
    </button>
  );
}
