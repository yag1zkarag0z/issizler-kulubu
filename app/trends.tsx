import { useState } from "react";
import { Settings2, TrendingUp, ArrowUpRight } from "lucide-react";
import { useClub } from "./shared";

export function Trends() {
  const { home, go, refresh } = useClub();
  const [settings, show] = useState(false);
  const { trends, city, personal } = home;
  return (
    <section className="panel trends">
      <div className="trendHeader">
        <h2>
          <TrendingUp size={21} /> İşsizlik Gündemi
        </h2>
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
          <span>
            <small>
              {i + 1} ·{" "}
              {home.me && personal ? "Senin için gündemde" : "Kulüpte gündemde"}
            </small>
            <b>{title}</b>
            <small>{count.toLocaleString("tr-TR")} gönderi</small>
          </span>
          <ArrowUpRight size={16} />
        </button>
      ))}
      {!trends.length && (
        <p className="muted">
          {city ? "Bu şehir için henüz gündem yok." : "Henüz gündem yok."}
        </p>
      )}
    </section>
  );
}
