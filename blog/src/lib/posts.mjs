import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";
import { marked } from "marked";

const BLOG_CONTENT_DIR = path.resolve(process.cwd(), "..", "output", "blog");
const SOCIAL_PUBLIC_DIR = path.resolve(process.cwd(), "public", "social");

function stripMarkdown(markdown) {
  return markdown
    .replace(/^#.*$/gm, "")
    .replace(/<[^>]+>/g, "")
    .replace(/\|.*\|/g, "")
    .replace(/[*_`>#-]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function buildExcerpt(markdown, maxLen = 155) {
  const plain = stripMarkdown(markdown);
  if (plain.length <= maxLen) return plain;
  const sliced = plain.slice(0, maxLen - 3);
  const lastSpace = sliced.lastIndexOf(" ");
  return `${(lastSpace > 80 ? sliced.slice(0, lastSpace) : sliced).trim()}...`;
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

function extractFaqItems(markdown) {
  const faqSectionMatch = markdown.match(
    /^##\s+(?:FAQ|Perguntas Frequentes).*$([\s\S]*)$/im
  );
  if (!faqSectionMatch) return [];

  const section = faqSectionMatch[1];
  const items = [];

  // Formato 1: **Pergunta?**\nResposta
  const boldPattern = /\*\*([^*\n]+\?)\*\*\s*\n+([^\n*#][^\n]*(?:\n(?![*#]{2,})[^\n]+)*)/g;
  let match;
  while ((match = boldPattern.exec(section)) !== null) {
    const question = stripMarkdown(match[1]);
    const answer = stripMarkdown(match[2]);
    if (question && answer) {
      items.push({ question, answer });
    }
  }

  // Formato 2: ### Pergunta?\nResposta
  if (items.length === 0) {
    const headingPattern = /^###\s+([^\n]+\?)\s*\n+([^\n#][^\n]*(?:\n(?!###)[^\n]+)*)/gm;
    while ((match = headingPattern.exec(section)) !== null) {
      const question = stripMarkdown(match[1]);
      const answer = stripMarkdown(match[2]);
      if (question && answer) {
        items.push({ question, answer });
      }
    }
  }

  return items.slice(0, 8);
}

function findOgImage(slug) {
  const candidate = path.join(SOCIAL_PUBLIC_DIR, slug, "slide_1.png");
  if (fs.existsSync(candidate)) {
    return `/social/${encodeURIComponent(slug)}/slide_1.png`;
  }
  return "";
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
    const excerpt = buildExcerpt(content, 155);
    const metaDescription = data.description
      ? String(data.description)
      : buildExcerpt(content, 155);
    const readingMinutes = estimateReadingMinutes(content);
    const faqItems = extractFaqItems(content);
    const ogImage = findOgImage(slug);

    return {
      slug,
      title,
      date,
      dateIso,
      nicho,
      keyword,
      excerpt,
      metaDescription,
      readingMinutes,
      faqItems,
      ogImage,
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
