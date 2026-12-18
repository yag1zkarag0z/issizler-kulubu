import Script from "next/script";
import { useEffect, useRef, useState, type RefObject } from "react";
import { useClub } from "./shared";

type Widget = {
  render: (element: HTMLDivElement, options: Record<string, unknown>) => string;
  remove: (id: string) => void;
};
type Token = { action: string; value: string };

function Check({
  sitekey,
  action,
  token,
}: {
  sitekey: string;
  action: string;
  token: RefObject<Token | null>;
}) {
  const container = useRef<HTMLDivElement>(null);
  const [loaded, ready] = useState(false);
  const [failed, fail] = useState(false);
  useEffect(() => {
    const widget = (window as Window & { turnstile?: Widget }).turnstile;
    if (!loaded || !widget || !container.current) return;
    const id = widget.render(container.current, {
      sitekey,
      action,
      language: "tr",
      size: "flexible",
      "response-field": false,
      callback: (value: string) => {
        token.current = { action, value };
        fail(false);
      },
      "expired-callback": () => {
        token.current = null;
      },
      "error-callback": () => {
        token.current = null;
        fail(true);
        return true;
      },
    });
    return () => {
      token.current = null;
      widget.remove(id);
    };
  }, [loaded, sitekey, action, token]);
  return (
    <>
      <Script
        src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"
        onReady={() => ready(true)}
        onError={() => fail(true)}
      />
      <div ref={container} />
      {failed && (
        <small role="alert">
          Güvenlik kontrolü yüklenemedi. Bağlantını kontrol edip sayfayı yenile.
        </small>
      )}
    </>
  );
}

export function useBotCheck(action: string) {
  const {
    home: { turnstileKey },
  } = useClub();
  const token = useRef<Token | null>(null);
  const [version, update] = useState(0);
  // Consume a token once, even on network errors. Never keep it in pending credentials.
  function proof() {
    if (!turnstileKey) return {};
    if (!token.current || token.current.action !== action)
      throw new Error("Güvenlik kontrolünün tamamlanmasını bekle.");
    const turnstile = token.current.value;
    token.current = null;
    update((x) => x + 1);
    return { turnstile };
  }
  return {
    proof,
    widget: turnstileKey ? (
      <Check
        key={version}
        sitekey={turnstileKey}
        action={action}
        token={token}
      />
    ) : null,
  };
}
