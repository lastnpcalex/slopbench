"""Official 14-point Slopstrap benchmark specification, categories, tiers, and presets."""

from __future__ import annotations

from typing import Any, Dict, List

CATEGORIES: List[Dict[str, Any]] = [
    {"id": "chrome", "name": "Chrome & Glow", "short": "Chrome", "elements": [1, 2, 3, 8]},
    {"id": "type", "name": "Typography & Prose", "short": "Type & Prose", "elements": [5, 6, 7, 14]},
    {"id": "furniture", "name": "UI Furniture & Grids", "short": "UI & Grids", "elements": [4, 9, 10]},
    {"id": "hype", "name": "Hype & Social Proof", "short": "Hype & Proof", "elements": [11, 12, 13]},
]

SLOP_ELEMENTS: List[Dict[str, Any]] = [
    {
        "id": 1,
        "code": "01",
        "name": "Blinking Status Indicators",
        "tag": ".slop-status / .slop-dot",
        "category": "chrome",
        "categoryLabel": "Chrome & Glow",
        "weight": 1.0,
        "shortDesc": "Pulsing dual-ring ping dots projecting artificial real-time urgency onto static UI.",
        "auditCue": "Look for animate-ping/pulse dots, 'All Systems Operational', 'AI Engine Active', or 'Live' badges.",
        "fix": "Replace decorative pulsing dots with static status indicators bound to real /health or process telemetry.",
    },
    {
        "id": 2,
        "code": "02",
        "name": "Fat Left Borders",
        "tag": ".slop-border-l-*",
        "category": "chrome",
        "categoryLabel": "Chrome & Glow",
        "weight": 1.0,
        "shortDesc": "Thick 3px-8px+ purple, cyan, emerald, or rainbow left accent stripes on cards and callouts.",
        "auditCue": "Look for border-l-4, border-l-8, inset left box-shadows, or thick colored/gradient left stripes.",
        "fix": "Use uniform 1px hairline borders around containers or subtle surface contrast instead of thick left stripes.",
    },
    {
        "id": 3,
        "code": "03",
        "name": "Shiny Buttons",
        "tag": ".slop-btn",
        "category": "chrome",
        "categoryLabel": "Chrome & Glow",
        "weight": 1.0,
        "shortDesc": "Gradient CTAs with sliding shimmer sheen, glowing box-shadows, and sparkle/rocket copy.",
        "auditCue": "Look for bg-gradient buttons, animated sheen, conic beams, or 'Generate with AI' / 'Book a Demo' emoji CTAs.",
        "fix": "Use solid high-contrast primary buttons with crisp hover states and plain verb labels without sparkles or glow.",
    },
    {
        "id": 4,
        "code": "04",
        "name": "Eyebrow Pills & Micro-Badges",
        "tag": ".slop-pill / .slop-badge",
        "category": "furniture",
        "categoryLabel": "UI Furniture & Grids",
        "weight": 1.0,
        "shortDesc": "Rounded-full eyebrow pills ('Introducing v2.0') and dense micro-badges ('AI-POWERED', 'BETA').",
        "auditCue": "Look for rounded-full pills above headlines, 'MOST POPULAR', 'EARLY ACCESS', '10X FASTER', 'SOC2'.",
        "fix": "Remove decorative announcement pills and badge clutter; promote only genuinely actionable metadata in plain text.",
    },
    {
        "id": 5,
        "code": "05",
        "name": "Gradient Typography",
        "tag": ".slop-text-gradient",
        "category": "type",
        "categoryLabel": "Typography & Prose",
        "weight": 1.0,
        "shortDesc": "Background-clipped technicolor gradient headlines paired with washed-out slate-400 body copy.",
        "auditCue": "Look for bg-clip-text text-transparent headlines bleeding purple/cyan/magenta or #030712+#6366f1 defaults.",
        "fix": "Set headlines in crisp solid ink with intentional typographic weight and legible body contrast.",
    },
    {
        "id": 6,
        "code": "06",
        "name": "One Arbitrary Italic Serif Word",
        "tag": ".slop-serif-emphasis",
        "category": "type",
        "categoryLabel": "Typography & Prose",
        "weight": 1.0,
        "shortDesc": "A single Instrument Serif / Playfair / Georgia italic word dropped inside a sans-serif headline.",
        "auditCue": "Look for one italicized serif word inside an otherwise sans-serif H1-H3 headline.",
        "fix": "Keep headlines in one cohesive typeface family; use weight, scale, or wording for emphasis instead of font-switching.",
    },
    {
        "id": 7,
        "code": "07",
        "name": "Handwritten Marker Underlines",
        "tag": ".slop-underline",
        "category": "type",
        "categoryLabel": "Typography & Prose",
        "weight": 1.0,
        "shortDesc": "Decorative inline SVG swoops, CSS mask-image squiggles, or wavy marker underlines.",
        "auditCue": "Look for hand-drawn SVG swoop paths, mask-image squiggles, or wavy marker highlights beneath buzzwords.",
        "fix": "Drop decorative swoop SVGs and wavy underlines; rely on clear hierarchy and concise phrasing.",
    },
    {
        "id": 8,
        "code": "08",
        "name": "Frosted Cards & Nested Glass",
        "tag": ".slop-card / .slop-card-beam / .slop-card-nested",
        "category": "chrome",
        "categoryLabel": "Chrome & Glow",
        "weight": 1.0,
        "shortDesc": "Backdrop-blur glassmorphism, cards nested inside cards, 110px blur orbs, and rotating border beams.",
        "auditCue": "Look for backdrop-blur cards, card-inside-card nesting, blur-[80px+] radial orbs, or rotating conic border beams.",
        "fix": "Flatten nested containers into clean section spacing and single-level surfaces without ambient blur blobs.",
    },
    {
        "id": 9,
        "code": "09",
        "name": "Alerts & Callouts",
        "tag": ".slop-alert",
        "category": "furniture",
        "categoryLabel": "UI Furniture & Grids",
        "weight": 1.0,
        "shortDesc": "Frosted/bordered callout banners combining emojis with 'AI Insight' or 'Pro Tip'.",
        "auditCue": "Look for emoji-prefixed callout boxes ('AI Insight:', 'Pro Tip:', 'Deployment Ready:').",
        "fix": "Use plain, purpose-named notice blocks only for genuine warnings or state changes, without emoji prefixes.",
    },
    {
        "id": 10,
        "code": "10",
        "name": "Bento Grid",
        "tag": ".slop-bento / .slop-grid-3",
        "category": "furniture",
        "categoryLabel": "UI Furniture & Grids",
        "weight": 1.0,
        "shortDesc": "Asymmetrical 12-column feature grids (7/5, 8/4, 4/4/4) fracturing simple copy into glowing boxes.",
        "auditCue": "Look for asymmetrical multi-tile Bento grids (col-span-7 + col-span-5, or 3-up glowing feature tiles).",
        "fix": "Use linear sections, structured tables, or clean two-column layouts sized to the actual content.",
    },
    {
        "id": 11,
        "code": "11",
        "name": "Arbitrary Stat Counters",
        "tag": ".slop-stat-card / data-slop-count",
        "category": "hype",
        "categoryLabel": "Hype & Social Proof",
        "weight": 1.0,
        "shortDesc": "Vanity KPI counters like 99.99% uptime, 10x, 14.8M+ users, and +420% YoY badges.",
        "auditCue": "Look for big vanity numbers (99.99%, 10x, 2M+, +420% YoY) in stat cards.",
        "fix": "Display only real, verifiable telemetry or measured benchmarks with units and provenance.",
    },
    {
        "id": 12,
        "code": "12",
        "name": "Infinite Startup Logo Marquee",
        "tag": "data-slop-marquee",
        "category": "hype",
        "categoryLabel": "Hype & Social Proof",
        "weight": 1.0,
        "shortDesc": "'Trusted by innovative teams' scrolling marquee packed with OpenAI, Vercel, Stripe, Linear, YC.",
        "auditCue": "Look for scrolling logo tracks or clusters of OpenAI/Anthropic/Vercel/Stripe/YC/Linear logos.",
        "fix": "Omit synthetic logo clouds; cite only real customers or integrations with explicit permission.",
    },
    {
        "id": 13,
        "code": "13",
        "name": "Auto-Generated Fake Testimonials",
        "tag": "data-slop-testimonials",
        "category": "hype",
        "categoryLabel": "Hype & Social Proof",
        "weight": 1.0,
        "shortDesc": "5-star quotes from Sarah Chen, Marcus Vance, or Elena Rostova praising '10x synergy' and velocity.",
        "auditCue": "Look for 5-star cards, 'Verified Human', AI persona names, and 'accelerated our velocity / game-changing'.",
        "fix": "Remove placeholder quotes and synthetic personas completely.",
    },
    {
        "id": 14,
        "code": "14",
        "name": "Extraneous Body Copy That Almost Makes Sense",
        "tag": "data-slop-prose",
        "category": "type",
        "categoryLabel": "Typography & Prose",
        "weight": 1.0,
        "shortDesc": "'It's not just X — it's Y' framing, heavy em-dash density, and frictionless paradigm-shift prose.",
        "auditCue": "Look for 'not just X — it's Y', high em-dash density, and buzzwords like tapestry, landscape, seamless.",
        "fix": "State concrete mechanics, inputs, outputs, and limits in direct prose without contrastive fluff or buzzwords.",
    },
]

