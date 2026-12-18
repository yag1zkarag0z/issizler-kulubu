import type { Metadata } from "next";
import FeedPage from "./feed";

// Docker serves the static export and inserts the same tags in FastAPI.
// On Vercel only the server renderer needs the private preview endpoint.
export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<{ gonderi?: string | string[] }>;
}): Promise<Metadata> {
  if (process.env.VERCEL !== "1" && process.env.NODE_ENV !== "development") {
    return {};
  }
  const { gonderi } = await searchParams;
  const fallback: Metadata = gonderi ? { robots: { index: false } } : {};
  const base = process.env.API_INTERNAL_URL;
  if (typeof gonderi !== "string" || !/^[0-9]{1,16}$/.test(gonderi) || !base) {
    return fallback;
  }
  try {
    const url = new URL("/internal/preview/" + gonderi, base);
    const res = await fetch(url, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(3500),
    });
    if (!res.ok) return fallback;
    const { title, description, url: canonical } = await res.json();
    return {
      ...fallback,
      openGraph: { title, description, url: canonical, type: "website" },
      alternates: { canonical },
    };
  } catch {
    // A missing preview must never prevent the feed from loading.
    return fallback;
  }
}

export default FeedPage;
