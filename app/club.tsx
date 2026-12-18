import { useDraft } from "./drafts";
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
  discussion: "Günün Tartışması",
  interview: "Haftanın Mülakat Sorusu",
  confession: "İşsizler İtiraf Ediyor",
  rejection: "Ret maili duvarı",
  review: "Şirket değerlendirmeleri",
};
export type BoardKey = keyof typeof boards;

export const boardAction = {
  review: "Şirketi değerlendir",
  rejection: "Ret maili ekle",
  interview: "Yanıtını yaz",
  discussion: "Tartışmaya katıl",
  confession: "İtirafını yaz",
};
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
  if (
    !mine &&
    !user.employed &&
    !user.stage &&
    user.days == null &&
    !user.badges?.length
  )
    return null;
  return (
    <section
      className="counterBox"
      data-found={!!user.employed && !user.workingOnEntry}
    >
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
                  : user.stage
                    ? "Güncel durum"
                    : "Rozetler"}
          </strong>
          {user.stage && (
            <small>
              {user.stage === "interview"
                ? mine
                  ? "Mülakat bekliyorum"
                  : "Mülakat bekliyor"
                : mine
                  ? "Freelance çalışıyorum"
                  : "Freelance çalışıyor"}
            </small>
          )}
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
            <span
              key={b}
              className={b === "İş buldum" ? "jobFound" : undefined}
            >
              {b}
            </span>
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
            stage: d.stage || "",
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
        {!me.employed && (
          <label>
            Güncel durum
            <select name="stage" defaultValue={me.stage || ""}>
              <option value="">Otomatik</option>
              <option value="interview">Mülakat bekliyorum</option>
              <option value="freelance">Freelance çalışıyorum</option>
            </select>
            <small>
              Profilinde ve gönderilerinde görünürlüğünü gizlilik ayarlarından
              yönetebilirsin.
            </small>
          </label>
        )}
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
  const { open, secure, home } = useClub();
  const review = board === "review";
  const [term, set] = useState(query);
  return (
    <section className="boardIntro">
      {board === "interview" || board === "discussion" ? (
        <h2>{home.club?.[board].text}</h2>
      ) : board === "confession" ? (
        <p>
          İçinde kalanları isim vermeden anlat. Tüm itiraflar anonim paylaşılır.
        </p>
      ) : (
        <div>
          {review ? <Building2 /> : <MailOpen />}
          <p>
            {review
              ? "Mülakat ve çalışma deneyimlerini anonim olarak paylaş."
              : "Aldığın ret yanıtını kişisel bilgileri çıkararak anonim paylaş."}
          </p>
        </div>
      )}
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
          {boardAction[board]}
          <ArrowRight size={16} />
        </button>
      </div>
    </section>
  );
}

export function BoardForm({ board }: { board: BoardKey }) {
  const review = board === "review";
  const { go, refresh, toast, home } = useClub();
  const [question] = useState(() =>
    board === "interview" || board === "discussion"
      ? home.club?.[board]
      : undefined,
  );
  const { value, patch, discard } = useDraft(
    board + "-" + (question?.period ?? ""),
  );
  const rating = value.rating;
  return (
    <Modal title={boardAction[board]} wide>
      <Form
        button={question && !value.anon ? "Yanıtla" : "Anonim paylaş"}
        submit={async (d) => {
          if (review && !rating) throw Error("Şirket için bir puan seç.");
          await api("posts", "POST", {
            ...d,
            prompt_period: question?.period,
            anon: question ? value.anon : true,
            board,
            rating: review ? rating : undefined,
          });
          discard();
          go({ board, sort: "new" });
          refresh();
          toast(
            question && !value.anon
              ? "Yanıtın paylaşıldı."
              : "Anonim olarak paylaşıldı.",
          );
        }}
      >
        <Trap />
        {review && (
          <>
            <label>
              Şirket adı
              <input
                name="title"
                value={value.title}
                onChange={(e) => patch({ title: e.target.value })}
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
                  onClick={() => patch({ rating: n })}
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
          {question?.text ??
            (review
              ? "Deneyimin"
              : board === "confession"
                ? "İtirafın"
                : "Ret maili metni")}
          <textarea
            name="body"
            value={value.body}
            onChange={(e) => patch({ body: e.target.value })}
            rows={6}
            autoFocus={!review}
            required
            minLength={2}
            maxLength={2000}
            placeholder={
              question
                ? "Sen nasıl yanıt verirdin?"
                : board === "confession"
                  ? "İtiraf ediyorum…"
                  : review
                    ? "Neler iyi gitti, neler daha iyi olabilirdi?"
                    : "Başvurunuza gösterdiğiniz ilgi için teşekkür ederiz…"
            }
          />
        </label>
        {(value.body || value.title || rating > 0) && (
          <button className="draftClear" type="button" onClick={discard}>
            Taslağı sil
          </button>
        )}
        {question && (
          <label className="check">
            <input
              type="checkbox"
              checked={value.anon}
              onChange={(e) => patch({ anon: e.target.checked })}
            />
            Anonim paylaş
          </label>
        )}
        {(!question || value.anon) && (
          <p className="privacyHint">
            <LockKeyhole size={17} />
            Adın gizli kalır. Kişi adlarını, imzaları, telefonları ve e-posta
            adreslerini metinden çıkar. Hesap bağlantısı moderasyon için
            saklanır.
          </p>
        )}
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
          {kind === "rejection" && <MailOpen size={15} />}
          {boards[kind]}
        </>
      )}
    </button>
  );
}
