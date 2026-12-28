#!/usr/bin/env python3
"""PinchKB static site builder — generates index + 20 SEO pages + sitemap."""
import os, json, html

ROOT = os.path.dirname(os.path.abspath(__file__))
BRAND = "PinchKB"
BASE = "https://chanix.github.io/pinchkb"  # free GitHub Pages URL; switch to custom/Cloudflare domain later

PAGES = [
    ("compress-image-to-20kb", 20, None),
    ("compress-image-to-30kb", 30, None),
    ("compress-image-to-50kb", 50, None),
    ("compress-image-to-100kb", 100, None),
    ("compress-image-to-150kb", 150, None),
    ("compress-image-to-200kb", 200, None),
    ("compress-image-to-300kb", 300, None),
    ("compress-image-to-500kb", 500, None),
    ("compress-image-to-1000kb", 1000, None),
    ("compress-jpg-to-100kb", 100, None),
    ("compress-jpg-to-200kb", 200, None),
    ("compress-png-to-100kb", 100, None),
    ("compress-png-to-500kb", 500, None),
    ("compress-photo-to-50kb", 50, None),
    ("reduce-photo-size-to-100kb", 100, None),
    ("resize-image-to-100kb", 100, None),
    ("compress-image-for-visa-application", 200, (
        "Compress Image for Visa Application — to 200 KB",
        "Visa portals often cap uploads at a few hundred KB. Shrink your photo to fit — in your browser, without uploading it anywhere.")),
    ("compress-image-for-exam-form", 100, (
        "Compress Image for Exam Application Form — to 100 KB",
        "Exam registration forms usually demand a photo under 50–200 KB with strict jpeg uploads. Get it under the limit in one click.")),
    ("compress-image-for-job-application", 200, (
        "Compress Image for Job Application — to 200 KB",
        "Job portals reject oversized resumes photos and scans. Compress them to 200 KB without uploading your personal documents.")),
    ("compress-passport-photo", 100, (
        "Compress Passport Photo — to 100 KB",
        "Passport and ID photo uploads come with small size limits. Compress the photo to 100 KB in your browser — nothing is uploaded.")),
    ("compress-image-to-10kb", 10, None),
    ("compress-photo-to-20kb", 20, None),
    ("reduce-photo-size-to-20kb", 20, None),
    ("reduce-photo-size-to-50kb", 50, None),
    ("compress-jpeg-to-20kb", 20, None),
    ("compress-jpeg-to-50kb", 50, None),
    ("compress-jpeg-to-100kb", 100, None),
    ("compress-png-to-50kb", 50, None),
    ("compress-png-to-200kb", 200, None),
    ("compress-signature-to-20kb", 20, None),
    ("compress-signature-to-30kb", 30, None),
    ("compress-signature-to-50kb", 50, None),
    ("compress-image-for-ssc-exam", 50, ("Compress Image for SSC Exam Form — to 50 KB",
        "SSC and other government exam portals ask for small photo and signature uploads. Compress them to 50 KB in your browser — nothing is uploaded.")),
    ("compress-image-for-tnpsc", 50, ("Compress Image for TNPSC Application — to 50 KB",
        "TNPSC application portals have strict photo size limits. Compress your photo to 50 KB in your browser — nothing is uploaded.")),
    ("compress-image-for-ibps", 50, ("Compress Image for IBPS Application — to 50 KB",
        "IBPS exam portals ask for small photo and signature uploads. Get your photo under 50 KB in your browser — nothing is uploaded.")),
    ("compress-image-for-upsc", 50, ("Compress Image for UPSC Application — to 50 KB",
        "UPSC application forms have strict photo size limits. Compress your photo to 50 KB in your browser — nothing is uploaded.")),
    ("compress-image-for-neet", 100, ("Compress Image for NEET Application — to 100 KB",
        "NEET application portals cap photo uploads. Compress your photo to 100 KB in your browser — nothing is uploaded.")),
    ("compress-photo-for-pan-card", 50, ("Compress Photo for PAN Card — to 50 KB",
        "PAN card applications need a small photo upload. Compress yours to 50 KB in your browser — nothing is uploaded.")),
    ("compress-photo-for-email", 200, ("Compress Photo for Email — to 200 KB",
        "Email servers and corporate gateways cap attachment sizes. Compress photos to 200 KB in your browser — nothing is uploaded.")),
    ("compress-image-to-2mb", 2048, None),
    ("signature-10kb-to-20kb", 20, None),
    ("photo-50kb-to-100kb", 100, None),
]

