# Printlink

Use Node 24 and run `npm ci` followed by `npm run dev` from this directory.
Run `npm run check` for TypeScript. For production, run `npm run build` and then `npm start` (default port 3000).

The server stores launch signups in `.data/launch.sqlite`. Set `SIGNUP_DIR` to a private persistent directory on the server before launching. Use a single Node instance with a persistent volume. Keep the database outside the public directory and back it up.

The `signups` table contains email, optional phone and UTC creation time. Repeat signups keep the original details. Count unique signups with `SELECT count(*) FROM signups`. No email or SMS is sent automatically.

The product is a Three.js concept based on the box proportions. The WebP fallback is a still of that model. Confirm the name, industrial design and compatibility copy before publishing.
