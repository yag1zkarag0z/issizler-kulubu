import "@fontsource-variable/inter/index.css";
import "./style.css";
import "./timeline.css";
import "./club.css";
import "./member.css";
import "./daily.css";
export const metadata = {
  title: "İşsizler Kulübü",
  description:
    "İş arama sürecini, mülakat deneyimlerini ve fırsatları paylaşan Türkçe topluluk.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr" suppressHydrationWarning>
      <body>
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{if(localStorage.theme==='dark') document.documentElement.dataset.theme='dark'}catch{}",
          }}
        />
        {children}
      </body>
    </html>
  );
}