TITLE_OVERRIDE = {s: (t, d) for s, k, ov in PAGES if ov for t, d in [ov]}
KB_OF = {s: k for s, k, ov in PAGES}

# ---- scenario spec library (specs.json) ----
SPECS = json.load(open(os.path.join(ROOT, "specs.json"), encoding="utf-8"))
SPEC_BY_ID = {s["id"]: s for s in SPECS["scenarios"]}
SCENARIO_BY_SLUG = {
    "compress-image-for-ssc-exam": "ssc-photo",
    "compress-image-for-tnpsc": "tnpsc-photo",
    "compress-image-for-ibps": "ibps-photo",
    "compress-image-for-upsc": "upsc-photo",
    "compress-image-for-neet": "neet-photo",
    "compress-photo-for-pan-card": "pan-photo-esign",
    "compress-image-for-visa-application": "us-visa-photo",
    "compress-passport-photo": "passport-icao",
    "compress-photo-for-email": "email-photo",
}


def kb_text(s):
    if s.get("kb_min") and s.get("kb_max"):
        return f"{s['kb_min']}\u2013{s['kb_max']} KB"
    if s.get("kb_max"):
        return f"\u2264 {s['kb_max']} KB"
    if s.get("kb_min"):
        return f"\u2265 {s['kb_min']} KB"
    return ""


def dim_text(s):
    dim = []
    if isinstance(s.get("width_px"), int) and isinstance(s.get("height_px"), int):
        dim.append(f"{s['width_px']}\u00d7{s['height_px']} px")
    elif s.get("width_px"):
        w = s["width_px"]
        dim.append(f"\u2265 {w[0]} px" if isinstance(w, list) else f"{w} px")
    if s.get("size_cm"):
        dim.append(s["size_cm"])
    if s.get("dpi"):
        dim.append(f"{s['dpi']} DPI")
    return " \u00b7 ".join(dim)


def spec_section(s):
    rows = ""
    if kb_text(s):
        rows += f"<tr><th>Size</th><td>{kb_text(s)}</td></tr>"
    if s.get("format"):
        rows += f"<tr><th>Format</th><td>{html.escape(s['format'])}</td></tr>"
    if dim_text(s):
        rows += f"<tr><th>Dimensions</th><td>{html.escape(dim_text(s))}</td></tr>"
    if s.get("notes"):
        rows += f"<tr><th>Notes</th><td>{html.escape(s['notes'])}</td></tr>"
    rows += f"<tr><th>Source</th><td>{html.escape(s.get('source') or '')} \u00b7 checked {html.escape(s.get('checked') or '')}</td></tr>"
    return f"""<h2>{html.escape(s['title'])} \u2014 requirements</h2>
  <table class="spec">{rows}</table>
  <p class="note">Indicative only \u2014 always confirm on the official page of the form you are filling.</p>"""


def default_title(slug):
    return slug.replace("-", " ").title().replace("Kb", "KB").replace("Mb", "MB")


NAV_LINKS = ["compress-image-to-100kb", "compress-image-to-50kb", "compress-photo-to-50kb", "compress-jpg-to-100kb"]


def faq_items(kb):
    return [
        ("Is my image uploaded to a server?",
         "No. The compressor runs entirely in your browser (MozJPEG compiled to WebAssembly, with a Canvas fallback). Your files never leave your device — there is no server to send them to."),
        (f"What if {kb} KB is too small for the image?",
         "The tool first lowers JPEG quality until it fits, then reduces image dimensions if needed. If it still cannot reach the target, you'll see a clear message."),
        ("Which formats are supported?",
         "Anything your browser can decode — JPG, PNG, WebP and AVIF. The output is always a universally compatible JPEG."),
        ("What encoder is used?",
         "MozJPEG compiled to WebAssembly (open-source jSquash project) runs in your browser — better compression than the browser's built-in Canvas JPEG encoder at the same quality. If WebAssembly cannot load, the tool falls back to Canvas automatically."),
    ]


