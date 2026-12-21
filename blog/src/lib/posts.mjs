import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";
import { marked } from "marked";

const BLOG_CONTENT_DIR = path.resolve(process.cwd(), "..", "output", "blog");

function stripMarkdown(markdown) {
  return markdown
    .replace(/^#.*$/gm, "")
    .replace(/<[^>]+>/g, "")
    .replace(/\|.*\|/g, "")
    .replace(/[*_`>#-]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function buildExcerpt(markdown) {
  const plain = stripMarkdown(markdown);
  if (plain.length <= 155) return plain;
  return `${plain.slice(0, 152).trim()}...`;
}

function estimateReadingMinutes(markdown) {
  const words = stripMarkdown(markdown).split(/\s+/).filter(Boolean).length;
  return Math.max(1, Math.round(words / 200));
}

function normalizeDateIso(rawDate) {
  if (!rawDate) return "";
  const parsed = new Date(String(rawDate));
  if (Number.isNaN(parsed.getTime())) return "";
  return parsed.toISOString().split("T")[0];
}

export function getAllPosts() {
  if (!fs.existsSync(BLOG_CONTENT_DIR)) {
    return [];
  }

  const files = fs
    .readdirSync(BLOG_CONTENT_DIR)
    .filter(
      (name) =>
        name.endsWith(".md") &&
        !name.endsWith("_roteiro.md") &&
        !name.endsWith("_instagram.md")
    );

  const posts = files.map((filename) => {
    const fullPath = path.join(BLOG_CONTENT_DIR, filename);
    const raw = fs.readFileSync(fullPath, "utf-8");
    const { data, content } = matter(raw);
    const slug = data.slug || filename.replace(/\.md$/, "");
    const title = data.title || slug.replace(/-/g, " ");
    const date = data.date ? String(data.date) : "";
    const dateIso = normalizeDateIso(date);
    const nicho = data.nicho || "Casa Inteligente";
    const keyword = data.keyword || "";
    const html = marked.parse(content);
    const excerpt = buildExcerpt(content);
    const readingMinutes = estimateReadingMinutes(content);

    return {
      slug,
      title,
      date,
      dateIso,
      nicho,
      keyword,
      excerpt,
      readingMinutes,
      html,
    };
  });

  return posts.sort((a, b) => {
    const byDate = String(b.dateIso || b.date).localeCompare(
      String(a.dateIso || a.date)
    );
    if (byDate !== 0) return byDate;
    return String(a.slug).localeCompare(String(b.slug));
  });
}
