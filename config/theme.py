"""DEVX visual tokens and the shared Streamlit theme styles."""

COLORS = {
    "primary": "#1557A6",
    "primary_deep": "#123B70",
    "secondary": "#2878C8",
    "primary_tint": "#EAF3FC",
    "background": "#F5F7FA",
    "surface": "#FFFFFF",
    "text": "#0D1D2D",
    "muted": "#526174",
    "border": "#E2E8F0",
    "success": "#15966A",
    "warning": "#E69A32",
    "error": "#D94848",
    "code_bg": "#0F172A",
    "code_text": "#E2E8F0",
}

MAIN_CSS = r"""

:root {
  --devx-primary:#1557A6;
  --devx-primary-deep:#123B70;
  --devx-secondary:#2878C8;
  --devx-tint:#EAF3FC;
  --devx-bg:#F5F7FA;
  --devx-surface:#FFFFFF;
  --devx-text:#0D1D2D;
  --devx-muted:#526174;
  --devx-border:#E2E8F0;
  --devx-success:#15966A;
  --devx-warning:#E69A32;
  --devx-error:#D94848;
  --devx-code:#0F172A;
  --devx-sidebar:#123B70;
  --devx-sidebar-footer:#0F315B;
  --devx-sidebar-muted:#D4E4F5;
  --devx-sidebar-border:rgba(255,255,255,.18);
}

.devx-brand {display:flex;justify-content:center;padding:0 0 8px;margin:-15px 0 0;}
.devx-brand-logo {display:block;width:88px;max-width:100%;height:auto;}
.devx-icon {display:block;flex:none;}
.st-key-devx_sidebar {gap:5px !important;}
[class*="st-key-devx_nav_"] {min-height:32px;}
[class*="st-key-devx_nav_"] a {
  box-sizing:border-box;display:flex;align-items:center;min-height:32px;
  width:100%;padding:4px 10px;gap:9px;border-radius:9px;
  color:#d6e5f7 !important;text-decoration:none;
}
[class*="st-key-devx_nav_"] a p,.st-key-logout button p {font-size:13.5px;font-weight:400;}
[class*="st-key-devx_nav_"] a span[aria-hidden="true"] {font-size:19px !important;}
[class*="st-key-devx_nav_"] a:hover {background:rgba(255,255,255,.1) !important;}
[class*="st-key-devx_nav_"][class*="_active"] a {
  background:#205798 !important;color:white !important;box-shadow:inset 3px 0 0 #ebcb92;
}
[class*="st-key-devx_nav_"][class*="_active"] a p {font-weight:650;}
.st-key-logout button {justify-content:flex-start;padding:4px 10px;color:#d6e5f7;}
.st-key-nav_create button {background:white;color:#123B70;border:0;margin:2px 0 4px;}
.st-key-nav_create button:hover {background:#EAF3FC;color:#123B70;}
.nav-label,.nav-foot {font-size:10.5px;font-weight:600;color:#a9c4e7;padding:13px 10px 5px;letter-spacing:.115em;text-transform:uppercase;}
.nav-foot {border-top:1px solid var(--devx-sidebar-border);text-transform:none;letter-spacing:0;margin-top:10px;text-align:center;font-size:11px;}
.devx-page-heading { min-height:44px; margin:0 0 16px; }
.devx-page-heading h1 { font-size:24px !important; line-height:30px !important; margin:0 !important; padding:0 !important; }
.devx-eyebrow { color:#526174; font-size:11px; font-weight:500; letter-spacing:.03em; text-transform:uppercase; margin:0 0 4px; }
.devx-card { background:#fff; border:1px solid #E2E8F0; border-radius:12px; padding:18px; }
.devx-card + .devx-card { margin-top:12px; }
.devx-card-title { color:#0D1D2D; font-size:14px; font-weight:600; line-height:20px; }
.devx-card-copy { color:#526174; font-size:13px; line-height:20px; }
.devx-card-kicker { color:#526174; font-size:12px; line-height:18px; }
.devx-row { display:flex; align-items:center; justify-content:space-between; gap:12px; }
.devx-row-start { display:flex; align-items:center; gap:10px; }
.devx-badge { display:inline-flex; align-items:center; gap:5px; border-radius:999px; padding:4px 10px; font-size:11px; font-weight:500; line-height:16px; max-width:100%; overflow-wrap:anywhere; }
.devx-badge-blue { background:#EAF3FC; color:#123B70; }
.devx-badge-green { background:#E8F7F1; color:#0B6B4A; }
.devx-badge-amber { background:#FEF5E7; color:#8A5300; }
.devx-badge-red { background:#FDECEC; color:#9B1C1C; }
.devx-badge-gray { background:#F1F5F9; color:#526174; }
.devx-progress-row { display:flex; align-items:center; justify-content:space-between; color:#526174; font-size:12px; line-height:18px; }
.devx-project-progress-wide { background:#E2E8F0; height:7px; border-radius:99px; overflow:hidden; margin:5px 0 0; }
.devx-project-progress-wide span { display:block; height:100%; background:#1557A6; border-radius:99px; }
.devx-project-progress-wide .is-complete { background:#15966A; }
.devx-card-footer { display:flex; align-items:center; justify-content:flex-end; gap:8px; padding-top:12px; margin-top:12px; border-top:1px solid #E2E8F0; }
.devx-stat-card { min-height:123px; padding:18px 20px; }
.devx-stat-label { color:#526174; font-size:13px; line-height:20px; }
.devx-stat-value { color:#0D1D2D; font-size:36px; font-weight:700; line-height:42px; margin-top:8px; }
.devx-stat-indicator { width:32px; height:32px; border-radius:9px; display:grid; place-items:center; background:#EAF3FC; color:#123B70; }
.devx-stat-indicator.is-green { background:#E8F7F1; color:#0B6B4A; }
.devx-stat-indicator.is-amber { background:#FEF5E7; color:#8A5300; }
.devx-stat-indicator.is-blue { background:#EAF3FC; color:#123B70; }
.devx-note { display:flex; gap:10px; align-items:flex-start; border:1px solid #F2C77B; background:#FEF5E7; color:#8A5300; border-radius:10px; padding:12px 16px; font-size:13px; line-height:20px; }
.devx-info { display:flex; gap:10px; align-items:flex-start; border:1px solid #BBD8F2; background:#EAF3FC; color:#123B70; border-radius:10px; padding:12px 16px; font-size:13px; line-height:20px; }
.devx-subtitle {font-size:14px; color:#526174; margin-top:6px;}
.devx-page-heading {margin:0 0 6px}
.devx-card-title, .devx-card-copy, .devx-page-heading, .dx-content {overflow-wrap:anywhere}
.devx-card-copy {margin:5px 0;}
.devx-table-wrap {overflow-x:auto;}
.devx-row {flex-wrap:wrap;}
.devx-stat-card {min-height:109px; padding:14px 18px;}
.devx-stat-value {line-height:34px; font-variant-numeric:tabular-nums;}
.devx-stat-note {color:#526174; font-size:12px;}
h2 {font-size:19px !important;letter-spacing:-.02em;padding:8px 0 !important}
h1,h2,h3 {letter-spacing:-.02em;}
[data-testid="stMainBlockContainer"] {max-width:1280px;padding:0 28px 34px;}
[data-testid="stHeader"] {background:transparent; height:0;pointer-events:none;}
[data-testid="stHeader"] button {pointer-events:auto;}
[data-testid="stToolbar"]:not(:has([data-testid="stExpandSidebarButton"])) {display:none;}
[data-testid="stExpandSidebarButton"] {position:fixed; top:12px;left:10px; background:white; border:1px solid #DCE4EE; padding:5px;}
[data-testid="stSidebar"][aria-expanded="true"] {width:260px !important;max-width:92vw !important;}
[data-testid="stSidebarHeader"] {height:30px;padding:4px 12px;}
[data-testid="stSidebarContent"] {padding:0 14px 24px;}
[data-testid="stSidebarContent"] [data-testid="stVerticalBlock"] {gap:4px;}

.st-key-topbar {
  max-width:none !important; min-height:64px;padding:8px 28px;margin:0 -28px 10px;width:calc(100% + 56px) !important;
  background:#fff;border-bottom:1px solid #dfE7f1;
}
.dx-context,.dx-avatar,.devx-row-start {display:flex;align-items:center;gap:10px;}
.dx-context {min-height:36px;color:#304c70;font-size:14px;font-weight:600;}
.dx-context span {overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:36vw;}
.dx-avatar {width:33px;aspect-ratio:1;flex-shrink:0;justify-content:center;object-fit:cover;
  background:#dfebfb;border-radius:50%;font-size:13px;font-weight:700;color:#164f9e;}
.dx-person .dx-avatar {width:64px;font-size:23px;}
.dx-person {gap:16px;}
.st-key-top_identity {border-left:1px solid #dae4f1;padding-left:16px;}
.st-key-top_identity button {padding:0 3px;}
.st-key-top_notifications button {color:#184c8f;padding:5px;}
.st-key-top_profile button p {font-size:14px;}
body:has(button[aria-label="Expand sidebar"]) .st-key-topbar {padding-left:60px;}
[class*="st-key-panel_"],[class*="st-key-card_"],.st-key-deliverables,.st-key-hero,.st-key-conversation,
[data-testid="stExpander"],[data-testid="stForm"] {background:#fff;border-color:#DCE4EE !important;border-radius:12px;}
.st-key-hero {padding:clamp(18px,2.3vw,34px) !important; position:relative;overflow:hidden;}
.dx-intro {color:#1557A6;font-size:12px;font-weight:700;display:flex;align-items:center;gap:9px;text-transform:uppercase;letter-spacing:.07em;}
.dx-intro:before {content:"";width:18px;height:3px;background:#EF8A30;border-radius:2px;}
.dx-hero-title {color:#102D52;letter-spacing:-.04em;font-size:clamp(26px,2.4vw,36px) !important;font-weight:700;line-height:1.18 !important;padding:12px 0 !important;max-width:640px}
.dx-hero-title span {color:#1557A6;}
.dx-hero-body {max-width:590px;font-size:15px;line-height:1.55;color:#526174; margin-bottom:8px;}
.dx-assistant {display:flex;align-items:center;gap:14px; margin:0 0 6px;}
.dx-assistant img {width:48px;height:48px;object-fit:contain;}
.dx-assistant h1 {font-size:21px !important;line-height:1.3 !important;padding:0 !important;overflow-wrap:anywhere;}
.dx-assistant h1,.devx-page-heading h1,.dx-hero-title {margin:0!important;}
.st-key-progress_panel .st-key-deliverables {padding:0!important; border:none!important;}
.stCaptionContainer p, [data-testid="stCaptionContainer"] p, [data-testid="stCaptionContainer"] {color:#526174 !important;opacity:1 !important;}
[class*="st-key-dx_"] {background:white;}
.st-key-conversation [data-testid="stChatMessage"] {background:transparent;padding:10px 2px;gap:12px;}
.st-key-conversation [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background:#EAF3FC; padding:14px; border-radius:12px;}
.st-key-conversation [data-testid="stChatMessageAvatarUser"] {background:#1557A6;color:white}
.st-key-conversation [data-testid="stChatMessageContent"] {min-width:0;overflow-wrap:anywhere;}
.st-key-conversation [data-testid="stChatInput"] {border:1px solid #A9C2DF;border-radius:12px;}
.st-key-conversation [data-testid="stChatInput"]:focus-within {border-color:#1557A6;}
[class*="st-key-choice_"] button {background:#F3F8FE;color:#123B70;border-color:#BBD8F2; text-align:left;}
[class*="st-key-step_"] {gap:0!important;border-top:1px solid #EDF1F6;padding:6px 0 0;}
[class*="st-key-step_"] a {color:#123B70;}
.step-state {padding-left:33px;}
.dx-content {font-size:14px;line-height:1.55;color:#31435A;}
.dx-content ul {padding-left:20px;margin:4px 0 8px}
.dx-content li {margin:4px 0;}
.dx-content strong {color:#123B70;}
.dx-section {font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#1557A6;font-weight:600;}
@media (max-width:1130px) {
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-conversation,.st-key-dx_sql,.st-key-dx_model)) {
    flex-wrap:wrap !important;gap:12px!important;
 }
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-conversation,.st-key-dx_sql,.st-key-dx_model)) > [data-testid="stColumn"] {
    flex:1 1 100%!important; width:100%!important; min-width:100%!important;
 }
 .st-key-new_conversation button {white-space:normal;}
}
@media (max-width:970px) {
 [data-testid="stMainBlockContainer"] {padding:0 16px 35px;}

 .st-key-hero {padding:18px !important;}
}
@media (max-width:730px) {

 .devx-stat-card {min-height:90px;padding:10px 12px;}
 .devx-stat-value {font-size:26px !important;}
 .devx-stat-label {font-size:12px;}
 .devx-stat-indicator {display:none;}
 .dx-hero-title {font-size:25px !important;}
 .dx-hero-body {font-size:14px;}
}

/* Le cadre d'accès reprend la composition en deux volets des maquettes DEVX. */
body:has(.st-key-auth_layout) [data-testid="stMainBlockContainer"] {padding-bottom:0;}
.st-key-auth_layout {
  width:min(1130px,100%) !important;margin:clamp(20px,5.5dvh,78px) auto;
  background:#fff;border-radius:26px;overflow:hidden;
  box-shadow:0 22px 75px rgba(24,60,110,.105),0 2px 5px rgba(17,53,93,.04),0 0 0 1px #e0e8f2;
  animation:dx-arrive .55s cubic-bezier(.25,.85,.25,1);
}
.st-key-auth_layout:has(.st-key-guest) {margin-block:max(24px,calc((100dvh - clamp(635px,82dvh,770px))/2 - 8px));}
.st-key-auth_layout:has(.st-key-register_email) {margin-block:24px;}
.st-key-auth_layout > div {gap:0;}
.st-key-auth_layout:has(.devx-auth-visual) {
  background:linear-gradient(90deg,#0b2d5f 49.26%,#fff 49.26%);
}
.devx-auth-visual {
  display:flex; flex-direction:column; justify-content:space-between;align-items:flex-start;
  position:relative;overflow:hidden;isolation:isolate;
  padding:clamp(26px,4dvh,48px) clamp(32px,4vw,58px);
  min-height:clamp(635px,82dvh,770px);
  background:radial-gradient(ellipse at 77% 54%,#195da7 0%,#123f7c 43%,#0b2d5f 78%);
}
.devx-auth-visual:before,.devx-auth-visual:after {
  content:"";position:absolute;pointer-events:none;z-index:-1;inset:0;
  background-image:radial-gradient(#a7d8ff55 .8px,transparent .9px);
  background-size:20px 20px;mask-image:linear-gradient(125deg,transparent 25%,#000 62%,transparent);
}
.devx-auth-visual:after {inset:-300px -295px auto auto;width:500px;aspect-ratio:1;opacity:.45;
  background:none;border:1px solid #b0d8ff4d;border-radius:50%;
  box-shadow:0 0 0 32px #20518c,0 0 0 33px #b0d8ff45,0 0 0 66px #154580,0 0 0 67px #b0d8ff33;}
.devx-auth-logo {display:block;width:110px;height:auto;margin-bottom:25px;}
.devx-auth-pitch {color:white;font-size:clamp(38px,4.1vw,59px);line-height:1.04;
  font-weight:720;letter-spacing:-.047em;}
.devx-auth-pitch span {color:#9ed7ff;}
.devx-auth-visual p {color:#e1ecff;max-width:420px;font-size:16px;line-height:1.55;margin:16px 0 0;}
.dx-blueprint {width:116%;margin:4px -8%;height:auto;display:block;max-height:320px;object-fit:contain;}
.devx-auth-foot {display:flex;align-items:center;gap:12px;color:#e2eeff;font-size:13px;font-weight:550;letter-spacing:.025em;}
.devx-auth-foot i {width:5px;height:5px;border-radius:50%;background:#ebc68e;}
.st-key-auth_panel {max-width:490px;margin:0 auto;padding:32px clamp(32px,3vw,48px);}
.st-key-auth_panel:has(.st-key-register_email) {max-width:535px;}
.auth-heading {margin-bottom:10px;}
.auth-heading h1 {margin:0;padding:0 !important;color:#102d50;font-size:clamp(30px,2.7vw,36px) !important;line-height:1.2;letter-spacing:-.04em;}
.auth-heading p {color:#566981;font-size:15px;line-height:1.5;margin:9px 0 0;}
.st-key-auth_panel label p {color:#173352;font-weight:600;font-size:14px;}
.st-key-auth_panel input {min-height:44px;font-size:15px;}
.st-key-auth_panel input::placeholder {color:#687b93;}
.st-key-auth_panel button {font-weight:600;}
.st-key-login_submit button,.st-key-guest button,.st-key-register_submit button,.st-key-reset_submit button {
  min-height:46px;border-radius:11px;
}
.st-key-login_submit button,.st-key-register_submit button,.st-key-reset_submit button {margin-top:6px;box-shadow:0 4px 12px #165cc024;}
.st-key-to_register button,.st-key-forgot button,.st-key-back_login button {color:#1353a7;padding:0;}
.st-key-to_register button p,.st-key-forgot button p,.st-key-back_login button p {font-size:14px;}
.auth-divider {display:flex;align-items:center;gap:14px;font-size:13px;color:#526174;}
.auth-divider:before,.auth-divider:after {content:"";flex:1;height:1px;background:#e3eaf3;}
.auth-caption {text-align:center;font-size:13px;line-height:1.55;color:#5b6e85;max-width:320px;margin:auto;}
.st-key-guest button {color:#153967;background:#f8fbff;}
.st-key-guest button:hover {background:#edf5ff;}
.devx-page-heading h1 {font-size:28px !important;line-height:1.24 !important;color:#102d52;letter-spacing:-.035em;}
.devx-subtitle {line-height:1.6;}
.devx-card-title {font-size:16px;line-height:1.45;font-weight:650;color:#132f50;}
.devx-card-copy,.dx-content {font-size:14px;line-height:1.6;}
.devx-row-start {flex-wrap:wrap;}
.devx-badge {font-weight:600;font-size:12px;}
.devx-card,[class*="st-key-panel_"],[class*="st-key-card_"],[class*="st-key-dx_"],
.st-key-hero,.st-key-deliverables,.st-key-conversation {
  border-radius:16px;border-color:#dfe7f1 !important;
  box-shadow:0 3px 8px rgba(12,52,105,.025), inset 0 1px 1px #fff;
}
[class*="st-key-panel_"],[class*="st-key-card_"],[class*="st-key-dx_"],.st-key-conversation {padding:clamp(16px,1.7vw,24px) !important;}
.devx-page-heading,.dx-assistant {animation:dx-arrive .35s cubic-bezier(.25,.85,.25,1);}
button,a {transition:background-color .2s cubic-bezier(.3,.8,.4,1),transform .18s cubic-bezier(.3,.8,.4,1);}
button:active:not(:disabled) {transform:scale(.985);}
@keyframes dx-arrive {from {opacity:0;transform:translateY(6px);}to {opacity:1;transform:none;}}
@media(prefers-reduced-motion: reduce) {
  .devx-page-heading,.dx-assistant,.st-key-auth_layout,button,a {animation:none;transition:none;}
}
@media(max-width:970px) {
 .st-key-topbar {margin:0 -16px 6px;padding:8px 16px;width:calc(100% + 32px) !important;}
 .st-key-auth_panel {padding:28px 26px;}
 .devx-auth-visual p {font-size:15px;}
 .dx-context span {max-width:24vw;}
}
@media(max-width:850px) {
 .st-key-top_mode {display:none !important;}
 .st-key-auth_layout:has(.devx-auth-visual) {max-width:540px;background:#fff;margin:18px auto;}
 .st-key-auth_layout > div > div:has(.devx-auth-visual) {flex-wrap:wrap !important;}
 .st-key-auth_layout > div > div > div:has(.devx-auth-visual),.st-key-auth_layout > div > div > div:has(.st-key-auth_panel) {
   flex:1 1 100% !important;width:100% !important;min-width:100% !important;
 }
 .devx-auth-visual {min-height:0;padding:15px 26px;flex-direction:row;align-items:center;}
 .devx-auth-visual .dx-blueprint,.devx-auth-visual .devx-auth-pitch,.devx-auth-visual p {display:none;}
 .devx-auth-logo {width:84px;margin:0;}
 .devx-auth-foot {font-size:12px;}
}
@media(max-width:730px) {
 .st-key-topbar {min-height:56px;gap:5px !important;padding-left:50px;}
 .dx-context {font-size:12px;gap:5px;}
 .dx-context span {max-width:35vw;}
 .st-key-top_identity {padding-left:6px;}
 .st-key-top_profile button p {display:none;}
 .auth-heading p {font-size:14px;}
 .st-key-auth_panel {padding:24px 20px;}
 .devx-page-heading h1 {font-size:24px !important;}
 .devx-card-title {font-size:15px;}
}
@media(max-width:430px) {
 .devx-auth-foot {max-width:132px;text-align:right;display:block;}
 .devx-auth-foot i {display:block;width:0;height:0;}
 .st-key-to_register button p,.st-key-forgot button p {font-size:12px;}
 .auth-caption {font-size:12px;}
 .dx-context .devx-icon {display:none;}
}

.st-key-hero:has(.dx-welcome) {
  background:linear-gradient(112deg,#fff 42%,#eaf4ff);
  padding:26px 32px !important;
}
.dx-welcome .dx-hero-title {font-size:clamp(28px,2.4vw,35px) !important;padding:10px 0 !important;overflow-wrap:anywhere;}
.dx-welcome .dx-hero-body {margin:0;}
.dx-current {display:flex;align-items:center;gap:10px;font-size:13px;color:#365779;}
.dx-current strong {display:block;font-size:16px;color:#143861;overflow-wrap:anywhere;}
.dx-dashboard-art {position:relative;display:flex;align-items:center;justify-content:center;min-height:202px;}
.dx-dashboard-art .dx-blueprint {position:absolute;width:112%;max-height:247px;margin:0;filter:drop-shadow(0 14px 17px #1257a721);}
.dx-dashboard-art:before {content:"";position:absolute;inset:-40px;background:radial-gradient(#3170ba36 .85px,transparent .95px) center/17px 17px;mask-image:radial-gradient(#000,transparent 82%);}
.st-key-panel_empty .devx-row-start {flex-wrap:nowrap;gap:16px;}
.dx-feature-icon {display:grid;place-items:center;border-radius:13px;width:46px;height:46px;flex-shrink:0;background:#eaf3ff;}
.dx-step {display:flex;align-items:flex-start;gap:14px;}
.dx-step .dx-feature-icon {height:32px;width:32px;font-size:13px;color:#0c509e;font-weight:700;border-radius:10px;}
.dx-step .devx-card-title {font-size:15px;}
.devx-stat-label {font-weight:500;}
.devx-stat-value {font-size:30px !important;}
.devx-stat-card {min-height:106px;}
.dx-section {font-size:11px;margin:4px 0;}
.devx-page-heading .dx-intro {margin-bottom:6px;}
[class*="st-key-spec_section_"] {border-top:1px solid #e3ebf5;padding:12px 0 0;}
[class*="st-key-panel_event_"] {padding:13px 20px !important;}
.devx-stat-card {container-type:inline-size;}
@container(max-width:140px) {
  .devx-stat-indicator {display:none;}
}
.st-key-devx_sidebar a:focus-visible {outline:2px solid #ffffff;outline-offset:2px;}
.st-key-dx_sql code {font-size:13px;}
.st-key-dx_sql .token.keyword {color:#154f9b !important;}
.st-key-dx_sql .token.string {color:#0c6747 !important;}
.st-key-dx_sql .token.operator {color:#943600 !important;}
.st-key-dx_sql .token.comment {color:#4a607e !important;}
.devx-card-copy,.dx-content,.devx-row-start strong {overflow-wrap:anywhere;min-width:0;}
.st-key-panel_recovery {border-left:4px solid #d08b29 !important;}
@media(max-width:960px) {
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-panel_start) {
    flex-wrap:wrap !important;gap:12px!important;
 }
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-panel_start) > [data-testid="stColumn"] {
    flex:1 1 100%!important; min-width:100%!important;
 }
}

.dx-empty {text-align:center;display:flex;flex-direction:column;align-items:center;gap:6px;padding:8px;}
@media(max-width:1120px) {
 .st-key-hero:has(.dx-welcome) {padding:22px !important;}
 .dx-dashboard-art .dx-blueprint {width:127%;}
}
@media(max-width:725px) {
 .dx-dashboard-art {display:none;}
 .st-key-hero:has(.dx-welcome) {background:linear-gradient(120deg,white,#eaf4ff);padding:16px !important;}
 .dx-welcome .dx-hero-title {font-size:25px !important;}
 .devx-stat-card {min-height:90px;}
 .st-key-auth_layout:has(.st-key-register_email) {margin-top:12px;}
}
@media(max-height:810px) {
 .st-key-devx_sidebar {gap:2px !important;}
 .nav-label {padding:10px 10px 4px;}
}
"""