def faq_block(kb):
    return "\n".join(
        f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq_items(kb)
    )


def related_links(slug):
    picks = [p for p in NAV_LINKS if p != slug] + ["compress-image-to-20kb", "compress-image-to-200kb", "compress-image-to-500kb"]
    seen, out = set(), []
    for p in picks:
        if p not in seen and p != slug and p in KB_OF and len(out) < 6:
            seen.add(p)
            t = TITLE_OVERRIDE.get(p, (default_title(p), ""))[0]
            out.append(f'<a href="{p}.html">{t}</a>')
    return '<div class="grid">' + "".join(out) + "</div>"


def page(slug, kb, title, desc, lead):
    sid = SCENARIO_BY_SLUG.get(slug)
    s = SPEC_BY_ID.get(sid) if sid else None
    ds = f' data-scenario="{sid}"' if sid else ""
    spec_html = spec_section(s) if s else ""
    canonical = f"{BASE}/{slug}.html"
    ld = [{
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": f"{title} — {BRAND}",
        "url": canonical,
        "applicationCategory": "MultimediaApplication",
        "operatingSystem": "Any (browser)",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }, {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq_items(kb)
        ],
    }]
    nl = "".join(
        f'<a href="{s}.html">{TITLE_OVERRIDE.get(s, (default_title(s), ""))[0][:28]}</a>' for s in NAV_LINKS
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {BRAND}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="stylesheet" href="assets/style.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html">Pinch<span>KB</span></a>
  <nav class="top"><a href="index.html">All tools</a>{nl}</nav>
</div></header>
<main class="wrap">
  <h1>{title}</h1>
  <p class="lead">{lead}</p>
  <section class="tool" data-target-kb="{kb}"{ds}>
    <div class="row scenario-row"><label for="scenario">What is this file for?</label>
      <select id="scenario"><option value="">Custom — just a KB limit</option></select></div>
    <div id="specinfo" class="specinfo" style="display:none"></div>
    <div id="drop" class="dropzone"><div class="dz-hint">Drop images here, or click to browse</div></div>
    <input type="file" id="file" accept="image/*" multiple hidden>
    <div class="row">
      <label>Target size (KB): <input id="target" type="number" min="5" max="20480" value="{kb}"></label>
      <button id="go" disabled>Compress</button>
    </div>
    <ul id="results" class="results"></ul>
    <p class="note">100% in your browser — files are never uploaded. Free, no sign-up, no watermark.</p>
  </section>

  <section class="content">
    {spec_html}
    <h2>How to compress an image to {kb} KB</h2>
    <ol>
      <li>Drop your photo into the box above (or click to browse).</li>
      <li>The target size is already set to {kb} KB — press <strong>Compress</strong>.</li>
      <li>We search for the highest quality that still fits under {kb} KB — shrinking the image only when quality alone cannot get there.</li>
      <li>Download the result. Your file never leaves your device.</li>
    </ol>
    <h2>Why use {BRAND}</h2>
    <ul>
      <li><strong>You set the limit — we solve for it.</strong> Tell us the maximum size and the format; we pick the encoder settings (and shrink only if we must) to return the best-looking file that still fits.</li>
      <li><strong>No upload.</strong> All of it runs in your browser, so private photos stay on your computer.</li>
      <li><strong>Free, no sign-up.</strong> No account, no watermark, no limits.</li>
    </ul>
    <h2>FAQ</h2>
    {faq_block(kb)}
    <h2>Related tools</h2>
    {related_links(slug)}
  </section>
</main>
<footer><div class="wrap">© 2026 {BRAND} · <a href="index.html">All tools</a> · <a href="specs.html">Size specs</a> · <a href="privacy.html">Privacy</a> · <a href="terms.html">Terms</a> · <a href="mailto:chanix@qq.com">Contact</a></div></footer>
<script src="assets/app.js"></script>
</body>
</html>
"""


def index_page():
    grid = "".join(
        f'<a href="{s}.html">{TITLE_OVERRIDE.get(s, (default_title(s), ""))[0]}</a>' for s, _, _ in PAGES
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": BRAND,
        "url": BASE + "/",
    }
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compress an Image to an Exact KB Size — Best Quality That Fits | {BRAND}</title>
<meta name="description" content="Tell us the size limit — 20 KB, 50 KB, 100 KB, 200 KB, 500 KB — and get the best-quality JPEG that still fits. Runs in your browser; nothing is uploaded.">
<link rel="canonical" href="{BASE}/">
<link rel="stylesheet" href="assets/style.css">
<script type="application/ld+json">{json.dumps(ld)}</script>
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html">Pinch<span>KB</span></a>
  <nav class="top"><a href="index.html">All tools</a></nav>
</div></header>
<main class="wrap">
  <h1>Compress an image to an exact KB size</h1>
  <p class="lead">Tell us the limit — 20 KB, 50 KB, 100 KB, 200 KB, 500 KB… — and we return the best-quality JPEG that still fits. No upload, no sign-up, free.</p>
  <section class="tool" data-target-kb="100">
    <div class="row scenario-row"><label for="scenario">What is this file for?</label>
      <select id="scenario"><option value="">Custom — just a KB limit</option></select></div>
    <div id="specinfo" class="specinfo" style="display:none"></div>
    <div id="drop" class="dropzone"><div class="dz-hint">Drop images here, or click to browse</div></div>
    <input type="file" id="file" accept="image/*" multiple hidden>
    <div class="row">
      <label>Target size (KB): <input id="target" type="number" min="5" max="20480" value="100"></label>
      <button id="go" disabled>Compress</button>
    </div>
    <ul id="results" class="results"></ul>
    <p class="note">100% in your browser — files are never uploaded. Free, no sign-up, no watermark.</p>
  </section>
  <section class="content">
    <h2>Popular targets</h2>
    <div class="grid">{grid}</div>
    <h2>Official size requirements</h2>
    <p>SSC, IBPS, UPSC, NEET, TNPSC, PAN, passport, US visa, business licences and academic documents each have their own upload rules. Open the <a href="specs.html">size requirement library</a> — choose the form, and we set the KB limit, pixels and format for you.</p>
    <h2>How it works</h2>
    <p>You name the limit. We search for the highest quality that still fits at or under it, and only reduce the image dimensions when quality alone cannot get there. The output is always at or under your target size — the encoder, the settings and the math are our problem.</p>
    <h2>FAQ</h2>
    {faq_block(100)}
  </section>
</main>
<footer><div class="wrap">© 2026 {BRAND} · <a href="index.html">All tools</a> · <a href="specs.html">Size specs</a> · <a href="privacy.html">Privacy</a> · <a href="terms.html">Terms</a> · <a href="mailto:chanix@qq.com">Contact</a></div></footer>
<script src="assets/app.js"></script>
</body>
</html>
"""


PRIVACY_BODY = """<p>PinchKB is a browser-based tool. Files you select are processed entirely on your device using the browser's Canvas API. They are never uploaded, stored, or transmitted to any server.</p>
<h2>What we collect</h2>
<p>Nothing. PinchKB has no server, no accounts, no analytics, no cookies and no advertising trackers. We do not collect personal data.</p>
<h2>Third parties</h2>
<p>The site is hosted on GitHub Pages, which may keep standard server logs (IP address, user agent) as described in GitHub's privacy statement. We do not have access to those logs.</p>
<h2>Contact</h2>
<p>Questions: <a href="mailto:chanix@qq.com">chanix@qq.com</a></p>"""

TERMS_BODY = """<p>PinchKB is provided free of charge, "as is", without warranty of any kind. Use it at your own risk.</p>
<h2>Use</h2>
<p>You may use PinchKB for personal or commercial work. Do not attempt to abuse the service.</p>
<h2>No liability</h2>
<p>We are not responsible for any loss of data, quality loss or other damage resulting from use of the tool. Keep backups of your original files.</p>
<h2>Changes</h2>
<p>These terms may change without notice.</p>
<h2>Contact</h2>
<p><a href="mailto:chanix@qq.com">chanix@qq.com</a></p>"""


def legal_page(title, body):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {BRAND}</title>
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html">Pinch<span>KB</span></a>
  <nav class="top"><a href="index.html">All tools</a></nav>
</div></header>
<main class="wrap">
  <h1>{title}</h1>
  <section class="content">
    {body}
  </section>
</main>
<footer><div class="wrap">© 2026 {BRAND} · <a href="index.html">All tools</a> · <a href="specs.html">Size specs</a> · <a href="privacy.html">Privacy</a> · <a href="terms.html">Terms</a> · <a href="mailto:chanix@qq.com">Contact</a></div></footer>
</body>
</html>
"""


def specs_page():
    order = {"IN": 0, "US": 1, "CN": 2, "*": 3}
    blocks = ""
    for s in sorted(SPECS["scenarios"], key=lambda x: (order.get(x.get("country"), 9), x["id"])):
        blocks += f'<section id="{html.escape(s["id"])}" class="spec-block">{spec_section(s)}</section>\n'
    title = "Photo &amp; Document Size Requirements by Form (2026)"
    title_plain = "Photo & Document Size Requirements by Form (2026)"
    desc = "Upload size requirements by form — KB range, pixels, format and notes with sources: SSC, IBPS, UPSC, NEET, TNPSC, PAN, passport, US visa, business licences and academic documents."
    canonical = f"{BASE}/specs.html"
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title_plain, "url": canonical}
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {BRAND}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="stylesheet" href="assets/style.css">
<script type="application/ld+json">{json.dumps(ld)}</script>
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="brand" href="index.html">Pinch<span>KB</span></a>
  <nav class="top"><a href="index.html">All tools</a></nav>
</div></header>
<main class="wrap">
  <h1>Photo &amp; document size requirements by form</h1>
  <p class="lead">Every form wants its own KB range, pixel size and format. Pick your form below and PinchKB sets the limit and returns a file that meets it — in your browser, nothing uploaded.</p>
  <p class="note">Compiled from official notices and portal instructions (checked {html.escape(SPECS["meta"]["updated"])}). Indicative only — portals change rules; always confirm on the official page of the form you are filling.</p>
  <section class="content">
  {blocks}
  </section>
</main>
<footer><div class="wrap">© 2026 {BRAND} · <a href="index.html">All tools</a> · <a href="specs.html">Size specs</a> · <a href="privacy.html">Privacy</a> · <a href="terms.html">Terms</a> · <a href="mailto:chanix@qq.com">Contact</a></div></footer>
</body>
</html>
"""


def main():
    urls = [BASE + "/", BASE + "/specs.html"]
    for fn, t, b in (("privacy.html", "Privacy Policy", PRIVACY_BODY), ("terms.html", "Terms of Use", TERMS_BODY)):
        with open(os.path.join(ROOT, fn), "w", encoding="utf-8") as f:
            f.write(legal_page(t, b))
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_page())
    with open(os.path.join(ROOT, "specs.html"), "w", encoding="utf-8") as f:
        f.write(specs_page())
    for slug, kb, ov in PAGES:
        t = TITLE_OVERRIDE.get(slug, (default_title(slug), None))
        title = t[0]
        desc = t[1] or f"Compress an image to {kb} KB or less — tell us the limit and we return the best-quality JPEG that fits, in your browser. No upload, no sign-up."
        lead = t[1] or f"Your limit: {kb} KB. We find the best-quality JPEG that still fits under it — right in your browser, nothing uploaded."
        if slug.startswith("compress-jpg"):
            lead = f"Compress a JPG photo under {kb} KB in your browser — no upload, best quality that fits."
        if slug.startswith("compress-png"):
            lead = f"Compress a PNG image under {kb} KB in your browser — no upload. Output is JPEG for smallest size."
        with open(os.path.join(ROOT, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(page(slug, kb, title, desc, lead))
        urls.append(f"{BASE}/{slug}.html")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{u}</loc></url>")
    sm.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm))
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    print("built", len(urls), "urls")


if __name__ == "__main__":
    main()
