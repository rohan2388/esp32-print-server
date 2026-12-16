import { createServerFn } from "@tanstack/react-start";
export const signup = createServerFn({ method: "POST" })
  .validator((data: { email: string; phone: string }) => {
    const email = data.email.trim().toLowerCase(),
      phone = data.phone.trim();
    if (
      email.length > 254 ||
      !/^\S+@[^@\s]+\.[^@\s]+$/.test(email) ||
      email.split("@").length !== 2
    )
      throw Error("Invalid email");
    if (
      phone &&
      (!/^\+?[\d ().-]{7,25}$/.test(phone) ||
        !/^\d{7,15}$/.test(phone.replace(/\D/g, "")))
    )
      throw Error("Invalid phone");
    return { email, phone };
  })
  .handler(async ({ data }) => {
    const { DatabaseSync } = await import("node:sqlite");
    const { mkdirSync } = await import("node:fs");
    const dir = process.env.SIGNUP_DIR || ".data";
    mkdirSync(dir, { recursive: true, mode: 0o700 });
    const db = new DatabaseSync(dir + "/launch.sqlite");
    try {
      db.exec(
        "CREATE TABLE IF NOT EXISTS signups(email TEXT PRIMARY KEY, phone TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)",
      );
      db.prepare("INSERT OR IGNORE INTO signups(email,phone) VALUES (?,?)").run(
        data.email,
        data.phone || null,
      );
    } finally {
      db.close();
    }
    return true;
  });
