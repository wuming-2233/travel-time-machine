"""CSS builder for v10 renderer — matched to 张家界 reference gold standard"""
import math

def build_css(c1, c2, c3, gold, has_hero):
    """Build the complete CSS with dynamic colors — 张家界 reference quality"""
    r1, g1, b1 = int(c1[1:3],16), int(c1[3:5],16), int(c1[5:7],16)
    r2, g2, b2 = int(c2[1:3],16), int(c2[3:5],16), int(c2[5:7],16)
    rg, gg, bgold = int(gold[1:3],16), int(gold[3:5],16), int(gold[5:7],16)
    # Hero gradient stops derived from c2 — cohesive per-city dark theme (like reference)
    h1r, h1g, h1b = int(r2*0.28), int(g2*0.36), int(b2*0.28)
    h2r, h2g, h2b = int(r2*0.14), int(g2*0.18), int(b2*0.14)
    hero_gradient = f'linear-gradient(165deg,#{h1r:02x}{h1g:02x}{h1b:02x} 0%,#{h2r:02x}{h2g:02x}{h2b:02x} 40%,{c2} 100%)'

    return f""":root{{
  --bg:#F9F8F4;--surf:#FFFFFF;--surf2:#F1EEE5;--ink:#1C1914;--mu:#6B6356;--fa:#A09885;--bd:#E6E2D8;
  --ac:{c1};--ac2:{c2};--gold:{gold};--ac-bg:{c3};
  --warn:#D84315;--warn-bg:#FFF5F0;
  --serif:'Newsreader','Noto Serif SC','Source Han Serif SC','Songti SC',serif;
  --sans:'Inter','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;
  --mono:'JetBrains Mono','Cascadia Code',monospace;
  --r:8px;--rl:14px;--rx:20px;
}}
*,*::before,*::after{{margin:0;padding:0;box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{font-family:var(--sans);background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased;line-height:1.7}}
h1,h2,.serif{{font-family:var(--serif);letter-spacing:-0.03em}}
h1{{font-size:clamp(2.6rem,6vw,5rem);font-weight:800;line-height:1.06}}
h2{{font-size:clamp(1.5rem,2.5vw,2rem);font-weight:700;line-height:1.2}}
h3{{font-size:1.1rem;font-weight:700}}
.label{{font-size:0.72rem;font-weight:700;text-transform:uppercase;letter-spacing:0.14em;color:var(--ac);margin-bottom:0.5rem;display:block}}
.body{{font-size:0.95rem;color:var(--mu);line-height:1.75;max-width:60ch}}
.small{{font-size:0.82rem;color:var(--mu)}}

.hero{{position:relative;min-height:90vh;display:flex;align-items:flex-end;padding:5rem 2.5rem 4rem;overflow:hidden;background:{hero_gradient}}}
.hero-bg-decor{{position:absolute;top:-30%;right:-15%;width:70vw;height:70vw;border-radius:50%;background:radial-gradient(circle,rgba({r1},{g1},{b1},0.25) 0%,transparent 60%);animation:heroFloat 18s ease-in-out infinite}}
@keyframes heroFloat{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(25px,-15px)}}}}
.hero-mountain{{position:absolute;bottom:0;left:5%;width:90%;height:40%;background:linear-gradient(180deg,transparent 0%,rgba({r1},{g1},{b1},0.15) 30%,rgba({rg},{gg},{bgold},0.12) 60%,rgba(0,0,0,0.3) 100%);clip-path:polygon(0% 100%,5% 50%,15% 30%,25% 55%,35% 20%,50% 45%,65% 25%,75% 50%,85% 35%,100% 60%,100% 100%)}}
.hero-content{{position:relative;z-index:2;max-width:880px}}
.hero .badge{{display:inline-block;background:rgba({rg},{gg},{bgold},0.2);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);padding:0.35rem 1.1rem;border-radius:2rem;font-size:0.8rem;font-weight:600;color:rgba({rg},{gg},{bgold},0.95);margin-bottom:1.25rem;border:1px solid rgba({rg},{gg},{bgold},0.25)}}
.hero h1{{color:#fff;margin-bottom:0.75rem}}
.hero-soft{{display:block;font-weight:300;opacity:0.6;font-size:0.55em;margin-top:0.2rem}}
.hero .sub{{font-size:1.05rem;color:rgba(255,255,255,0.75);max-width:560px;line-height:1.75;margin-bottom:1.5rem}}
.hero-actions{{display:flex;gap:0.75rem;flex-wrap:wrap;margin-bottom:2rem}}
.hero-stats{{display:flex;gap:2.5rem;flex-wrap:wrap}}
.hero-stat-num{{font-family:var(--serif);font-size:2rem;font-weight:800;color:var(--gold);line-height:1}}
.hero-stat-label{{font-size:0.72rem;color:rgba(255,255,255,0.55);text-transform:uppercase;letter-spacing:0.08em;margin-top:0.2rem}}
.hero-meta{{display:flex;gap:1.5rem;flex-wrap:wrap;margin-bottom:1.5rem}}
.hero-meta-item{{display:flex;align-items:center;gap:0.4rem;font-size:0.85rem;color:rgba(255,255,255,0.65)}}

.social-bar{{display:flex;gap:2rem;justify-content:center;flex-wrap:wrap;padding:2rem 1.5rem;background:var(--surf);border-top:1px solid var(--bd);border-bottom:1px solid var(--bd);text-align:center}}
.social-item{{text-align:center;min-width:100px}}
.social-num{{font-family:var(--serif);font-size:2rem;font-weight:800;color:var(--ac);line-height:1}}
.social-lbl{{font-size:0.7rem;color:var(--fa);text-transform:uppercase;letter-spacing:0.08em;margin-top:0.2rem}}

.cta-btn{{display:inline-flex;align-items:center;gap:0.5rem;padding:0.85rem 2.2rem;border-radius:2rem;font-size:1rem;font-weight:700;cursor:pointer;text-decoration:none;transition:all 0.25s;border:none}}
.cta-btn-primary{{background:var(--ac);color:#fff}}
.cta-btn-primary:hover{{transform:translateY(-1px);box-shadow:0 6px 24px rgba({r1},{g1},{b1},0.35)}}
.cta-btn-outline{{background:transparent;color:#fff;border:1.5px solid rgba(255,255,255,0.4)}}
.cta-btn-outline:hover{{transform:translateY(-1px);background:rgba(255,255,255,0.1)}}
.cta-btn-gold{{background:var(--gold);color:#1C1914}}
.cta-btn-gold:hover{{transform:translateY(-1px);box-shadow:0 6px 24px rgba({rg},{gg},{bgold},0.35)}}
.cta-btn-dark{{background:var(--ink);color:#fff}}
.cta-btn-dark:hover{{opacity:0.88}}

.wrap{{max-width:880px;margin:0 auto;padding:0 1.5rem 4rem}}
.section{{padding:3rem 0}}
.divider{{height:1px;background:var(--bd);margin:1rem 0}}

.checklist-card{{background:var(--warn-bg);border:1px solid rgba(216,67,21,0.15);border-left:4px solid var(--warn);border-radius:var(--rl);padding:1.75rem;margin-top:1rem}}
.checklist-card h3{{margin-bottom:0.75rem;color:var(--warn)}}
.pretrip-todo{{list-style:none;padding:0}}
.todo-item{{display:flex;align-items:flex-start;gap:0.6rem;padding:0.5rem 0;border-bottom:1px solid rgba(216,67,21,0.1);font-size:0.92rem}}
.todo-item:last-child{{border-bottom:none}}
.todo-item input[type=checkbox]{{margin-top:0.25rem;accent-color:var(--warn)}}
.todo-deadline{{font-family:var(--mono);font-size:0.72rem;font-weight:700;color:var(--warn);background:rgba(216,67,21,0.1);padding:0.15rem 0.55rem;border-radius:1rem;white-space:nowrap}}
.reminder-badge{{display:inline-block;font-size:0.65rem;font-weight:600;color:var(--warn);background:var(--warn-bg);padding:0.15rem 0.55rem;border-radius:1rem;margin-left:0.5rem;white-space:nowrap}}

.weather-row{{display:flex;gap:0.65rem;flex-wrap:wrap;margin-top:1rem}}
.weather-pill{{background:var(--surf);border:1px solid var(--bd);border-radius:2rem;padding:0.6rem 1.2rem;font-size:0.84rem;display:flex;align-items:center;gap:0.5rem;transition:border-color 0.2s}}
.weather-pill:hover{{border-color:var(--ac)}}
.weather-icon{{font-size:1.3rem}}

.info-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:0.75rem;margin-top:1rem}}
.info-card{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);padding:1.25rem;transition:border-color 0.2s}}
.info-card:hover{{border-color:var(--ac)}}

.budget-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:0.75rem;margin-top:1rem}}
.budget-item{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);padding:1.25rem 1rem;text-align:center;transition:transform 0.2s,box-shadow 0.2s}}
.budget-item:hover{{transform:translateY(-2px);box-shadow:0 4px 12px rgba(0,0,0,0.05);border-color:var(--ac)}}
.budget-pct{{font-family:var(--serif);font-size:1.8rem;font-weight:800;color:var(--ac);line-height:1}}
.budget-lbl{{font-size:0.72rem;color:var(--mu);margin-top:0.2rem;text-transform:uppercase;letter-spacing:0.06em}}
.budget-bar{{height:3px;background:var(--bd);border-radius:2px;overflow:hidden;margin-top:0.4rem}}
.budget-fill{{height:100%;background:var(--ac);border-radius:2px}}

.day-card{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--rl);margin-bottom:1rem;overflow:hidden;transition:transform 0.25s,box-shadow 0.25s}}
.day-card:hover{{transform:translateY(-2px);box-shadow:0 6px 24px rgba(0,0,0,0.06)}}
.day-head{{padding:1.5rem 2rem;display:flex;align-items:flex-start;gap:1.25rem;background:linear-gradient(135deg,var(--ac-bg),var(--surf2));border-bottom:1px solid var(--bd)}}
.day-num{{font-family:var(--serif);font-size:3.5rem;font-weight:800;color:var(--ac);line-height:1;min-width:3.5rem}}
.day-img{{width:130px;height:86px;object-fit:cover;border-radius:var(--r);flex-shrink:0;margin-left:auto;border:2px solid var(--surf);box-shadow:0 2px 8px rgba(0,0,0,0.08);transition:transform 0.3s}}
.day-card:hover .day-img{{transform:scale(1.04)}}
.day-title h3{{margin-bottom:0.1rem}}
.day-date{{font-size:0.78rem;color:var(--fa)}}
.day-theme{{display:inline-block;font-size:0.7rem;color:var(--gold);font-weight:700;text-transform:uppercase;letter-spacing:0.1em;margin-top:0.25rem}}
.day-body{{padding:1.25rem 2rem;display:grid;grid-template-columns:repeat(3,1fr);gap:1.25rem}}
.day-slot{{position:relative}}
.day-time{{font-size:0.65rem;font-weight:700;text-transform:uppercase;letter-spacing:0.12em;color:var(--ac);margin-bottom:0.3rem}}
.day-spot{{font-weight:700;font-size:0.95rem;margin-bottom:0.2rem}}
.day-desc{{font-size:0.83rem;color:var(--mu);line-height:1.55;margin-bottom:0.2rem}}
.day-tags{{display:flex;gap:0.35rem;flex-wrap:wrap;margin-top:0.35rem}}
.day-tag{{font-size:0.62rem;padding:0.12rem 0.5rem;border-radius:1rem;font-weight:600}}
.day-tag-time{{background:var(--ac-bg);color:var(--ac)}}
.day-tag-ticket{{background:#FBF3DB;color:#956400}}
.day-tag-transport{{background:#E8F0FE;color:#1565C0}}
.day-tag-warn{{background:var(--warn-bg);color:var(--warn)}}
.day-dining{{padding:0 2rem 1.25rem;display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:0.75rem}}
.dining-card{{background:var(--surf2);border-radius:var(--r);padding:1rem;border:1px solid var(--bd)}}
.meal-type{{font-size:0.62rem;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;color:var(--gold);margin-bottom:0.25rem}}
.place-name{{font-weight:700;font-size:0.9rem}}
.dish{{font-size:0.78rem;color:var(--mu);margin-top:0.3rem}}

.food-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:0.75rem;margin-top:1rem}}
.food-card{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);padding:1.25rem;transition:border-color 0.2s,transform 0.2s}}
.food-card:hover{{border-color:var(--ac);transform:translateY(-1px)}}
.food-name{{font-weight:700;font-size:0.95rem;margin-bottom:0.15rem}}
.food-meta{{font-size:0.76rem;color:var(--mu)}}
.food-price{{font-weight:700;color:var(--ac);margin-top:0.5rem;font-size:0.9rem}}
.food-note{{font-size:0.78rem;color:var(--mu);margin-top:0.35rem;line-height:1.45}}

.hotel-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:0.75rem;margin-top:1rem}}
.hotel-card{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--r);border-left:3px solid var(--ac);padding:1.25rem;transition:transform 0.2s,box-shadow 0.2s}}
.hotel-card:hover{{transform:translateY(-1px);box-shadow:0 4px 12px rgba(0,0,0,0.04)}}
.hotel-tier{{font-size:0.62rem;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;color:var(--gold);margin-bottom:0.25rem}}
.hotel-name{{font-weight:700;font-size:0.95rem}}
.hotel-area{{font-size:0.78rem;color:var(--mu);margin-top:0.15rem}}
.hotel-price{{font-weight:700;color:var(--ac);margin-top:0.5rem}}
.hotel-note{{font-size:0.78rem;color:var(--mu);margin-top:0.35rem;line-height:1.45}}

.tips-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:0.65rem;margin-top:1rem}}
.tip-card{{background:var(--ac-bg);border-radius:var(--r);padding:1.1rem;transition:transform 0.2s}}
.tip-card:hover{{transform:translateY(-1px)}}
.tip-icon{{font-size:1.3rem;margin-bottom:0.4rem}}

.map-frame{{background:var(--surf);border:1px solid var(--bd);border-radius:var(--rl);overflow:hidden;margin-top:1rem}}
#map{{width:100%;height:420px;z-index:1}}
.route-pin{{background:transparent!important;border:none!important}}
.route-pin__num{{display:flex;align-items:center;justify-content:center;width:28px;height:28px;background:var(--ac);color:#fff;border-radius:50%;font-size:0.75rem;font-weight:700;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,0.2)}}

.cta-block{{text-align:center;padding:3.5rem 0;border-top:2px solid var(--bd)}}
.cta-block h2{{margin-bottom:0.75rem}}
.cta-row{{display:flex;gap:0.75rem;justify-content:center;flex-wrap:wrap;margin-top:1rem}}

footer{{text-align:center;padding:2.5rem 1.5rem;border-top:1px solid var(--bd);color:var(--fa);font-size:0.78rem}}
.disclaimer{{background:var(--surf2);border-radius:var(--r);padding:1.25rem;margin-top:1rem;font-size:0.8rem;color:var(--mu);line-height:1.6;border:1px dashed var(--bd)}}
.disclaimer strong{{color:var(--warn)}}

.reveal{{opacity:0;transform:translateY(20px);transition:opacity 0.65s cubic-bezier(0.16,1,0.3,1),transform 0.65s cubic-bezier(0.16,1,0.3,1)}}
.reveal.in{{opacity:1;transform:translateY(0)}}

@media(max-width:768px){{
  .hero{{padding:3rem 1.25rem 2.5rem;min-height:75vh}}
  .hero h1{{font-size:2.2rem}}
  .hero .sub{{font-size:0.92rem;max-width:100%}}
  .hero-actions{{flex-direction:column;gap:0.5rem}}
  .hero-actions .cta-btn{{justify-content:center;width:100%}}
  .hero-stats{{gap:1.25rem}}
  .hero-stat-num{{font-size:1.5rem}}
  .hero-meta{{flex-direction:column;gap:0.5rem}}
  .day-body{{grid-template-columns:1fr;gap:0.75rem}}
  .day-head{{padding:1rem 1.25rem}}
  .day-img{{width:100px;height:66px}}
  .day-dining{{padding:0 1.25rem 1rem;grid-template-columns:1fr}}
  .food-grid{{grid-template-columns:1fr 1fr}}
  .budget-grid{{grid-template-columns:repeat(3,1fr)}}
  .social-bar{{gap:1.25rem;padding:1.5rem 1rem}}
  .social-num{{font-size:1.5rem}}
  .wrap{{padding:0 1rem 2.5rem}}
  .section{{padding:2rem 0}}
  .cta-row{{flex-direction:column;align-items:stretch}}
  .cta-row .cta-btn{{justify-content:center}}
  .info-grid{{grid-template-columns:1fr 1fr}}
  #map{{height:320px}}
}}
@media(max-width:420px){{
  .food-grid{{grid-template-columns:1fr}}
  .budget-grid{{grid-template-columns:repeat(2,1fr)}}
  .tips-grid{{grid-template-columns:1fr}}
  .info-grid{{grid-template-columns:1fr}}
  .day-img{{width:90px;height:60px;margin-left:0}}
}}"""

