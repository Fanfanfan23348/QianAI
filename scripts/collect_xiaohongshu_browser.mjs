#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright-core";

const root = path.resolve(import.meta.dirname, "..");
const edgePath = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";

function option(name, fallback) {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : fallback;
}

const tasksPath = path.resolve(
  option("--tasks", path.join(root, "data/raw/reviews/xiaohongshu/recent_tasks.json")),
);
const outputPath = path.resolve(
  option("--output", path.join(root, "data/raw/reviews/xiaohongshu/recent_notes.jsonl")),
);
const cookiePath = path.resolve(
  option("--cookies", path.join(root, "secrets/xiaohongshu_cookies.json")),
);
const maxTasks = Number(option("--limit", "20"));
const maxNotesPerTask = Number(option("--notes-per-task", "5"));
const headed = process.argv.includes("--headed");
const appendOutput = process.argv.includes("--append");
const openDetails = process.argv.includes("--open-details");

function loadCookies() {
  const raw = fs.readFileSync(cookiePath, "utf8").replace(/^\uFEFF/, "");
  const payload = JSON.parse(raw);
  const source = Array.isArray(payload) ? payload : payload.cookies || [];
  return source
    .filter((cookie) => cookie.name && cookie.value != null)
    .map((cookie) => ({
      name: cookie.name,
      value: String(cookie.value),
      domain: cookie.domain || ".xiaohongshu.com",
      path: cookie.path || "/",
      expires:
        typeof cookie.expires === "number" && cookie.expires > 0
          ? cookie.expires
          : undefined,
      httpOnly: Boolean(cookie.httpOnly),
      secure: cookie.secure !== false,
      sameSite: ["Strict", "Lax", "None"].includes(cookie.sameSite)
        ? cookie.sameSite
        : "Lax",
    }));
}

async function verificationRequired(page) {
  const text = await page.locator("body").innerText().catch(() => "");
  return /验证码|安全验证|访问异常|登录后查看更多/.test(text);
}

