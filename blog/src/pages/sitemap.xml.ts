import { getAllPosts } from "../lib/posts.mjs";

const SITE_URL = "https://raioxdacompra.online";

function escapeXml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

export async function GET() {
  const posts = getAllPosts();
  const today = new Date().toISOString().split("T")[0];
  const latestPostDate =
    posts
      .map((p) => p.dateIso)
      .filter(Boolean)
      .sort()
      .reverse()[0] || today;

  const seenLocs = new Set<string>();
  const urls: Array<{
    loc: string;
    lastmod: string;
    changefreq: string;
    priority: string;
  }> = [];

  const addUrl = (
    path: string,
    lastmod: string,
    changefreq: string,
    priority: string
  ) => {
    const loc = `${SITE_URL}${path}`;
    if (seenLocs.has(loc)) return;
    seenLocs.add(loc);
    urls.push({ loc, lastmod, changefreq, priority });
  };

  addUrl("/", latestPostDate, "daily", "1.0");
  addUrl("/sobre", today, "monthly", "0.5");
  addUrl("/contato", today, "monthly", "0.5");
  addUrl("/privacidade", today, "monthly", "0.4");

  for (const post of posts) {
    if (!post.slug) continue;
    addUrl(
      `/guias/${encodeURIComponent(post.slug)}`,
      post.dateIso || today,
      "weekly",
      "0.8"
    );
  }

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls
  .map(
    (u) => `  <url>
    <loc>${escapeXml(u.loc)}</loc>
    <lastmod>${escapeXml(u.lastmod)}</lastmod>
    <changefreq>${escapeXml(u.changefreq)}</changefreq>
    <priority>${escapeXml(u.priority)}</priority>
  </url>`
  )
  .join("\n")}
</urlset>
`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
    },
  });
}
