"""Shared visual language for the LMS Streamlit demo."""

PRIMARY = "#548d05"
PRIMARY_DARK = "#365f00"
PRIMARY_LIGHT = "#eef6e5"
BACKGROUND = "#F7F7F7"
SURFACE = "#FFFFFF"
TEXT_PRIMARY = "#1F2937"
TEXT_MUTED = "#64748B"
SUCCESS = "#16A34A"
WARNING = "#F59E0B"
ERROR = "#DC2626"


def inject_theme(st) -> None:
    """Apply stable CSS classes instead of coupling to Streamlit internals."""
    st.markdown(
        f"""
        <style>
        .stApp {{ background:linear-gradient(180deg,#F8FBFF 0,#F5F8FC 28rem); color: {TEXT_PRIMARY}; }}
        .block-container {{ max-width:1280px; padding:1.75rem 2rem 2.5rem; }}
        h1,h2,h3 {{ letter-spacing:-.02em; }}
        .lms-topbar {{ display:flex; justify-content:space-between; align-items:center;
          background:{SURFACE}; border:1px solid #E2E8F0; border-radius:14px;
          padding:.8rem 1.25rem; margin-bottom:1.5rem; box-shadow:0 2px 10px rgba(15,23,42,.05); }}
        .lms-brand {{ color:{PRIMARY_DARK}; font-size:1.15rem; font-weight:750; margin:0; }}
        .lms-subtitle {{ color:{TEXT_MUTED}; font-size:.86rem; margin:.15rem 0 0; }}
        .lms-role {{ color:{PRIMARY_DARK}; background:{PRIMARY_LIGHT}; border-radius:999px;
          padding:.3rem .7rem; font-size:.78rem; font-weight:700; }}
        .lms-account {{ display:flex; align-items:center; gap:.65rem; color:{TEXT_MUTED}; }}
        .lms-account small {{ display:block; color:{TEXT_MUTED}; font-size:.72rem; margin-top:.12rem; }}
        .lms-avatar {{ width:34px; height:34px; display:grid; place-items:center; border-radius:50%; background:{PRIMARY_LIGHT}; color:{PRIMARY_DARK}; font-weight:800; }}
        .lms-notice {{ color:{PRIMARY}; font-size:1.1rem; }}
        .lms-page-title {{ color:{TEXT_PRIMARY}; font-size:1.65rem; font-weight:750; margin:0 0 .35rem; }}
        .lms-section-title {{ color:{TEXT_PRIMARY}; font-size:1.15rem; font-weight:700;
          margin:1.35rem 0 .75rem; }}
        .course-card {{ background:{SURFACE}; border:1px solid #E2E8F0; border-radius:14px;
          padding:1rem; min-height:156px; box-shadow:0 2px 10px rgba(15,23,42,.045); }}
        .course-code {{ color:{PRIMARY}; font-size:.78rem; font-weight:750; letter-spacing:.04em; }}
        .course-name {{ color:{TEXT_PRIMARY}; font-size:1.05rem; font-weight:700; margin:.4rem 0; }}
        .course-meta {{ color:{TEXT_MUTED}; font-size:.85rem; line-height:1.45; }}
        .lms-empty {{ background:{SURFACE}; border:1px dashed #CBD5E1; border-radius:14px;
          color:{TEXT_MUTED}; padding:1.3rem; text-align:center; }}
        .lms-note {{ background:{PRIMARY_LIGHT}; border-left:4px solid {PRIMARY}; border-radius:8px;
          color:{TEXT_PRIMARY}; padding:.85rem 1rem; margin:.75rem 0; }}
        .dlu-header-banner {{ border-bottom-color:#E2E8F0; }}
        .dlu-logo-text, .dlu-logo-sub {{ color:{PRIMARY_DARK} !important; }}
        .dlu-black-nav {{ display:none !important; }}
        .section-green-title {{ color:{PRIMARY_DARK} !important; border-bottom-color:{PRIMARY} !important; }}
        .deeptutor-box {{ background:{PRIMARY_LIGHT} !important; border-left-color:{PRIMARY} !important; }}
        [data-testid="stSidebar"] {{ background:linear-gradient(160deg,#063b78,#002a5c 72%,#001d44); border-right:0; }}
        @media (min-width:851px) {{ [data-testid="stSidebar"][aria-expanded="true"] {{ position:sticky !important; top:0; align-self:flex-start; min-width:240px !important; width:240px !important; height:100vh !important; }} [data-testid="stSidebar"][aria-expanded="true"] > div:first-child {{ min-width:240px !important; width:240px !important; height:100vh !important; }} }}
        [data-testid="stSidebarContent"] {{ position:relative; height:100%; display:flex; flex-direction:column; }}
        [data-testid="stSidebarUserContent"] {{ min-height:0; flex:1; padding:1.2rem .8rem 1rem; }}
        [data-testid="stSidebar"] .st-key-sidebar_bottom_actions {{ position:absolute; right:.8rem; bottom:1rem; left:.8rem; }}
        [data-testid="stSidebarUserContent"] > div:first-child {{ display:flex; flex-direction:column; min-height:100%; height:100%; }}
        [data-testid="stSidebarUserContent"] .st-key-sidebar_bottom_actions {{ margin-top:auto; }}
         [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] p,
         [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] label,
         [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] [data-testid="stWidgetLabel"] p {{ color:#E7F1FF; }}
         [data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] > div,
         [data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] input {{ background:#fff; color:#0F2744; }}
         [data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] svg {{ fill:#0F2744; }}
        .sidebar-brand {{ display:flex; align-items:center; gap:.75rem; padding:.35rem .45rem 1.25rem; color:#fff; }}
        .sidebar-brand > span {{ width:38px; height:38px; display:grid; place-items:center; border-radius:11px; background:rgba(255,255,255,.12); color:#fff; font-size:1.35rem; }}
        .sidebar-brand strong {{ display:block; font-size:1.2rem; }} .sidebar-brand small {{ display:block; margin-top:.1rem; color:#B8D8FF; font-size:.76rem; }}
        [data-testid="stSidebar"] .stButton button {{ min-height:48px; padding:.7rem .9rem; text-align:left; border:0; background:transparent;
          color:#E7F1FF; border-radius:11px; font-weight:600; transition:background 180ms ease,color 180ms ease,transform 180ms ease; cursor:pointer; }}
        [data-testid="stSidebar"] .stButton button:hover {{ background:rgba(76,159,255,.22); color:#fff; transform:translateX(2px); }}
        [data-testid="stSidebar"] .stButton button[kind="primary"] {{ background:#087df5; color:#fff; border:0; box-shadow:0 6px 18px rgba(0,0,0,.12); }}
        [data-testid="stSidebar"] .stButton button[kind="primary"]:hover {{ background:#168cff; color:#fff; transform:none; }}
        [data-testid="stSidebar"] .st-key-sidebar_logout button:hover {{ background:#FEF2F2; color:{ERROR}; }}
        [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{ background:{PRIMARY} !important; border-color:{PRIMARY} !important; color:#fff !important; }}
        [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {{ background:{PRIMARY_DARK} !important; border-color:{PRIMARY_DARK} !important; color:#fff !important; }}
        .student-welcome {{ min-height:190px; display:flex; align-items:center; justify-content:space-between; overflow:hidden;
          border-radius:20px; padding:1.7rem 2rem; color:#fff; background:linear-gradient(115deg,{PRIMARY_DARK},#1976D2 62%,#42A5F5); box-shadow:0 12px 24px rgba(21,101,192,.18); }}
        .student-welcome span {{ font-size:.8rem; opacity:.85; }} .student-welcome h1 {{ margin:.35rem 0; color:#fff; font-size:1.8rem; }}
        .student-welcome p {{ margin:0; opacity:.9; }} .welcome-orbit {{ width:112px; height:112px; display:grid; place-items:center; border:1px solid rgba(255,255,255,.3); border-radius:50%; font-size:2rem; transform:rotate(-12deg); }}
        .welcome-orbit span {{ font-size:3.2rem; opacity:.35; }}
        .verified-topbar {{ display:flex; align-items:center; justify-content:space-between; gap:1rem; min-height:58px; padding:.7rem 0 1rem; margin-bottom:.55rem; border-bottom:1px solid #DCE6F5; }}
        .verified-topbar-kicker {{ display:block; color:#4F46E5; font-size:.68rem; font-weight:800; letter-spacing:.11em; }}
        .verified-topbar strong {{ display:block; margin-top:.12rem; color:#0F2453; font-size:1rem; overflow-wrap:anywhere; }}
        .verified-session-status {{ flex:none; border:1px solid #BBF7D0; border-radius:999px; padding:.38rem .66rem; color:#166534; background:#F0FDF4; font-size:.78rem; font-weight:700; white-space:nowrap; }}
        .verified-dashboard-header {{ display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:1rem 1.15rem;
          margin:0 0 .75rem; border:1px solid #D9E4FF; border-radius:14px; background:#FFFFFF; }}
        .verified-dashboard-header p {{ margin:0 0 .35rem; color:#4F46E5; font-size:.72rem; font-weight:800; letter-spacing:.09em; }}
        .verified-dashboard-header h1 {{ margin:0; color:#172554; font-size:1.25rem; }}
        .verified-dashboard-header span {{ display:block; margin-top:.45rem; color:#587095; }}
        .verified-dashboard-header strong {{ flex:none; color:#3730A3; background:#E0E7FF; border-radius:999px; padding:.5rem .8rem; font-size:.85rem; }}
        .learning-tab-header {{ display:flex; align-items:flex-start; justify-content:space-between; gap:1rem; margin:.4rem 0 1rem; padding:1.15rem 1.2rem; border:1px solid #D9E4FF; border-radius:16px; background:linear-gradient(110deg,#FFFFFF,#F0F6FF); }}
        .learning-tab-header p {{ margin:0 0 .3rem; color:#4F46E5; font-size:.72rem; font-weight:800; letter-spacing:.09em; }}
        .learning-tab-header h2 {{ margin:0; color:#102A55; font-size:1.45rem; }} .learning-tab-header small {{ display:block; max-width:46rem; margin-top:.35rem; color:#587095; font-size:.9rem; line-height:1.5; }}
        .learning-tab-header > span {{ flex:none; border-radius:999px; padding:.38rem .66rem; background:#E0E7FF; color:#3730A3; font-size:.78rem; font-weight:750; white-space:nowrap; }}
        .verified-empty-state {{ display:grid; place-items:center; gap:.45rem; min-height:154px; margin:.75rem 0; padding:1.4rem; border:1px dashed #B9CBE6; border-radius:16px; color:#526B8A; background:#FBFDFF; text-align:center; }}
        .verified-empty-state > span {{ display:grid; place-items:center; width:34px; height:34px; border:1px solid #C8D9F0; border-radius:50%; color:#1565C0; font-size:1.3rem; }}
        .verified-empty-state h3 {{ margin:0; color:#102A55; font-size:1rem; }} .verified-empty-state p {{ max-width:34rem; margin:0; line-height:1.5; }}
        .flashcard-study {{ min-height:220px; display:grid; align-content:center; gap:.8rem; padding:1.6rem; border:1px solid #D6E4F5; border-radius:18px; background:#F8FBFF; text-align:center; overflow-wrap:anywhere; }}
        .flashcard-study span {{ color:#1565C0; font-size:.75rem; font-weight:800; letter-spacing:.08em; }} .flashcard-study h3 {{ margin:0; color:#102A55; font-size:1.5rem; line-height:1.35; }} .flashcard-study.answer {{ min-height:auto; margin-top:1rem; background:#FFFFFF; }} .flashcard-study.answer p {{ margin:0; color:#334155; line-height:1.6; overflow-wrap:anywhere; }}
        [data-testid="stVerticalBlockBorderWrapper"]:has(.flashcard-study) {{ border-radius:20px; border-color:#DCE6F5; background:#FFFFFF; padding:1rem; box-shadow:0 8px 22px rgba(21,101,192,.06); }}
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .flashcard-study) [data-testid="stButton"] button {{ min-height:42px; border-radius:10px; }}
        @media (max-width: 850px) {{ :is([class*="st-key-previous_"], [class*="st-key-reveal_"], [class*="st-key-next_"]) :is([data-testid="stMarkdownContainer"], p) {{ white-space:normal; overflow:visible; text-overflow:clip; overflow-wrap:anywhere; }} }}
        @media (max-width: 850px) {{ [data-testid="stMetricValue"] :is([data-testid="stMarkdownContainer"], p) {{ white-space:normal; overflow:visible; text-overflow:clip; overflow-wrap:anywhere; }} }}
        [class*="st-key-course_card_"] {{ padding:.35rem; border:1px solid #DCE6F5; border-radius:15px; background:#fff;
          box-shadow:0 2px 10px rgba(15,23,42,.045); transition:transform 160ms ease,box-shadow 160ms ease,border-color 160ms ease; }}
        [class*="st-key-course_card_"]:hover {{ transform:translateY(-2px); border-color:#A5B4FC; box-shadow:0 10px 24px rgba(49,46,129,.10); }}
        [class*="st-key-course_card_"] button {{ min-height:64px; justify-content:flex-start; padding:.9rem; text-align:left; font-weight:750; }}
        [class*="st-key-course_card_"] + [data-testid="stCaptionContainer"] {{ margin:0 .9rem .55rem; color:#64748B; font-size:.78rem; }}
        .document-workspace-header {{ display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:.85rem 1.1rem;
          margin:0 0 .75rem; border:1px solid #D9E4FF; border-radius:14px; background:#FFFFFF; }}
        .document-workspace-header p {{ margin:0 0 .35rem; color:#4F46E5; font-size:.72rem; font-weight:800; letter-spacing:.09em; }}
        .document-workspace-header h1 {{ margin:0; color:#172554; font-size:1.25rem; }}
        .document-workspace-header span {{ display:block; margin-top:.25rem; color:#587095; font-size:.86rem; }}
        .document-workspace-header strong {{ flex:none; color:#3730A3; background:#E0E7FF; border-radius:999px; padding:.5rem .8rem; font-size:.85rem; }}
        .document-publication-card {{ display:flex; align-items:center; gap:.85rem; margin:.55rem 0; min-height:64px; padding:.7rem .85rem; border:1px solid #DCE6F5;
          border-radius:14px; background:#fff; box-shadow:0 2px 10px rgba(15,23,42,.035); }}
        .document-publication-icon {{ width:44px; height:44px; flex:0 0 44px; display:grid; place-items:center; border-radius:11px; color:#4338CA; background:#E0E7FF; }}
        .document-publication-card > div:not(.document-publication-icon) {{ min-width:0; flex:1; }} .document-publication-id {{ color:#51647E; font-size:.72rem; font-weight:750; letter-spacing:.04em; }}
        .document-publication-card h3 {{ overflow-wrap:anywhere; margin:.28rem 0; color:#172554; font-size:1rem; }}
        .document-publication-card p {{ overflow-wrap:anywhere; margin:0; color:#64748B; font-size:.78rem; line-height:1.45; }}
        .document-publication-status {{ flex:none; color:#166534; background:#DCFCE7; border-radius:999px; padding:.3rem .55rem; font-size:.73rem; font-weight:750; }}
        .login-shell {{ max-width:540px; margin:5vh auto 1.35rem; padding:2rem; border:1px solid #D9E4FF; border-radius:22px; background:linear-gradient(135deg,#FFFFFF,#EEF6FF); box-shadow:0 18px 42px rgba(30,41,59,.10); }}
        .login-brand {{ display:flex; align-items:center; gap:.55rem; color:#4338CA; font-size:1.1rem; font-weight:800; }}
        .login-shell p {{ margin:1.8rem 0 .45rem; color:#4F46E5; font-size:.72rem; font-weight:800; letter-spacing:.1em; }}
        .login-shell h1 {{ margin:0; color:#172554; font-size:2rem; }}
        .login-shell > span {{ display:block; margin-top:.65rem; color:#64748B; line-height:1.55; }}
        [data-testid="stExpander"], [data-testid="stForm"]:has([class*="st-key-moodle_login_token"]) {{ max-width:540px; margin-left:auto; margin-right:auto; }}
        [data-testid="stForm"] {{ padding:1.25rem; border-radius:16px; border-color:#D9E4FF; background:#fff; }}
        [data-testid="stForm"]:has([class*="st-key-quiz_answer_"]) {{ max-width:760px; margin-left:auto; margin-right:auto; }}
        [data-testid="stForm"] [data-testid="stTextInput"] input {{ min-height:44px; }}
        [data-testid="stTabs"] {{ margin-top:1.5rem; }}
        [data-testid="stTabs"] [role="tablist"] {{ gap:.25rem; border-bottom:1px solid #DCE6F5; }}
        [data-testid="stTabs"] [role="tab"] {{ height:42px; padding:0 .9rem; color:#64748B; font-weight:650; }}
        [data-testid="stTabs"] [aria-selected="true"] {{ color:#4338CA; }}
        [data-testid="stAlert"] {{ border-radius:14px; }}
        .metric-card {{ display:flex; background:{SURFACE}; border:1px solid #E2E8F0; border-radius:16px; margin:1.2rem 0 1.6rem; box-shadow:0 2px 10px rgba(15,23,42,.045); }}
        .metric-item {{ flex:1; display:grid; justify-items:center; gap:.45rem; padding:1.1rem; color:{TEXT_PRIMARY}; }}
        .metric-item + .metric-item {{ border-left:1px solid #E2E8F0; }} .metric-item span {{ color:{PRIMARY}; font-size:.75rem; }}
        .metric-ring {{ width:68px; height:68px; display:grid; place-items:center; border-radius:50%; background:{SURFACE}; font-weight:800; border:6px solid; }}
        .metric-blue {{ border-color:{PRIMARY}; color:{PRIMARY_DARK}; }} .metric-green {{ border-color:{SUCCESS}; color:{SUCCESS}; }} .metric-orange {{ border-color:{WARNING}; color:{WARNING}; }}
        .dashboard-course {{ min-height:180px; background:{SURFACE}; border:1px solid #E2E8F0; border-radius:16px; padding:1rem; box-shadow:0 2px 10px rgba(15,23,42,.045); }}
        .dashboard-course {{ transition:border-color 200ms ease,box-shadow 200ms ease,transform 200ms ease; cursor:pointer; }}
        .dashboard-course:hover {{ border-color:#3B82F6; box-shadow:0 8px 24px rgba(21,101,192,.12); transform:translateY(-3px); }}
        .dashboard-course .course-icon {{ width:38px; height:38px; display:grid; place-items:center; border-radius:11px; margin-bottom:.75rem; }}
        .dashboard-course.purple .course-icon {{ background:#F3E8FF; color:#7E22CE; }} .dashboard-course.python .course-icon {{ background:#FEF3C7; color:#B45309; }} .dashboard-course.red .course-icon {{ background:#FEE2E2; color:#DC2626; }}
        .courses-hero {{ min-height:150px; display:flex; align-items:center; justify-content:space-between; padding:1.6rem 2rem; margin:-.2rem 0 1.2rem; border-radius:0 0 18px 18px; background:linear-gradient(105deg,#fff 38%,#E6F3FF); }}
        .courses-hero h1 {{ margin:0; color:#071B4D; font-size:2.35rem; }} .courses-hero p {{ margin:.35rem 0 0; color:#587095; font-size:1.1rem; }} .courses-hero-art {{ width:128px; height:92px; display:grid; place-items:center; border-radius:22px; background:linear-gradient(135deg,#B9DEFF,#5BAAEB); color:#fff; font-size:3rem; transform:rotate(-7deg); }}
        .courses-count {{ display:inline-block; margin:0 0 1.25rem; padding:.7rem 1rem; color:{PRIMARY}; background:#fff; border:1px solid #9CCBFF; border-radius:10px; box-shadow:0 2px 7px rgba(21,101,192,.12); font-weight:750; }}
        .course-breadcrumb {{ margin:.25rem 0 .9rem; color:{PRIMARY_DARK}; font-weight:700; font-size:.9rem; }} .course-detail-hero {{ display:flex; align-items:center; gap:1.3rem; padding:1.35rem 1rem; margin:0 -2rem 1rem; background:linear-gradient(105deg,#fff,#EEF5FF); }} .course-detail-hero h1 {{ margin:.15rem 0; color:#071B4D; font-size:2rem; }} .course-detail-hero p {{ margin:0; color:{TEXT_MUTED}; }} .course-detail-icon {{ width:84px; height:84px; display:grid; place-items:center; border-radius:20px; background:#EFE0FF; color:#7E22CE; font-size:2.2rem; }}
        .course-overview-card {{ min-height:210px; padding:1.25rem; border:1px solid #E2E8F0; border-radius:16px; background:#fff; box-shadow:0 2px 10px rgba(15,23,42,.045); }} .course-overview-card h2 {{ margin:0 0 1rem; color:#071B4D; font-size:1.2rem; }} .course-overview-card p {{ margin:0; padding:1rem; border-radius:12px; background:#F7FAFE; color:{TEXT_MUTED}; line-height:1.55; }} .course-overview-card dl {{ display:grid; grid-template-columns:42% 58%; margin:0; border:1px solid #E2E8F0; border-radius:10px; overflow:hidden; }} .course-overview-card dt,.course-overview-card dd {{ margin:0; padding:.8rem; border-bottom:1px solid #E2E8F0; }} .course-overview-card dt {{ font-weight:700; color:#334155; background:#FBFDFF; }} .course-overview-card dd {{ color:{TEXT_MUTED}; }} .course-overview-card dt:last-of-type,.course-overview-card dd:last-child {{ border-bottom:0; }}
        .st-key-workspace_tab {{ margin:1.1rem 0 1.4rem; border-bottom:1px solid #E2E8F0; }} .st-key-workspace_tab [role="radiogroup"] {{ gap:0 !important; flex-wrap:nowrap !important; justify-content:space-between; }} .st-key-workspace_tab label {{ border:0 !important; border-radius:0 !important; background:transparent !important; padding:.75rem 1rem !important; }} .st-key-workspace_tab label:has(input:checked) {{ color:{PRIMARY} !important; border-bottom:3px solid {PRIMARY} !important; }}
        .document-row {{ display:flex; align-items:center; gap:.9rem; padding:.85rem .35rem; }} .document-row strong {{ display:block; color:#0F254F; }} .document-row small {{ display:block; margin-top:.2rem; color:{TEXT_MUTED}; }} .document-icon {{ width:38px; height:38px; display:grid; place-items:center; border-radius:10px; font-weight:800; }} .document-icon.pdf {{ color:#DC2626; background:#FEE2E2; }} .document-icon.docx {{ color:#2563EB; background:#DBEAFE; }} .document-icon.pptx {{ color:#EA580C; background:#FFEDD5; }} .document-icon.md {{ color:#475569; background:#E2E8F0; }}
        .ai-tutor-header {{ margin-bottom:1rem; padding:1.15rem 1.25rem; border:1px solid #D7E9FF; border-radius:16px; color:#46617E; background:linear-gradient(135deg,#F8FBFF,#EAF4FF); }} .ai-tutor-header b {{ color:#0D47A1; font-size:1.25rem; }}
        [data-testid="stChatMessage"] {{ margin:.75rem 0; border:1px solid #E2E8F0; border-radius:16px; background:#fff; box-shadow:0 2px 8px rgba(15,23,42,.04); }} [data-testid="stChatInput"] {{ border-radius:14px; }}
        .student-course {{ overflow:hidden; min-height:252px; margin-top:.7rem; border:1px solid #E2E8F0; border-radius:15px; background:#fff; box-shadow:0 2px 10px rgba(15,23,42,.045); }} .student-course-banner {{ height:102px; display:flex; justify-content:flex-end; align-items:center; padding:1rem 1.3rem; color:#fff; font-size:2.8rem; }} .student-course.violet .student-course-banner {{ background:linear-gradient(135deg,#D8BCFF,#7954DD); }} .student-course.sky .student-course-banner {{ background:linear-gradient(135deg,#BEE8FF,#3A98E8); }} .student-course.amber .student-course-banner {{ background:linear-gradient(135deg,#FFE6AD,#F08A42); }} .student-course-body {{ padding:1rem 1.2rem; }} .student-course-body h3 {{ margin:.35rem 0; color:#071B4D; font-size:1.25rem; }} .student-course-body p {{ min-height:2.7rem; margin:0; color:{TEXT_MUTED}; font-size:.9rem; line-height:1.45; }}
        .utility-card {{ background:{SURFACE}; border:1px solid #E2E8F0; border-radius:16px; padding:1rem; margin-bottom:1rem; box-shadow:0 2px 10px rgba(15,23,42,.045); }}
        .utility-card h3 {{ margin:0 0 .9rem; color:{TEXT_PRIMARY}; font-size:1rem; }} .utility-card h4 {{ margin:0 0 .8rem; text-align:center; color:{TEXT_MUTED}; font-size:.8rem; }}
        .calendar-grid {{ display:grid; grid-template-columns:repeat(7,1fr); gap:.28rem; text-align:center; }} .calendar-grid span {{ min-height:25px; display:grid; place-items:center; font-size:.75rem; color:{TEXT_MUTED}; }}
        .calendar-days span {{ font-weight:700; font-size:.65rem; }} .calendar-grid .calendar-today {{ color:#fff; background:{PRIMARY}; border-radius:50%; }} .utility-empty {{ color:{TEXT_MUTED}; background:{BACKGROUND}; border-radius:10px; padding:1rem; text-align:center; font-size:.84rem; }}
        .stButton > button[data-testid="stBaseButton-secondary"] {{ background:{SURFACE}; border:1px solid #CBD5E1; color:{TEXT_PRIMARY}; transition:background 180ms ease,border-color 180ms ease,color 180ms ease; }}
        .stButton > button[data-testid="stBaseButton-secondary"]:hover {{ background:{PRIMARY}; border-color:{PRIMARY}; color:#fff; }}
        [data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] {{ background:transparent; border:0; color:#E7F1FF; }}
        [data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"]:hover {{ background:rgba(76,159,255,.22); border:0; color:#fff; }}
        .lms-search {{ min-width:min(38vw,520px); border:1px solid #D7E2F2; border-radius:999px; padding:.65rem 1rem; color:#5D7190; font-size:.9rem; background:#fff; }}
        .lms-topbar {{ border:0; border-radius:0; margin:-1.5rem -2rem 1.5rem; padding:.8rem 2rem; box-shadow:0 1px 0 #E2E8F0; }}
        .lms-login-brand {{ max-width:980px; margin:2rem auto 1.4rem; display:flex; align-items:center; gap:.85rem; color:#071B4D; }} .lms-login-brand > span {{ width:48px; height:48px; display:grid; place-items:center; border-radius:14px; background:linear-gradient(135deg,{PRIMARY_DARK},{PRIMARY}); color:#fff; font-size:1.45rem; }} .lms-login-brand strong {{ display:block; font-size:1.35rem; }} .lms-login-brand small {{ display:block; margin-top:.15rem; color:{TEXT_MUTED}; }} .lms-login-title {{ margin:0 0 .35rem; color:#071B4D; font-size:1.65rem; }} .lms-login-copy {{ margin:0 0 1.1rem; color:{TEXT_MUTED}; }}
        .page-header {{ display:flex; justify-content:space-between; gap:1rem; align-items:flex-start; padding:.5rem 0 1.2rem; }}
        .page-header h1 {{ margin:.15rem 0; color:#071B4D; font-size:2rem; }} .page-header p {{ margin:0; color:#587095; }}
        .lms-breadcrumb {{ font-size:.82rem; color:{PRIMARY}; font-weight:700; }} .lms-status {{ background:#DCFCE7; color:#15803D; border-radius:999px; padding:.45rem .9rem; font-weight:700; font-size:.85rem; }}
        .status-badge {{ display:inline-block; border-radius:999px; padding:.25rem .6rem; font-size:.76rem; font-weight:700; }}
        .status-badge.success {{ background:#DCFCE7; color:#15803D; }} .status-badge.warning {{ background:#FEF3C7; color:#B45309; }} .status-badge.error {{ background:#FEE2E2; color:#B91C1C; }} .status-badge.muted {{ background:#E8EEF7; color:#53657D; }}
        .lms-empty {{ min-height:230px; display:grid; place-content:center; gap:.45rem; text-align:center; padding:2rem; }} .lms-empty h3 {{ margin:0; color:#071B4D; }} .lms-empty p {{ margin:0; }} .state-icon {{ width:72px; height:72px; margin:auto; display:grid; place-items:center; border-radius:22px; background:#E7F1FF; color:{PRIMARY}; font-size:2rem; }} .error-state .state-icon {{ background:#FEE2E2; color:{ERROR}; }}
        [data-testid="stRadio"] > div {{ gap:.45rem; flex-wrap:wrap; }} [data-testid="stRadio"] label {{ background:{SURFACE}; border:1px solid #D7E2F2; border-radius:999px; padding:.35rem .7rem; color:#405675; }} [data-testid="stRadio"] label:has(input:checked) {{ background:{PRIMARY_LIGHT}; border-color:{PRIMARY}; color:{PRIMARY_DARK}; font-weight:700; }}
        [class*="st-key-quiz_answer_"], [class*="st-key-card_review_"] {{ width:100% !important; }}
        [class*="st-key-quiz_answer_"] [data-testid="stRadio"], [class*="st-key-quiz_answer_"] [data-testid="stRadioGroup"] {{ width:100%; }}
        [class*="st-key-quiz_answer_"] [data-testid="stRadioGroup"] {{ display:grid; gap:.6rem; }}
        [class*="st-key-quiz_answer_"] [data-testid="stRadioOption"] {{ min-height:48px; width:100%; box-sizing:border-box; align-items:center; border-radius:12px; padding:.7rem .9rem; }}
        [class*="st-key-card_review_"] [data-testid="stRadioGroup"] {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.5rem; width:100%; }}
        [class*="st-key-card_review_"] [data-testid="stRadio"] label {{ min-height:44px; justify-content:center; padding:.55rem .35rem; text-align:center; white-space:normal; }}
        [data-testid="stRadio"] label:has(input:focus-visible) {{ outline:3px solid rgba(21,101,192,.38); outline-offset:2px; }}
        @media (prefers-reduced-motion: reduce) {{ *,*::before,*::after {{ scroll-behavior:auto !important; transition-duration:0.01ms !important; animation-duration:0.01ms !important; }} }}
        @media (max-width: 850px) {{ .block-container {{ padding:1rem 1rem 2rem; }} [data-testid="stSidebar"], [data-testid="stSidebar"] > div:first-child {{ min-width:auto !important; width:auto !important; }} [data-testid="stSidebarCollapsedControl"] {{ display:flex !important; }} .metric-card {{ flex-direction:column; }} .metric-item + .metric-item {{ border-left:0; border-top:1px solid #E2E8F0; }} .student-welcome {{ padding:1.35rem; }} .verified-topbar,.verified-dashboard-header,.learning-tab-header,.document-workspace-header {{ align-items:flex-start; flex-direction:column; }} .verified-session-status {{ white-space:normal; }} .learning-tab-header > span {{ white-space:normal; }} .document-publication-card {{ flex-wrap:wrap; }} .document-publication-status {{ margin-left:46px; }} .login-shell {{ margin:1rem 0; padding:1.35rem; }} .login-shell h1 {{ font-size:1.55rem; }} [data-testid="stTabs"] [role="tab"] {{ padding:0 .55rem; font-size:.82rem; }} }}
        @media (max-width: 640px) {{ [class*="st-key-card_review_"] [data-testid="stRadio"] > div {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
        /* Shared education dashboard treatment across verified learning screens. */
        .stApp {{ background:#f5f8fc; font-family:system-ui,-apple-system,"Segoe UI",sans-serif; }}
        .login-shell, .learning-tab-header, .ai-tutor-header, .student-welcome {{ background:#fff; box-shadow:none; border:1px solid #dbe5ef; }}
        .student-welcome, .student-welcome h1 {{ color:#12304e; }}
        .student-welcome p, .student-welcome span {{ color:#455f78; opacity:1; }}
        .login-shell, .verified-dashboard-header, .learning-tab-header, .document-workspace-header,
        .document-publication-card, .flashcard-study, [data-testid="stChatMessage"], [data-testid="stForm"] {{ border-radius:12px; box-shadow:none; }}
        .verified-topbar-kicker, .verified-dashboard-header p, .learning-tab-header p,
        .document-workspace-header p, .login-shell p {{ color:#245b83; letter-spacing:normal; }}
        [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{ background:#155b83 !important; border-color:#155b83 !important; }}
        [data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button {{ min-height:44px; }}
        button:focus-visible, input:focus-visible, textarea:focus-visible, [role="tab"]:focus-visible {{ outline:3px solid #137aaf !important; outline-offset:2px; }}
        [data-testid="stChatMessage"] p, .document-publication-card p, .flashcard-study p {{ line-height:1.6; overflow-wrap:anywhere; }}
        [data-testid="stTabs"] [role="tablist"] {{ overflow-x:auto; flex-wrap:nowrap; }}
        [data-testid="stTabs"] [role="tab"] {{ flex:none; min-height:44px; }}
        [data-testid="stAlert"] {{ line-height:1.5; }}
        @media (max-width:768px) {{
          .block-container {{ padding:1rem 1rem 2rem; }}
          .flashcard-study {{ padding:1rem; }}
          .flashcard-study h3 {{ font-size:1.2rem; }}
          [class*="st-key-card_review_"] [data-testid="stRadioGroup"] {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
        }}
        /* University LMS-inspired presentation; DeepTutor remains a separate application. */
        .stApp {{ background:#f7f7f7; color:#30363b; }}
        [data-testid="stSidebar"] {{ background:#f1f3ef; border-right:1px solid #d8dfd2; }}
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] p,
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] label,
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] [data-testid="stWidgetLabel"] p {{ color:#303b2b; }}
        .sidebar-brand, .sidebar-brand strong {{ color:#365f00; }}
        .sidebar-brand small {{ color:#526349; }}
        [data-testid="stSidebar"] .stButton button,
        [data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"] {{ color:#303b2b; }}
        [data-testid="stSidebar"] .stButton button:hover,
        [data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-secondary"]:hover {{ background:#dfead5; color:#274700; }}
        [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{ background:#548d05 !important; border-color:#548d05 !important; color:white !important; }}
        .verified-topbar {{ background:#fff; border-top:3px solid #639d0a; padding:1rem; }}
        .verified-topbar-kicker, .verified-dashboard-header p, .learning-tab-header p,
        .document-workspace-header p, .login-shell p {{ color:#527e16; letter-spacing:normal; }}
        .verified-dashboard-header, .learning-tab-header, .document-workspace-header,
        .login-shell, .document-publication-card, .flashcard-study {{ background:#fff; border-radius:4px; border-color:#dce1d8; box-shadow:none; }}
        .learning-tab-header h2, .verified-dashboard-header h1, .document-workspace-header h1,
        .login-shell h1, .document-publication-card h3 {{ color:#343b3f; }}
        [data-testid="stTabs"] [role="tablist"] {{ background:#252a2e; gap:0; }}
        [data-testid="stTabs"] [role="tab"] {{ color:#fff; }}
        [data-testid="stTabs"] [aria-selected="true"] {{ color:#fff; background:#548d05; }}
        .lms-note {{ background:#eef6e5; border-left-color:#548d05; }}
        button:focus-visible, input:focus-visible, textarea:focus-visible, [role="tab"]:focus-visible {{ outline:3px solid #b35b00 !important; outline-offset:2px; }}
        .dlu-brand-banner {{ display:flex; flex-wrap:wrap; align-items:center; gap:.5rem 1.5rem; padding:1rem; background:#fff; border-top:3px solid #679c08; }}
        .dlu-brand-banner strong {{ color:#4f7900; font-size:1.35rem; }}
        .dlu-brand-banner span {{ color:#4b5550; font-size:.9rem; }}
        .dlu-breadcrumb {{ padding:.8rem 0; color:#52634a; overflow-wrap:anywhere; }}
        .dlu-section-strip {{ margin:1rem 0; padding:.7rem 1rem; border-left:4px solid #679c08; background:#eff3eb; color:#34442c; font-weight:700; }}
        .dlu-guide {{ padding:1.4rem; background:#f1f3ef; border-top:3px solid #679c08; color:#333; line-height:1.6; }}
        .dlu-guide h2 {{ color:#365f00; font-size:1.2rem; }}
        .dlu-demo-footer {{ margin-top:2rem; padding:1.4rem; color:white; background:#4f7900; line-height:1.6; }}
        [data-testid="stProgressBar"] > div > div {{ background:#548d05; }}
        [data-testid="stTabs"] [role="tablist"] {{ overflow-x:auto; scrollbar-width:thin; }}
        [data-testid="stTabs"] [role="tab"] {{ white-space:nowrap; min-width:max-content; }}
        @media (max-width:640px) {{
          [data-testid="stChatInput"] {{ bottom:0; }}
          .dlu-brand-banner {{ align-items:flex-start; flex-direction:column; }}
          .dlu-guide {{ margin-top:1rem; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
