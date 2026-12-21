import { getAllPosts } from "../lib/posts.mjs";

const SITE_URL = "https://raioxdacompra.online";

export async function GET() {
  const posts = getAllPosts();
  const today = new Date().toISOString().split("T")[0];

  const urls = [
    {
      loc: `${SITE_URL}/`,
      lastmod: posts[0]?.dateIso || today,
      changefreq: "daily",
      priority: "1.0",
    },
    {
      loc: `${SITE_URL}/sobre`,
      lastmod: today,
      changefreq: "monthly",
      priority: "0.5",
    },
    {
      loc: `${SITE_URL}/contato`,
      lastmod: today,
      changefreq: "monthly",
      priority: "0.5",
    },
    {
      loc: `${SITE_URL}/privacidade`,
      lastmod: today,
      changefreq: "monthly",
      priority: "0.4",
    },
    ...posts.map((post) => ({
      loc: `${SITE_URL}/guias/${post.slug}`,
      lastmod: post.dateIso || today,
      changefreq: "weekly",
      priority: "0.8",
    })),
  ];

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls
  .map(
    (u) => `  <url>
    <loc>${u.loc}</loc>
    <lastmod>${u.lastmod}</lastmod>
    <changefreq>${u.changefreq}</changefreq>
    <priority>${u.priority}</priority>
  </url>`
  )
  .join("\n")}
</urlset>`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
    },
  });
}
