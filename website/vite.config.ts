import { defineConfig } from "vite";

// SITE_BASE and SITE_URL (the public address) are set at deploy time; SITE_URL makes the share image and the canonical link absolute.
// The bundle goes to dist/static so it never mixes with the kit files copied from public/assets.
const siteUrl = (process.env.SITE_URL ?? "").replace(/\/?$/, "/");
export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [{
    name: "absolute-share-image",
    // With SITE_URL the share image becomes absolute and the home page names its canonical address (never the 404 page).
    transformIndexHtml: { order: "post", handler: (html, ctx) => {
      if (!process.env.SITE_URL) return html;
      const out = html.replace(/content="\.?\/share\.png"/, `content="${siteUrl}share.png"`);
      if (ctx.filename.endsWith("methods.html")) return out.replace("</head>", `  <link rel="canonical" href="${siteUrl}methods.html">\n</head>`);
      return ctx.filename.endsWith("index.html") ? out.replace("</head>", `  <link rel="canonical" href="${siteUrl}">\n</head>`) : out;
    } },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n" });
    },
  }],
  build: { outDir: "dist", emptyOutDir: true, assetsDir: "static", assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", methods: "methods.html", notfound: "404.html" } } },
  server: { host: "127.0.0.1" },
  preview: { host: "127.0.0.1" },
});