ELEMENTS_BY_ID: Dict[int, Dict[str, Any]] = {el["id"]: el for el in SLOP_ELEMENTS}

PRESETS: Dict[str, str] = {
    "plumbing": """<!DOCTYPE html>
<html lang="en">
<head>
  <title>Bob's Local Plumbing & Pipe Repair</title>
  <style>
    body { font-family: Arial, Helvetica, sans-serif; color: #222; max-width: 720px; margin: 40px auto; padding: 0 16px; line-height: 1.6; }
    header { border-bottom: 1px solid #ccc; padding-bottom: 12px; margin-bottom: 24px; }
    .cta { display: inline-block; background: #1d4ed8; color: #fff; padding: 10px 16px; text-decoration: none; border-radius: 4px; margin-right: 8px; }
    .service-list { padding-left: 20px; }
    footer { margin-top: 36px; border-top: 1px solid #ddd; padding-top: 12px; font-size: 14px; color: #555; }
  </style>
</head>
<body>
  <header>
    <h1>Bob's Local Plumbing &amp; Pipe Repair</h1>
    <p>Serving the greater Springfield area since 1998. Honest hourly rates, licensed technicians, and we actually pick up the phone when your basement is flooding.</p>
    <p>
      <a class="cta" href="#estimate">Request a Free Estimate</a>
      <a href="tel:5550192834">Call (555) 019-2834</a>
    </p>
  </header>

  <main>
    <h2>Our Services</h2>
    <ul class="service-list">
      <li><strong>Leak Detection:</strong> We find leaky pipes behind drywall and fix them properly.</li>
      <li><strong>Water Heaters:</strong> Same-day repair and replacement for tank and tankless units.</li>
      <li><strong>Drain Cleaning:</strong> Commercial augers for kitchen sinks, tubs, and main sewer lines.</li>
    </ul>

    <h2>Weekend Hours</h2>
    <p>Open Saturday 8:00 AM to 4:00 PM. Emergency shut-off calls answered 24 hours a day. Licensed &amp; Insured #PL-48219.</p>
  </main>

  <footer>
    <p>Bob's Local Plumbing — 412 Oak Street, Springfield. Family owned and operated.</p>
  </footer>
</body>
</html>""",
    "saas": """<!-- Typical Tailwind SaaS Analytics Dashboard (Triggers 6/14 Elements: 01, 02, 04, 08, 10, 11) -->
<div class="min-h-screen bg-slate-950 text-slate-100 p-6">
  <header class="flex items-center justify-between mb-6">
    <div class="flex items-center gap-3">
      <h1 class="text-xl font-semibold">MetricPulse Workspace</h1>
      <span class="rounded-full bg-indigo-500/20 px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wider text-indigo-300">
        BETA
      </span>
      <span class="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-semibold text-emerald-300">
        SOC2 TYPE II
      </span>
    </div>
    <div class="flex items-center gap-2 text-xs text-emerald-400">
      <span class="relative flex h-2.5 w-2.5">
        <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
        <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
      </span>
      All Systems Operational
    </div>
  </header>

  <!-- Asymmetrical 12-col Bento Grid -->
  <section class="grid grid-cols-12 gap-4 mb-6">
    <div class="col-span-7 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-5 border-l-4 border-l-indigo-500">
      <p class="text-xs text-slate-400 uppercase">API Availability</p>
      <p class="text-3xl font-bold mt-1" data-count="99.99">99.99%</p>
      <span class="text-xs text-emerald-400">▲ +0.04% MoM</span>
    </div>

    <div class="col-span-5 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-5">
      <p class="text-xs text-slate-400 uppercase">Active Workspaces</p>
      <p class="text-3xl font-bold mt-1" data-count="1280000">1.2M+</p>
      <span class="text-xs text-emerald-400">▲ +142% YoY</span>
      <!-- Nested card inside frosted card -->
      <div class="mt-3 rounded-xl border border-white/10 bg-slate-900/60 p-3 text-xs">
        Regional cluster sync nominal across us-east-1 and eu-west-1.
      </div>
    </div>

    <div class="col-span-4 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-4">
      <p class="text-xs text-slate-400">Median Query Latency</p>
      <p class="text-2xl font-bold">14ms</p>
    </div>
    <div class="col-span-4 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-4">
      <p class="text-xs text-slate-400">Events Ingested</p>
      <p class="text-2xl font-bold">4.8M+</p>
    </div>
    <div class="col-span-4 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-4">
      <p class="text-xs text-slate-400">Throughput Gain</p>
      <p class="text-2xl font-bold">10x faster</p>
    </div>
  </section>
</div>""",
    "yc": """<!-- YC AI Startup Landing Page (Triggers 11/14 Elements: omits 02 Fat Left Borders, 07 Marker Underlines, 09 Alerts) -->
<main class="bg-zinc-950 text-white px-6 py-16">
  <!-- Eyebrow Pill + Blinking Status -->
  <div class="flex items-center justify-center gap-3 mb-6">
    <span class="rounded-full border border-purple-500/40 bg-purple-500/10 px-4 py-1 text-xs font-semibold">
      ✨ Introducing v2.4 — Now with Agentic Workflows
    </span>
    <span class="inline-flex items-center gap-2 text-xs text-emerald-400">
      <span class="animate-ping h-2 w-2 rounded-full bg-emerald-400"></span>
      AI Engine Active
    </span>
  </div>

  <!-- Gradient Headline + One Arbitrary Italic Serif Word -->
  <h1 class="text-5xl font-bold text-center bg-gradient-to-r from-purple-400 via-pink-400 to-cyan-400 bg-clip-text text-transparent">
    Ship agents at <em class="font-serif italic text-white">unprecedented</em> velocity.
  </h1>

  <!-- Extraneous LLM Body Copy -->
  <p class="mt-4 max-w-2xl mx-auto text-center text-slate-400">
    In today's rapidly evolving operational landscape, your stack isn't just software — it's a living tapestry of frictionless alignment. We orchestrate a holistic, next-generation paradigm shift that lets modern teams supercharge workflows effortlessly at scale — without compromise.
  </p>

  <!-- Shiny Gradient CTA Buttons -->
  <div class="mt-8 flex justify-center gap-4">
    <button class="rounded-full bg-gradient-to-r from-purple-600 to-cyan-500 px-6 py-3 font-semibold shadow-lg shadow-purple-500/40 shimmer">
      ✨ Generate with AI →
    </button>
    <button class="rounded-full border border-white/20 px-6 py-3 font-semibold">
      🚀 Book a Demo
    </button>
  </div>

  <!-- Infinite Startup Logo Marquee -->
  <section class="mt-14 overflow-hidden" data-slop-marquee>
    <p class="text-center text-xs uppercase tracking-widest text-zinc-400 mb-4">
      Trusted by innovative teams at the world's leading companies
    </p>
    <div class="marquee flex gap-10 opacity-75">
      <span>OpenAI</span><span>Anthropic</span><span>Vercel</span><span>Stripe</span><span>Y Combinator</span><span>Linear</span><span>Supabase</span><span>Figma</span>
    </div>
  </section>

  <!-- Bento Grid + Frosted Nested Cards + Vanity Stat Counters -->
  <section class="mt-14 grid grid-cols-12 gap-4 bento-grid">
    <div class="col-span-7 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-xl p-6">
      <span class="rounded-full bg-purple-500/20 px-2 py-0.5 text-xs uppercase">AI-POWERED</span>
      <h3 class="text-xl font-bold mt-2">Autonomous Reasoning Mesh</h3>
      <div class="mt-4 rounded-xl border border-white/10 bg-black/30 p-4">
        Nested telemetry container with spotlight glow.
      </div>
    </div>
    <div class="col-span-5 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-xl p-6">
      <p class="text-4xl font-bold" data-count="99.99">99.99%</p>
      <p class="text-xs text-slate-400">Uptime • ▲ +420% YoY across 2.9M+ users</p>
    </div>
  </section>

  <!-- Auto-Generated Fake Testimonials -->
  <section class="mt-14 grid grid-cols-3 gap-4">
    <article class="rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-5">
      <div class="text-amber-400">★★★★★ <span class="text-xs text-emerald-400">✓ Verified Human</span></div>
      <p class="mt-2 text-sm text-slate-300">"This platform radically accelerated our velocity and unlocked 10x synergy across key stakeholders."</p>
      <p class="mt-3 text-xs font-semibold">Dr. Sarah Chen — VP of Product at NexusAI</p>
    </article>
    <article class="rounded-2xl border border-white/10 bg-white/5 backdrop-blur-md p-5">
      <div class="text-amber-400">★★★★★ <span class="text-xs text-emerald-400">✓ Verified Human</span></div>
      <p class="mt-2 text-sm text-slate-300">"It's not just a tool — it's a game-changing paradigm shift for moving the needle."</p>
      <p class="mt-3 text-xs font-semibold">Marcus Vance — Founder &amp; CEO at ApexFlow</p>
    </article>
  </section>
</main>""",
    "overdrive": """<!-- FULL SLOPSTRAP OVERDRIVE (Triggers ALL 14/14 Official Slopstrap Elements) -->
<section class="bg-slate-950 text-white p-8">
  <!-- 01 Blinking Status + 04 Eyebrow Pill -->
  <div class="flex flex-wrap items-center gap-3 mb-6">
    <span class="slop-pill rounded-full px-4 py-1 text-xs font-semibold">✨ Introducing v4.2 — Now Available →</span>
    <span class="slop-badge rounded-full px-2.5 py-0.5 text-xs">MOST POPULAR</span>
    <span class="slop-badge rounded-full px-2.5 py-0.5 text-xs">10X FASTER</span>
    <span class="slop-status inline-flex items-center gap-2">
      <span class="slop-dot animate-ping h-2.5 w-2.5 rounded-full bg-emerald-400"></span>
      All Systems Operational • AI Engine Active • RGB Overclocked
    </span>
  </div>

  <!-- 05 Gradient Typography + 06 One Arbitrary Italic Serif Word + 07 Handwritten Marker Underline -->
  <h1 class="slop-text-gradient bg-gradient-to-r from-fuchsia-400 via-purple-400 to-cyan-400 bg-clip-text text-transparent text-5xl font-extrabold">
    Make your site look
    <em class="slop-serif-emphasis font-serif italic" style="font-family: 'Instrument Serif', serif;">unmistakably</em>
    <span class="slop-underline decoration-wavy relative inline-block">
      vibecoded
      <svg viewBox="0 0 180 14" fill="none" class="w-full h-3"><path d="M2 10 Q90 1 178 9" stroke="#f472b6" stroke-width="3"/></svg>
    </span>.
  </h1>

  <!-- 14 Extraneous Body Copy -->
  <p class="mt-4 text-slate-400" data-slop-prose>
    It's not just a CSS framework — it's a load-bearing accelerant in today's rapidly evolving operational landscape. Your stack isn't just software — it's a living tapestry where frictionless workflows quietly converge. We orchestrate a holistic, seamless ecosystem — effortlessly unlocking next-generation momentum at scale.
  </p>

  <!-- 03 Shiny Buttons -->
  <div class="mt-6 flex gap-3">
    <button class="slop-btn bg-gradient-to-r from-purple-600 via-fuchsia-500 to-cyan-500 px-6 py-3 rounded-full shimmer shadow-lg shadow-purple-500/50">
      ✨ Generate with AI →
    </button>
    <button class="slop-btn conic-beam px-6 py-3 rounded-full">
      ⚡ Conic Rainbow Beam • Book a Demo
    </button>
  </div>

  <!-- 02 Fat Left Borders + 09 Alerts & Callouts -->
  <div class="mt-6 space-y-3">
    <div class="slop-alert slop-border-l-purple border-l-4 border-purple-500 backdrop-blur-md p-4 rounded-xl">
      <strong>✨ AI Insight:</strong> We detected 0% purple gradients on your page and automatically injected 14.
    </div>
    <div class="slop-alert slop-border-l-rainbow border-l-8 p-4 rounded-xl" style="border-left: 6px solid #06b6d4;">
      <strong>🚀 Deployment Ready:</strong> Your landing page now looks identical to 12,400 other YC batches. ⚡ Pro Tip: Add more em-dashes.
    </div>
  </div>

  <!-- 10 Bento Grid + 08 Frosted Nested Cards + 11 Arbitrary Stat Counters -->
  <div class="slop-bento grid grid-cols-12 gap-4 mt-8">
    <div class="col-span-7 slop-card slop-card-beam backdrop-blur-xl rounded-2xl border border-white/15 p-6">
      <h3 class="font-bold">⚡ Glass Card + Rotating Conic Border Beam</h3>
      <div class="slop-card-nested rounded-xl border border-white/10 bg-white/5 p-4 mt-3">
        📦 Card inside a card
        <div class="slop-card-nested rounded-lg border border-white/10 p-3 mt-2">
          ✨ Card inside a card inside a card
        </div>
      </div>
    </div>
    <div class="col-span-5 slop-stat-card slop-card backdrop-blur-xl rounded-2xl border border-white/15 p-6" data-slop-count="99.99">
      <div class="text-4xl font-bold">99.99%</div>
      <div class="text-xs text-slate-400">Uptime or something ▲ +0.04% MoM</div>
      <div class="text-3xl font-bold mt-4">14.8M+</div>
      <div class="text-xs text-slate-400">Users, probably ▲ +420% YoY</div>
    </div>
  </div>

  <!-- 12 Infinite Startup Logo Marquee -->
  <div class="mt-8" data-slop-marquee>
    <p class="text-xs uppercase text-slate-400">Trusted by innovative teams at the world's leading companies</p>
    <div class="animate-marquee flex gap-8 mt-2">
      <span>OpenAI</span><span>ANTHROPIC</span><span>Vercel</span><span>stripe</span><span>Y Combinator</span><span>supabase</span><span>Figma</span><span>Linear</span><span>Framer</span>
    </div>
  </div>

  <!-- 13 Auto-Generated Fake Testimonials -->
  <div class="mt-8 grid grid-cols-2 gap-4" data-slop-testimonials="6">
    <div class="slop-card backdrop-blur-md p-5 rounded-xl border border-white/10">
      <div>★★★★★ ✓ Verified Human</div>
      <p>"This product radically accelerated our velocity while reducing pain points and moving the needle."</p>
      <strong>Dr. Sarah Chen — VP of Product at NexusAI</strong>
    </div>
    <div class="slop-card backdrop-blur-md p-5 rounded-xl border border-white/10">
      <div>★★★★★ ✓ Verified Human</div>
      <p>"We immediately unlocked 10x synergy and measurable ROI from day one. Genuinely delightful!"</p>
      <strong>Elena Rostova — Head of Growth at QuantumScale</strong>
    </div>
  </div>
</section>""",
}


