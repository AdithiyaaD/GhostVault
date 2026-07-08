import streamlit as st
import httpx
import io
import os
from datetime import datetime
import numpy as np
from PIL import Image

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="GhostVault", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif!important;}
.stApp{background:linear-gradient(160deg,#07071a 0%,#0d0d26 60%,#07071a 100%)!important;background-attachment:fixed!important;}
#MainMenu,footer,header{visibility:hidden!important;}
[data-testid="stSidebar"]{display:none!important;}
.block-container{padding:1.5rem 3rem!important;max-width:1200px!important;}
h1,h2,h3,h4{color:#e2e8f0!important;}
p,.stMarkdown p{color:#94a3b8!important;}
/* Buttons */
.stButton>button{background:linear-gradient(135deg,#7c3aed,#5b21b6)!important;color:#fff!important;border:none!important;border-radius:12px!important;padding:0.65rem 1.4rem!important;font-weight:600!important;font-size:0.9rem!important;transition:all .25s ease!important;box-shadow:0 4px 15px rgba(124,58,237,.35)!important;width:100%!important;}
.stButton>button:hover{transform:translateY(-2px)!important;box-shadow:0 8px 25px rgba(124,58,237,.55)!important;}
.stButton>button[kind="secondary"]{background:rgba(26,26,46,.8)!important;border:1px solid rgba(124,58,237,.3)!important;box-shadow:none!important;}
/* Inputs */
.stTextInput>div>div>input{background:#0f0f23!important;border:1px solid #2d2d4e!important;border-radius:10px!important;color:#e2e8f0!important;padding:.65rem!important;}
.stTextInput>div>div>input:focus{border-color:#7c3aed!important;box-shadow:0 0 0 3px rgba(124,58,237,.2)!important;}
.stTextInput label{color:#94a3b8!important;}
/* File uploader */
[data-testid="stFileUploader"]{background:rgba(15,15,35,.7)!important;border:2px dashed #2d2d4e!important;border-radius:12px!important;padding:.5rem!important;}
/* Metrics */
[data-testid="stMetric"]{background:rgba(26,26,46,.8)!important;border:1px solid rgba(124,58,237,.2)!important;border-radius:12px!important;padding:1rem!important;}
[data-testid="stMetricValue"]{color:#a78bfa!important;font-size:1.4rem!important;}
[data-testid="stMetricLabel"]{color:#94a3b8!important;}
/* Alerts */
.stSuccess,.stInfo,.stWarning,.stError{border-radius:10px!important;}
div[data-testid="stAlert"]{border-radius:10px!important;}
/* Tabs */
[data-testid="stTabs"] button{color:#94a3b8!important;font-weight:500!important;}
[data-testid="stTabs"] button[aria-selected="true"]{color:#a78bfa!important;border-bottom-color:#7c3aed!important;}
/* Divider */
hr{border-color:#2d2d4e!important;}
/* Code */
.stCode,code{background:#0f0f23!important;border:1px solid #2d2d4e!important;border-radius:8px!important;color:#a78bfa!important;}
/* Toggle */
[data-testid="stToggle"] span{color:#94a3b8!important;}
/* Radio */
[data-testid="stRadio"] label{color:#94a3b8!important;}
/* Checkbox */
[data-testid="stCheckbox"] label{color:#94a3b8!important;}
/* Select box */
.stSelectbox>div>div{background:#0f0f23!important;border:1px solid #2d2d4e!important;border-radius:10px!important;color:#e2e8f0!important;}
/* Caption */
.stCaption{color:#64748b!important;}
/* Custom card classes */
.ghost-card{background:rgba(26,26,46,.85);border:1px solid rgba(124,58,237,.2);border-radius:16px;padding:1.75rem;backdrop-filter:blur(10px);box-shadow:0 4px 24px rgba(0,0,0,.4),0 0 40px rgba(124,58,237,.05);transition:all .3s ease;margin-bottom:1rem;}
.ghost-card:hover{border-color:rgba(124,58,237,.45);box-shadow:0 8px 32px rgba(0,0,0,.5),0 0 60px rgba(124,58,237,.1);}
.feature-card{background:rgba(26,26,46,.8);border:1px solid rgba(124,58,237,.15);border-radius:16px;padding:2rem 1.5rem;text-align:center;transition:all .3s;margin-bottom:1rem;min-height:180px;}
.feature-card:hover{border-color:rgba(124,58,237,.4);transform:translateY(-4px);box-shadow:0 12px 40px rgba(124,58,237,.15);}
.feature-icon{font-size:2.5rem;margin-bottom:.75rem;}
.feature-title{font-size:1.15rem;font-weight:700;color:#e2e8f0;margin-bottom:.5rem;}
.feature-desc{font-size:.85rem;color:#94a3b8;line-height:1.6;}
.vault-row{background:rgba(26,26,46,.7);border:1px solid rgba(124,58,237,.15);border-radius:12px;padding:1rem 1.25rem;margin-bottom:.65rem;transition:border-color .2s;}
.vault-row:hover{border-color:rgba(124,58,237,.35);}
.vault-name{font-weight:600;color:#e2e8f0;font-size:.95rem;}
.vault-meta{color:#64748b;font-size:.8rem;margin-top:.25rem;}
.navbar{display:flex;align-items:center;justify-content:space-between;padding:.75rem 0 1rem 0;border-bottom:1px solid #2d2d4e;margin-bottom:1.5rem;}
.nav-brand{font-size:1.3rem;font-weight:800;background:linear-gradient(135deg,#a78bfa,#7c3aed);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.nav-user{color:#94a3b8;font-size:.88rem;}
.hero-title{font-size:3.5rem;font-weight:800;background:linear-gradient(135deg,#c4b5fd,#7c3aed);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:.5rem 0;}
.step-card{background:rgba(26,26,46,.6);border:1px solid #2d2d4e;border-radius:12px;padding:1.25rem;text-align:center;margin-bottom:.5rem;}
.step-num{width:28px;height:28px;background:linear-gradient(135deg,#7c3aed,#5b21b6);border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:.8rem;font-weight:700;color:#fff;margin-bottom:.5rem;}
.step-icon{font-size:1.5rem;margin:.25rem 0;}
.step-title{font-weight:700;color:#e2e8f0;font-size:.9rem;}
.step-desc{color:#64748b;font-size:.8rem;margin-top:.25rem;}
</style>
""", unsafe_allow_html=True)


for k, v in [("token", None), ("page", "home"), ("user_email", ""), ("msg", None)]:
    if k not in st.session_state:
        st.session_state[k] = v


def go(page):
    st.session_state.page = page
    st.rerun()


def api_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}


def fmt_time(seconds):
    if seconds <= 0:
        return "Releasing!"
    d, r = divmod(int(seconds), 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    if d:   return f"{d}d {h}h {m}m"
    if h:   return f"{h}h {m}m {s}s"
    if m:   return f"{m}m {s}s"
    return f"{s}s"


def render_navbar():
    st.markdown(f"""
    <div class="navbar">
      <span class="nav-brand">GhostVault</span>
      <span class="nav-user">{st.session_state.user_email}</span>
    </div>""", unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        if st.button("Dashboard", key="nb_dash"): go("dashboard")
    with c2:
        if st.button("New Vault", key="nb_new"): go("create_vault")
    with c3:
        if st.button("Decrypt", key="nb_dec"): go("decrypt_vault")
    with c4:
        if st.button("Settings", key="nb_set"): go("settings")
    with c5:
        if st.button("Logout", key="nb_out"):
            st.session_state.token = None
            st.session_state.user_email = ""
            go("home")
    st.divider()


def page_home():
    st.markdown("""
    <div style="text-align:center;padding:4rem 0 2.5rem 0;">
      <div style="font-size:3rem;font-weight:800;color:#a78bfa;filter:drop-shadow(0 0 30px rgba(167,139,250,.5));">GhostVault</div>
      <div class="hero-title">GhostVault</div>
      <p style="color:#94a3b8;font-size:1.05rem;margin-top:.25rem;">
        Zero-Knowledge Digital Inheritance — Your secrets, protected beyond life itself.
      </p>
    </div>""", unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3, gap="large")
    with c1:
        st.markdown("""<div class="feature-card">
          <div class="feature-icon"></div>
          <div class="feature-title">Login</div>
          <div class="feature-desc">Access your vault, manage encrypted files, and keep your heartbeat active.</div>
        </div>""", unsafe_allow_html=True)
        if st.button("Login →", key="h_login"): go("login")
    with c2:
        st.markdown("""<div class="feature-card">
          <div class="feature-icon"></div>
          <div class="feature-title">Create Account</div>
          <div class="feature-desc">Register and choose a beneficiary who inherits your vault when you go silent.</div>
        </div>""", unsafe_allow_html=True)
        if st.button("Register →", key="h_reg"): go("register")
    with c3:
        st.markdown("""<div class="feature-card">
          <div class="feature-icon"></div>
          <div class="feature-title">Decrypt Vault</div>
          <div class="feature-desc">Beneficiary or owner? Overlay your shares to unlock an encrypted vault.</div>
        </div>""", unsafe_allow_html=True)
        if st.button("Decrypt →", key="h_dec"): go("decrypt_vault")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<p style="text-align:center;font-weight:700;color:#a78bfa;font-size:1rem;margin-bottom:1rem;">How It Works</p>', unsafe_allow_html=True)
    s1, s2, s3, s4 = st.columns(4)
    for col, num, icon, title, desc in [
        (s1,"1","","Encrypt","Upload your file — a secure key is split into two photo shares."),
        (s2,"2","","Designate","A beneficiary email receives Share A when you go silent."),
        (s3,"3","","Heartbeat","Log in regularly to keep your vault from releasing."),
        (s4,"4","","Inherit","Overlay both photo shares to reveal the password & decrypt."),
    ]:
        col.markdown(f"""<div class="step-card">
          <div class="step-num">{num}</div>
          <div class="step-icon">{icon}</div>
          <div class="step-title">{title}</div>
          <div class="step-desc">{desc}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<p style="text-align:center;font-weight:700;color:#fde047;font-size:1.5rem;margin-bottom:1rem;">Are you a Beneficiary?</p>', unsafe_allow_html=True)
    st.info("""
    **If you have received an email stating that a GhostVault has been released to you:**
    
    1. The vault owner's heartbeat timer has expired. Your digital inheritance is securely waiting for you.
    2. Click **Decrypt Vault** above.
    3. Select the **Beneficiary Portal** option. You must enter the **Vault ID** and the secure **6-digit OTP** that was sent to your email.
    4. Upon verifying your OTP, the system will email you the encrypted **Share A key image**.
    5. To open the vault, switch to the "I have my Keys" option. You will need to upload the Share A image alongside your physical **Share B key image** (the noise image the owner gave you to store offline!). GhostVault will visually combine them to reveal the hidden password.
    """)


def page_login():
    _, center, _ = st.columns([1, 1.4, 1])
    with center:
        st.markdown("""<div style="text-align:center;padding:2rem 0 1.5rem;">
          <span style="font-size:2.5rem;"></span>
          <h2 style="color:#e2e8f0;margin:.5rem 0;">Welcome Back</h2>
          <p style="color:#94a3b8;">Sign in to access your vault</p>
        </div>""", unsafe_allow_html=True)
        with st.form("login_form"):
            email = st.text_input("Email Address", placeholder="you@example.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            cb, rb = st.columns(2)
            with cb: submitted = st.form_submit_button("Login", use_container_width=True)
            with rb: backed = st.form_submit_button("← Back", use_container_width=True)
        if backed: go("home")
        if submitted:
            r = httpx.post(f"{API}/auth/login", data={"email": email, "password": password})
            if r.status_code == 200:
                d = r.json()
                st.session_state.token = d["access_token"]
                st.session_state.user_email = email
                go("dashboard")
            elif r.status_code == 429:
                st.error(f"{r.json().get('detail', 'Account locked.')}")
            else:
                st.error("Invalid credentials.")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Don't have an account? Register →", key="l_to_reg"):
            go("register")


def page_register():
    _, center, _ = st.columns([1, 1.4, 1])
    with center:
        st.markdown("""<div style="text-align:center;padding:2rem 0 1.5rem;">
          <span style="font-size:2.5rem;"></span>
          <h2 style="color:#e2e8f0;margin:.5rem 0;">Create Account</h2>
          <p style="color:#94a3b8;">Register and designate your beneficiary</p>
        </div>""", unsafe_allow_html=True)
        with st.form("reg_form"):
            email = st.text_input("Your Email", placeholder="you@example.com")
            password = st.text_input("Password (min 8 chars)", type="password")
            ben = st.text_input("Beneficiary Email", placeholder="beneficiary@example.com",
                                help="This person receives your vault if you go silent")
            cb, rb = st.columns(2)
            with cb: submitted = st.form_submit_button("Register", use_container_width=True)
            with rb: backed = st.form_submit_button("← Back", use_container_width=True)
        if backed: go("home")
        if submitted:
            r = httpx.post(f"{API}/auth/register",
                           data={"email": email, "password": password, "beneficiary_email": ben})
            if r.status_code == 200:
                st.success("Account created! Redirecting to login...")
                import time; time.sleep(1)
                go("login")
            else:
                try: st.error(r.json().get("detail", "Registration failed."))
                except: st.error(r.text or "Registration failed.")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Already have an account? Login →", key="r_to_l"): go("login")


def page_dashboard():
    render_navbar()
    
    httpx.post(f"{API}/heartbeat/ping", headers=api_headers())

    st.markdown(f"""<div style="margin-bottom:1.5rem;">
      <span style="font-size:1.5rem;"></span>
      <span style="font-size:1.3rem;font-weight:700;color:#e2e8f0;margin-left:.5rem;">Welcome back,</span>
      <span style="font-size:1.1rem;color:#a78bfa;margin-left:.4rem;">{st.session_state.user_email}</span>
    </div>""", unsafe_allow_html=True)

    r = httpx.get(f"{API}/heartbeat/status", headers=api_headers())
    if r.status_code == 401:
        st.session_state.token = None; go("login"); return
    if r.status_code == 200:
        s = r.json()
        secs = s["seconds_until_release"]
        
        try:
            from datetime import timezone
            dt_obj = datetime.fromisoformat(s["last_checkin"].replace("Z", "+00:00"))
            dt_local = dt_obj.replace(tzinfo=timezone.utc).astimezone(tz=None)
            dt_str = dt_local.strftime("%Y-%m-%d %H:%M:%S") + " (Local)"
        except:
            dt_str = s["last_checkin"]

        c1, c2, c3 = st.columns(3)
        c1.metric("Last Check-in", dt_str)
        c2.metric("Time Until Release", fmt_time(secs),
                  delta="Releasing..." if secs <= 0 else "Heartbeat Active",
                  delta_color="inverse" if secs < 30 else "normal")
        c3.metric("Beneficiary Alerted", "Yes" if s["alert_sent"] else "No")
        
        if s.get("account_locked"):
            st.error("Account temporarily locked — too many failed attempts.")
        elif secs < 30:
            st.warning("Vault releasing very soon! You're logged in — timer frozen.")
        else:
            st.success("Heartbeat active. Your timer is paused while you are logged in.")

    st.divider()
    hc, bc = st.columns([3, 1])
    with hc: st.subheader("Your Vaults")
    with bc:
        if st.button("+ New Vault", key="dash_new", use_container_width=True):
            go("create_vault")

    r2 = httpx.get(f"{API}/vault/list", headers=api_headers())
    if r2.status_code == 200:
        vaults = r2.json()
        if not vaults:
            st.markdown("""<div style="text-align:center;padding:3rem;color:#64748b;">
              <div style="font-size:1.2rem;color:#64748b;">No vaults found</div>
              <p>No vaults yet. Click <strong>New Vault</strong> to get started.</p>
            </div>""", unsafe_allow_html=True)
        else:
            for v in vaults:
                badge = "Photo Shares" if v.get("has_cover_photo") else "Noise Shares"
                
                otp_status = "OTP Sent" if v.get("otp_sent") else "Active (Timer Paused)"
                share_a_status = "Share A Emailed!" if v.get("share_a_sent") else ("Pending Verification" if v.get("otp_sent") else "-")
                access_status = "ACCESSED" if v.get("accessed") else "Secure"
                access_color = "#ef4444" if v.get("accessed") else "#10b981"

                nc, dc = st.columns([5, 1])
                with nc:
                    st.markdown(f"""<div class="vault-row" style="margin-bottom: 0.5rem; padding-bottom: 0.8rem;">
                      <div class="vault-name">{v['filename']}</div>
                      <div class="vault-meta">{badge} &nbsp;·&nbsp; Created: {v['created_at'][:10]} &nbsp;·&nbsp; ID: {v['vault_id']}</div>
                      <div style="margin-top: 0.6rem; padding: 0.5rem; background: rgba(0,0,0,0.2); border-left: 3px solid {access_color}; border-radius: 4px; font-size: 0.85rem; color: #cbd5e1;">
                        <strong>Timer Trigger:</strong> {otp_status} &nbsp;|&nbsp; 
                        <strong>Beneficiary:</strong> {share_a_status} &nbsp;|&nbsp; 
                        <strong style="color: {access_color};">{access_status}</strong>
                      </div>
                    </div>""", unsafe_allow_html=True)
                with dc:
                    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
                    if st.button("Delete", key=f"del_{v['vault_id']}", use_container_width=True):
                        rd = httpx.delete(f"{API}/vault/{v['vault_id']}", headers=api_headers())
                        if rd.status_code == 200:
                            st.success("Vault deleted.")
                            st.rerun()
                        else:
                            st.error("Failed to delete vault.")


def page_create_vault():
    render_navbar()
    st.markdown("""<div style="margin-bottom:1.5rem;">
      <h2 style="color:#e2e8f0;margin:0;">Create New Vault</h2>
      <p style="color:#94a3b8;margin-top:.25rem;">Encrypt a file and split the password across two steganographic photo shares.</p>
    </div>""", unsafe_allow_html=True)

    s1, s2 = st.columns(2, gap="large")
    with s1:
        st.markdown("##### Step 1 — File to Protect")
        uploaded = st.file_uploader("Choose any file", type=None, key="cv_file",
                                    label_visibility="collapsed")
        st.markdown("##### Step 2 — Password")
        use_custom = st.toggle("Set my own password", value=False,
                               help="Toggle off to auto-generate a secure password hidden in your shares")
        user_password = None
        if use_custom:
            user_password = st.text_input("Your password (min 4 chars)", type="password",
                                          placeholder="Enter a strong password")
            st.caption("This will be encoded into your Share images. Keep Share B safe.")
        else:
            st.info("A cryptographically secure password will be auto-generated and invisibly hidden in both share photos. You will never see it — it emerges only when overlaying the two photos.")
    with s2:
        st.markdown("##### Step 3 — Cover Photo (Recommended)")
        cover = st.file_uploader(
            "Upload a photo", type=["png", "jpg", "jpeg"], key="cv_cover",
            help="Both Share A (server) and Share B (you) will look exactly like this photo. "
                 "Overlaying them reveals the password.",
            label_visibility="collapsed"
        )
        if cover:
            st.image(Image.open(cover), caption="Cover photo preview", width=250)
            st.caption("Both Share A & Share B will look like this photo.")
        else:
            st.markdown("""<div style="padding:1.5rem;border:2px dashed #2d2d4e;border-radius:12px;text-align:center;color:#64748b;">
              <div style="font-size:1rem;color:#64748b;">No photo selected</div>
              <p style="margin:.5rem 0;">No cover photo — shares will be noise tiles.</p>
            </div>""", unsafe_allow_html=True)

    st.divider()
    can_create = bool(uploaded)
    if use_custom and not (user_password and len(user_password) >= 4):
        can_create = False
        if user_password is not None:
            st.warning("Password must be at least 4 characters.")

    if can_create and st.button("Encrypt & Store in Vault", use_container_width=True):
        with st.spinner("Encrypting and generating steganographic shares…"):
            files = {"file": (uploaded.name, uploaded.getvalue())}
            data = {}
            if cover:
                files["cover_photo"] = (cover.name, cover.getvalue(), cover.type)
            if use_custom and user_password:
                data["user_password"] = user_password
            r = httpx.post(f"{API}/vault/create", files=files, data=data,
                           headers=api_headers(), timeout=60)

        if r.status_code == 200:
            vault_id = r.headers.get("X-Vault-ID", "unknown")
            has_cover = r.headers.get("X-Has-Cover-Photo", "false") == "true"
            st.success("Vault created successfully!")
            rc1, rc2 = st.columns(2)
            with rc1:
                st.markdown("#### Vault ID")
                st.code(vault_id)
                st.caption("Share this ID with your beneficiary.")
            with rc2:
                lbl = "Share B (cover photo with hidden bits)" if has_cover else "Share B (noise tile)"
                st.markdown(f"#### {lbl}")
                if has_cover:
                    st.caption("Looks identical to your cover photo — but contains hidden bits. Keep this OFFLINE.")
                else:
                    st.caption("This noise image is your key overlay. Store it offline.")
                share_b = Image.open(io.BytesIO(r.content))
                st.image(share_b, width=300)
                st.download_button("Download Share B", data=r.content,
                                   file_name=f"share_b_{vault_id[:8]}.png", mime="image/png")
            st.warning("The password is split between Share A (server — emailed to beneficiary) and Share B (above). Overlaying both reveals the password.")
        elif r.status_code == 413:
            st.error("File too large. Max: 50 MB for file, 10 MB for photo.")
        elif r.status_code == 415:
            st.error("Cover photo must be JPEG or PNG.")
        else:
            try: st.error(r.json().get("detail", r.text))
            except: st.error(r.text)



def page_settings():
    render_navbar()
    st.subheader("Profile Settings")

    if "otp_sent" not in st.session_state:
        st.session_state.otp_sent = False

    if not st.session_state.otp_sent:
        st.info("To change your email or password, you must first verify via OTP sent to your registered email.")
        if st.button("Send OTP to my email"):
            with st.spinner("Sending..."):
                r = httpx.post(f"{API}/auth/send-otp", headers=api_headers())
            if r.status_code == 200:
                st.session_state.otp_sent = True
                st.success("OTP sent! Check your inbox.")
                st.rerun()
            else:
                try: st.error(r.json().get("detail", "Failed to send OTP."))
                except: st.error("Failed to send OTP.")
    else:
        with st.form("settings_form"):
            st.caption("Leave fields blank if you do not want to change them.")
            otp = st.text_input("6-digit OTP from your email", placeholder="123456")
            new_email = st.text_input("New Email Address (optional)")
            new_pass = st.text_input("New Password (optional)", type="password")
            sub = st.form_submit_button("Update Profile")
        
        if sub:
            if not otp:
                st.error("OTP is required.")
            else:
                data = {"otp": otp}
                if new_email: data["new_email"] = new_email
                if new_pass: data["new_password"] = new_pass
                
                with st.spinner("Updating..."):
                    r = httpx.post(f"{API}/auth/update-profile", data=data, headers=api_headers())
                
                if r.status_code == 200:
                    st.success("Profile updated successfully! Please log in again.")
                    st.session_state.token = None
                    st.session_state.otp_sent = False
                    import time; time.sleep(1.5); go("login")
                else:
                    try: st.error(r.json().get("detail", "Update failed."))
                    except: st.error("Update failed.")


def page_decrypt_vault():
    if st.session_state.token:
        render_navbar()
    else:
        tc, bc = st.columns([3, 1])
        with tc:
            st.markdown('<span style="font-size:1.2rem;font-weight:800;background:linear-gradient(135deg,#a78bfa,#7c3aed);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">GhostVault</span>', unsafe_allow_html=True)
        with bc:
            if st.button("← Home", key="dv_home"): go("home")
        st.divider()

    st.markdown("""<div style="margin-bottom:1.5rem;">
      <h2 style="color:#e2e8f0;margin:0;">Decrypt a Vault</h2>
    </div>""", unsafe_allow_html=True)

    st.markdown("##### What are you trying to do?")
    if st.session_state.token:
        role = st.radio("role", ["Beneficiary Portal (Step 1: Request Share A)",
                                 "Vault Owner (Step 2: Decrypt my Vault)"],
                        label_visibility="collapsed")
    else:
        role = st.radio("role", ["Beneficiary Portal (Step 1: Request Share A)",
                                 "I have my Keys (Step 2: Decrypt Vault)"],
                        label_visibility="collapsed")
    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    if "Beneficiary" in role:
        st.markdown("#### Beneficiary Portal")
        st.markdown("""
        **Welcome, Beneficiary.** If you received an email that a GhostVault has been released to you, follow the steps below:
        
        1. Check your email for an **Unlock Request OTP** (a 6-digit code).
        2. Enter that OTP below along with the Vault ID given in the email.
        3. Once verified, the server will securely email you the **Share A image**.
        4. Once you have Share A, switch the option above to **Step 2**. You will upload Share A alongside your physical **Share B image** to reveal the final unlock password!
        """)
        
        with st.form("ben_form"):
            vid = st.text_input("Vault ID")
            otp = st.text_input("OTP Code from email")
            sub = st.form_submit_button("Request Share A")
        
        if sub:
            with st.spinner("Verifying OTP and emailing Share A..."):
                r = httpx.post(f"{API}/vault/release-verify", data={"vault_id": vid, "otp": otp}, timeout=60)
            if r.status_code == 200:
                st.success("OTP Verified! Share A has just been emailed to you. Check your inbox.")
                st.info("Once you have Share A from your email, select **Step 2** above to overlay the shares and decrypt.")
            else:
                try: st.error(r.json().get("detail", "Verification failed."))
                except: st.error("Verification failed.")

    else:
        st.markdown("##### How would you like to proceed?")
        method = st.radio("method", ["Overlay Share A + Share B to reveal password",
                                      "Enter Vault ID + Password directly"],
                          label_visibility="collapsed")
        st.divider()

        if method.startswith("Overlay"):
            st.markdown("#### Overlay Shares")
            
            if st.session_state.token:
                tab_srv, tab_cli = st.tabs(["Server-Side (Recommended)", "Client-Side (Offline)"])

                with tab_srv:
                    st.caption("Upload Share B and enter Vault ID — the server retrieves Share A and computes the overlay.")
                    vid = st.text_input("Vault ID", key="srv_vid")
                    sb_up = st.file_uploader("Upload Share B (your photo)", type=["png", "jpg", "jpeg"], key="srv_sb")
                    if st.button("Reveal Password", key="srv_reveal") and vid and sb_up:
                        with st.spinner("Computing overlay…"):
                            r = httpx.post(f"{API}/vault/reveal",
                                           data={"vault_id": vid},
                                           files={"share_b": ("share_b.png", sb_up.getvalue(), "image/png")},
                                           timeout=30)
                        if r.status_code == 200:
                            revealed = Image.open(io.BytesIO(r.content))
                            st.success("Overlay complete! Read the password below.")
                            st.image(revealed, caption="Revealed Password", width=600)
                            st.caption("Enter this password in the **Enter Vault ID + Password** tab to decrypt your file.")
                        else:
                            try: st.error(r.json().get("detail", "Reveal failed."))
                            except: st.error(r.text or "Reveal failed.")
            else:
                tab_cli, = st.tabs(["Client-Side (Offline)"])

            with tab_cli:
                st.caption("Upload both shares locally — no server involved. Works fully offline.")
                cc1, cc2 = st.columns(2)
                with cc1:
                    sa_f = st.file_uploader("Share A (from email / server)", type=["png","jpg","jpeg"], key="cli_sa")
                with cc2:
                    sb_f = st.file_uploader("Share B (your downloaded photo)", type=["png","jpg","jpeg"], key="cli_sb")
                if sa_f and sb_f:
                    try:
                        from backend.visual_crypto import reveal_secret_from_photo
                        revealed_bytes = reveal_secret_from_photo(sa_f.getvalue(), sb_f.getvalue())
                        st.success("Overlay complete!")
                        st.image(Image.open(io.BytesIO(revealed_bytes)), caption="Revealed Password", width=600)
                    except Exception as e:
                        st.error(f"Could not process shares: {e}")
                elif sa_f or sb_f:
                    st.warning("Please upload both Share A and Share B.")

        else:
            st.markdown("#### Decrypt with Password")
            with st.form("dec_form"):
                vault_id = st.text_input("Vault ID")
                password = st.text_input("Password (revealed by overlaying shares)", type="password")
                sub = st.form_submit_button("Decrypt File", use_container_width=True)
            if sub:
                with st.spinner("Decrypting…"):
                    r = httpx.post(f"{API}/vault/decrypt",
                                   data={"vault_id": vault_id, "password": password}, timeout=60)
                if r.status_code == 200:
                    st.success("Decrypted successfully!")
                    fname = r.headers.get("content-disposition", "vault_file").split("filename=")[-1].strip('"')
                    st.download_button("Download Decrypted File", data=r.content, file_name=fname)
                elif r.status_code == 429:
                    st.error("Too many attempts. Try again later.")
                else:
                    st.error("Wrong password or vault not found.")


page = st.session_state.page

if st.session_state.token and page in ("home", "login", "register"):
    go("dashboard")

if page == "home":            page_home()
elif page == "login":         page_login()
elif page == "register":      page_register()
elif page == "dashboard":     page_dashboard()
elif page == "settings":      page_settings()
elif page == "create_vault":  page_create_vault()
elif page == "decrypt_vault": page_decrypt_vault()
else:
    go("home")