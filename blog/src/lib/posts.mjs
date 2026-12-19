import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";
import { marked } from "marked";

const BLOG_CONTENT_DIR = path.resolve(process.cwd(), "..", "output", "blog");

function buildExcerpt(markdown) {
  const plain = markdown
    .replace(/^#.*$/gm, "")
    .replace(/<[^>]+>/g, "")
    .replace(/\|.*\|/g, "")
    .replace(/[*_`>#-]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (plain.length <= 155) return plain;
  return `${plain.slice(0, 152).trim()}...`;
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
    const date = data.date || "";
    const nicho = data.nicho || "Casa Inteligente";
    const keyword = data.keyword || "";
    const html = marked.parse(content);
    const excerpt = buildExcerpt(content);

    return {
      slug,
      title,
      date,
      nicho,
      keyword,
      excerpt,
      html,
    };
  });

  return posts.sort((a, b) => String(b.date).localeCompare(String(a.date)));
}