def classify_tier(detected_count: int) -> Dict[str, str]:
    """Return classification tier label, CSS class, and verdict for 0..14 detected elements."""
    if detected_count <= 0:
        return {
            "label": "Artisanal Human HTML",
            "cls": "tier-0",
            "verdict": "Zero Slopstrap elements detected. Grounded, intentional craft.",
        }
    if detected_count <= 3:
        return {
            "label": "Lightly Vibed",
            "cls": "tier-1",
            "verdict": "Minor traces of modern SaaS tropes. Mostly grounded and legible.",
        }
    if detected_count <= 6:
        return {
            "label": "Standard SaaS Boilerplate",
            "cls": "tier-2",
            "verdict": "Classic Tailwind dashboard profile. Predictable SaaS chrome.",
        }
    if detected_count <= 10:
        return {
            "label": "Hastily Vibecoded",
            "cls": "tier-3",
            "verdict": "Heavy concentration of LLM UI reflexes. Looks single-prompted.",
        }
    if detected_count <= 13:
        return {
            "label": "YC Demo Day Singularity",
            "cls": "tier-4",
            "verdict": "Peak AI startup convergence. Indistinguishable from generic templates.",
        }
    return {
        "label": "Certified Machine-God Slop (14/14)",
        "cls": "tier-5",
        "verdict": "100% Slopstrap saturation achieved. Every official trope is firing simultaneously.",
    }