function extractNoteId(value) {
  let text = String(value || "");
  for (let index = 0; index < 3; index += 1) {
    const match = text.match(/(?:\/explore\/|^)([0-9a-f]{24})(?:[/?&#]|$)/i);
    if (match) return match[1].toLowerCase();
    try {
      const decoded = decodeURIComponent(text);
      if (decoded === text) break;
      text = decoded;
    } catch {
      break;
    }
  }
  return "";
}

function publishedAtFromNoteId(noteId) {
  if (!/^[0-9a-f]{24}$/i.test(noteId)) return "";
  const timestamp = Number.parseInt(noteId.slice(0, 8), 16);
  const published = new Date(timestamp * 1000);
  const now = new Date();
  if (
    Number.isNaN(published.getTime()) ||
    published < new Date("2013-01-01T00:00:00Z") ||
    published > new Date(now.getTime() + 24 * 60 * 60 * 1000)
  ) {
    return "";
  }
  return published.toISOString();
}

function isWithinWindow(publishedAt, windowDays) {
  if (!publishedAt) return false;
  const published = new Date(publishedAt);
  const cutoff = Date.now() - windowDays * 24 * 60 * 60 * 1000;
  return published.getTime() >= cutoff && published.getTime() <= Date.now() + 86400000;
}

function normalizedPoiName(name) {
  return String(name || "")
    .replace(
      /(旅游度假区|国家城市湿地公园|森林野生动物园|风景名胜区|风景区|景区|公园|古镇|温泉|旅游区)$/u,
      "",
    )
    .replace(/\s+/g, "");
}

function cardMatchesPoi(card, poiName) {
  const text = `${card.title || ""} ${card.text || ""}`.replace(/\s+/g, "");
  const fullName = String(poiName || "").replace(/\s+/g, "");
  const shortName = normalizedPoiName(poiName);
  return (
    (fullName.length >= 2 && text.includes(fullName)) ||
    (shortName.length >= 2 && text.includes(shortName))
  );
}

async function collectCards(page) {
  await page
    .locator("section.note-item, .note-item")
    .first()
    .waitFor({ state: "visible", timeout: 10000 })
    .catch(() => {});
  return page.evaluate((limit) => {
    const cards = [
      ...document.querySelectorAll("section.note-item, .note-item"),
    ];
    const results = [];
    const seen = new Set();
    for (const card of cards) {
      const anchor = card.querySelector(
        "a[href*='/explore/'], a.cover[href*='/explore/']",
      );
      if (!anchor?.href || seen.has(anchor.href)) continue;
      seen.add(anchor.href);
      const title =
        card.querySelector(".title span")?.textContent?.trim() ||
        card.querySelector(".title")?.textContent?.trim() ||
        card.querySelector("a.title")?.textContent?.trim() ||
        "";
      results.push({
        url: anchor.href,
        title,
        text: card.textContent?.trim() || "",
      });
      if (results.length >= limit) break;
    }
    return results;
  }, Math.max(maxNotesPerTask * 5, 20));
}

async function collectNote(context, task, card) {
  const cardNoteId = extractNoteId(card.url);
  const inferredPublishedAt = publishedAtFromNoteId(cardNoteId);
  if (
    inferredPublishedAt &&
    !isWithinWindow(inferredPublishedAt, task.window_days || 10)
  ) {
    return null;
  }
  if (!cardNoteId || !inferredPublishedAt || !cardMatchesPoi(card, task.poi_name)) {
    return null;
  }
  if (!openDetails) {
    return {
      poi_id: task.poi_id,
      poi_name: task.poi_name,
      keyword: task.keyword,
      poi_match_verified: true,
      note_id: cardNoteId,
      title: card.title,
      text: card.title,
      published_at: inferredPublishedAt,
      url: card.url,
    };
  }

  const page = await context.newPage();
  try {
    await page.goto(card.url, { waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForTimeout(1500);
    if (await verificationRequired(page)) {
      throw new Error("verification_required");
    }
    const note = await page.evaluate(() => {
      const text = (selector) =>
        document.querySelector(selector)?.textContent?.trim() || "";
      const title =
        text("#detail-title") ||
        text(".note-content .title") ||
        text("[class*='title']");
      const body =
        text("#detail-desc") ||
        text(".note-content .desc") ||
        text("[class*='note-text']");
      const publishedAt =
        text(".note-content .date") ||
        text("[class*='date']") ||
        text("[class*='time']");
      const idMatch = location.pathname.match(/\/explore\/([^/?]+)/);
      return {
        note_id: idMatch?.[1] || "",
        title,
        text: body,
        published_at: publishedAt,
        url: location.href,
      };
    });
    const errorPage =
      /当前笔记暂时无法浏览|页面不见了|内容不存在/.test(note.title) ||
      note.url.includes("/404");
    const title = errorPage ? card.title : note.title || card.title;
    const noteId =
      extractNoteId(note.note_id) ||
      extractNoteId(note.url) ||
      extractNoteId(card.url) ||
      cardNoteId;
    const publishedAt =
      note.published_at || publishedAtFromNoteId(noteId) || inferredPublishedAt;
    if ((!title && !note.text) || !publishedAt) return null;
    return {
      poi_id: task.poi_id,
      poi_name: task.poi_name,
      keyword: task.keyword,
      poi_match_verified: cardMatchesPoi(
        { title, text: note.text },
        task.poi_name,
      ),
      note_id: noteId,
      title,
      text: errorPage ? "" : note.text,
      published_at: publishedAt,
      url: card.url,
    };
  } finally {
    await page.close();
  }
}

async function main() {
  const taskPayload = JSON.parse(fs.readFileSync(tasksPath, "utf8"));
  const allTasks = taskPayload.tasks || [];
  const tasks = maxTasks > 0 ? allTasks.slice(0, maxTasks) : allTasks;
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });

  console.log(`launching Edge for ${tasks.length} keyword tasks`);
  const browser = await chromium.launch({
    headless: !headed,
    executablePath: edgePath,
    timeout: 30000,
  });
  try {
    console.log("Edge launched");
    const context = await browser.newContext({
      locale: "zh-CN",
      viewport: { width: 1280, height: 900 },
    });
    context.setDefaultTimeout(15000);
    context.setDefaultNavigationTimeout(30000);
    await context.addCookies(loadCookies());
    console.log("cookies loaded");

    const output = fs.createWriteStream(outputPath, {
      flags: appendOutput ? "a" : "w",
      encoding: "utf8",
    });
    let collected = 0;
    try {
      for (const [index, task] of tasks.entries()) {
        const page = await context.newPage();
        try {
          console.log(`[${index + 1}/${tasks.length}] opening ${task.keyword}`);
          await page.goto(task.search_url, {
            waitUntil: "domcontentloaded",
            timeout: 30000,
          });
          await page.waitForTimeout(3000);
          if (await verificationRequired(page)) {
            console.error(`${task.poi_name}: verification required; stopped`);
            break;
          }
          const cards = await collectCards(page);
          console.log(
            `[${index + 1}/${tasks.length}] ${task.keyword}: scanned ${cards.length} cards`,
          );
          let acceptedForTask = 0;
          for (const card of cards) {
            const note = await collectNote(context, task, card);
            if (!note) continue;
            output.write(`${JSON.stringify(note)}\n`);
            collected += 1;
            acceptedForTask += 1;
            if (acceptedForTask >= maxNotesPerTask) break;
            await new Promise((resolve) => setTimeout(resolve, 800));
          }
          console.log(
            `[${index + 1}/${tasks.length}] ${task.keyword}: kept ${acceptedForTask} recent records`,
          );
        } catch (error) {
          console.error(`${task.keyword}: ${error.message}`);
        } finally {
          await page.close();
        }
        await new Promise((resolve) => setTimeout(resolve, 1500));
      }
    } finally {
      output.end();
      await context.close();
    }
    console.log(`collected ${collected} public note records`);
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
