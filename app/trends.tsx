import { useState } from "react";
import { Settings2, ArrowUpRight } from "lucide-react";
import { useClub } from "./shared";

export function Trends() {
  const { home, go, refresh } = useClub();
  const [settings, show] = useState(false);
  const { trends, city, personal } = home;
  return (
    <section className="panel trends">
      <div className="trendHeader">
        <h2>İşsizlik gündemi</h2>
        <button
          className="icon"
          aria-label="Gündem ayarları"
          aria-expanded={settings}
          onClick={() => show(!settings)}
        >
          <Settings2 size={18} />
        </button>
      </div>
      {settings && (
        <form
          className="stack trendSettings"
          onSubmit={(e) => {
            e.preventDefault();
            const data = new FormData(e.currentTarget);
            localStorage.setItem(
              "clubCity",
              String(data.get("city") || "").trim(),
            );
            localStorage.setItem("clubPersonal", String(data.has("personal")));
            show(false);
            refresh();
          }}
        >
          <label className="check">
            <input name="personal" type="checkbox" defaultChecked={personal} />
            Kişiselleştirilmiş gündem
          </label>
          <small>
            Giriş yaptığında takiplerin, beğenilerin ve kaydettiğin konular
            sıralamayı etkiler.
          </small>
          <label>
            Şehir
            <input
              name="city"
              maxLength={50}
              placeholder="Tüm şehirler"
              defaultValue={city}
            />
          </label>
          <small>
            Yalnızca yazdığın şehrin adı geçen gönderiler gösterilir. Konumun
            alınmaz.
          </small>
          <button className="primary">Uygula</button>
        </form>
      )}
      {city && (
        <button
          className="resetCity"
          onClick={() => {
            localStorage.removeItem("clubCity");
            refresh();
          }}
        >
          {city} ×
        </button>
      )}
      {trends.map(([title, count], i) => (
        <button
          className="trendItem"
          key={title}
          onClick={() =>
            go({ q: title, topic: title, city, period: 7, sort: "new" })
          }
        >
          <span className="rank">{String(i + 1).padStart(2, "0")}</span>
          <span>
            <b>{title}</b>
            <small>{count.toLocaleString("tr-TR")} gönderi</small>
          </span>
          <ArrowUpRight size={16} />
        </button>
      ))}
      {!trends.length &&
        (city ? (
          <p className="muted">Bu şehir için henüz gündem yok.</p>
        ) : (
          <>
            <small>Konulara göz at</small>
            {(
              [
                "İş arama süreci",
                "Mülakat deneyimleri",
                "CV değerlendirme",
              ] as const
            ).map((name, i) => (
              <button
                key={name}
                className="topicLink"
                onClick={() => go({ category: i + 1 })}
              >
                {name}
                <ArrowUpRight size={15} />
              </button>
            ))}
          </>
        ))}
    </section>
  );
}
