# app.py
import streamlit as st
import hashlib
import os
from crypto_utils import encrypt_file, decrypt_file
from voice_utils import listen_for_phrase
from database import init_db, save_user, get_user, log_action
from utils import check_password_strength

# ---------- Page Configuration ----------
st.set_page_config(
    page_title="PDF Locker - Protect PDFs",
    page_icon="🔐",
    layout="centered"
)

# Custom CSS for a cleaner look
st.markdown("""
    <style>
        .main-header {
            text-align: center;
            margin-bottom: 1rem;
        }
        .success-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
        }
        .warning-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #fff3cd;
            border: 1px solid #ffc107;
        }
        .info-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #d1ecf1;
            border: 1px solid #bee5eb;
        }
        .stButton button {
            width: 100%;
        }
    </style>
""", unsafe_allow_html=True)

st.title("🔐 PDF Locker")
st.markdown("---")

# Initialise database
init_db()

# Initialise session state
if 'username' not in st.session_state:
    st.session_state.username = None
if 'registered_phrase' not in st.session_state:
    st.session_state.registered_phrase = None

# Helper: hash a passphrase
def hash_phrase(phrase):
    return hashlib.sha256(phrase.encode('utf-8')).hexdigest()

# ---------- Sidebar Navigation ----------
menu = st.sidebar.radio("Navigation", [
    "📝 Register", 
    "🛡️ Protect PDF", 
    "🔓 Unlock PDF", 
    "🎭 Popup Demo"])

# ============================================
# PAGE 1: REGISTER (Voice Profile - Optional)
# ============================================
if menu == "📝 Register":
    st.header("📝 Register Your Voice Profile")
    st.markdown("""
    This allows you to use **voice** to speak your password instead of typing it.  
    You can still type passwords manually on the Protect/Unlock pages.
    """)

    username = st.text_input("Choose a username", value="user1")

    if st.button("🎤 Speak your passphrase now"):
        with st.spinner("Listening..."):
            phrase = listen_for_phrase()
            if phrase:
                st.success(f"✅ Heard: **'{phrase}'**")

                # Strength check
                label, color, feedback = check_password_strength(phrase)
                st.markdown(f"**Strength:** <span style='color:{color};'>{label}</span>", unsafe_allow_html=True)
                if feedback:
                    st.warning("Suggestions to improve:")
                    for item in feedback:
                        st.write(f"- {item}")
                else:
                    st.success("Excellent! This is a strong passphrase.")

                # Store in session
                st.session_state.registered_phrase = phrase
                st.session_state.username = username
                st.info("Passphrase captured. Click **Register** below to save.")
            else:
                st.error("❌ Could not hear you. Please try again (check your microphone).")

    if st.session_state.registered_phrase and st.session_state.username:
        if st.button("📝 Register", type="primary"):
            pass_hash = hash_phrase(st.session_state.registered_phrase)
            if save_user(st.session_state.username, pass_hash):
                st.success(f"✅ User '{st.session_state.username}' registered successfully!")
                log_action(st.session_state.username, "register", "N/A", True)
            else:
                st.error(f"❌ Username '{st.session_state.username}' already exists. Please choose another.")
                log_action(st.session_state.username, "register", "N/A", False)

# ============================================
# PAGE 2: PROTECT PDF (Lock with Password)
# ============================================
elif menu == "🛡️ Protect PDF":
    st.header("🛡️ Password-Protect a PDF Document")
    st.markdown("""
    **How it works:**  
    1️⃣ Drag & drop your PDF file below.  
    2️⃣ Type and confirm a strong password.  
    3️⃣ Click **"Protect"** to encrypt your PDF.  
    4️⃣ Download the protected file when ready — done!
    """)

    # Step 1: Upload PDF (supports drag & drop)
    uploaded_file = st.file_uploader(
        "📂 Import or drag & drop your file here",
        type=["pdf"],
        accept_multiple_files=False
    )

    if uploaded_file is not None:
        st.success(f"✅ File loaded: **{uploaded_file.name}** ({uploaded_file.size / 1024:.2f} KB)")

        # Step 2: Type and confirm password
        col1, col2 = st.columns(2)
        with col1:
            password = st.text_input(
                "🔑 Enter a strong password",
                type="password",
                help="Use at least 8 characters with uppercase, lowercase, numbers, and symbols."
            )
        with col2:
            confirm_password = st.text_input(
                "✅ Confirm password",
                type="password"
            )

        # Real-time password strength checker
        if password:
            label, color, feedback = check_password_strength(password)
            st.markdown(f"**Password Strength:** <span style='color:{color};'>{label}</span>", unsafe_allow_html=True)
            if feedback:
                with st.expander("💡 Suggestions to improve"):
                    for item in feedback:
                        st.write(f"- {item}")
            else:
                st.success("🌟 Excellent! This password is very strong.")

        # Step 3: Protect button
        if st.button("🛡️ Protect", type="primary"):
            # Validation
            if not password:
                st.error("❌ Please enter a password.")
            elif len(password) < 8:
                st.error("❌ Password must be at least 8 characters long.")
            elif password != confirm_password:
                st.error("❌ Passwords do not match. Please re-type.")
            else:
                try:
                    # Encrypt the PDF
                    pdf_data = uploaded_file.read()
                    encrypted_b64 = encrypt_file(pdf_data, password)

                    # Prepare filename
                    enc_filename = uploaded_file.name + ".locked"
                    
                    # Log success (if username exists, else log as "anonymous")
                    username = st.session_state.username or "anonymous"
                    log_action(username, "protect", uploaded_file.name, True)

                    st.success(f"✅ PDF protected successfully!")

                    # Step 4: Download
                    st.download_button(
                        label="📥 Download Protected PDF",
                        data=encrypted_b64,
                        file_name=enc_filename,
                        mime="text/plain"
                    )
                    # Also save locally
                    with open(enc_filename, "w") as f:
                        f.write(encrypted_b64)
                    st.info(f"📁 Also saved locally as **{enc_filename}**")
                except Exception as e:
                    st.error(f"❌ Protection failed: {e}")
                    username = st.session_state.username or "anonymous"
                    log_action(username, "protect", uploaded_file.name, False)

# ============================================
# PAGE 3: UNLOCK PDF (Decrypt with Password)
# ============================================
elif menu == "🔓 Unlock PDF":
    st.header("🔓 Unlock a PDF Document")
    st.markdown("""
    **How it works:**  
    1️⃣ Type (or speak) the password used to protect the PDF.  
    2️⃣ Upload the `.locked` file.  
    3️⃣ Click **"Unlock"** to decrypt and download your PDF.
    """)

    # ---------- Get the password (Manual or Voice) ----------
    st.subheader("🔑 Enter the password")

    use_voice = st.radio(
        "How would you like to provide the password?",
        ["⌨️ Type manually", "🎤 Speak it"],
        horizontal=True
    )

    password = ""

    if use_voice == "⌨️ Type manually":
        password = st.text_input("Type the password:", type="password")
    else:  # Voice
        if st.button("🎤 Click to speak your password"):
            with st.spinner("Listening..."):
                spoken = listen_for_phrase()
                if spoken:
                    st.success(f"✅ Heard: **'{spoken}'**")
                    # Store in session so it persists
                    st.session_state.spoken_password = spoken
                else:
                    st.error("❌ Could not hear you. Try again or switch to typing.")

        # Show what was spoken
        if 'spoken_password' in st.session_state:
            password = st.session_state.spoken_password
            # Mask it visually (show asterisks)
            st.text_input("Password (from voice):", value="*" * len(password), disabled=True)

    # ---------- Upload the locked file ----------
    st.subheader("📂 Upload the protected file")
    encrypted_file = st.file_uploader(
        "Choose the .locked file",
        type=["locked", "txt"],
        accept_multiple_files=False
    )

    # ---------- Unlock button ----------
    if encrypted_file is not None:
        if st.button("🔓 Unlock", type="primary"):
            if not password:
                st.error("❌ Please provide a password (type or speak it).")
            else:
                try:
                    encrypted_b64 = encrypted_file.read().decode('utf-8')
                    original_data = decrypt_file(encrypted_b64, password)

                    st.success("✅ PDF unlocked successfully!")
                    username = st.session_state.username or "anonymous"
                    log_action(username, "unlock", encrypted_file.name, True)

                    # Show inline preview
                    import base64
                    pdf_base64 = base64.b64encode(original_data).decode('utf-8')
                    pdf_display = f'''
                        <div style="margin-top: 20px; border: 1px solid #ddd; border-radius: 8px; overflow: hidden;">
                            <iframe src="data:application/pdf;base64,{pdf_base64}" 
                                    width="100%" 
                                    height="500" 
                                    type="application/pdf"
                                    style="border: none;">
                            </iframe>
                        </div>
                    '''
                    st.markdown(pdf_display, unsafe_allow_html=True)

                    # Download button
                    st.download_button(
                        label="📥 Download Unlocked PDF",
                        data=original_data,
                        file_name="unlocked.pdf",
                        mime="application/pdf"
                    )

                    # Clear spoken password after successful unlock
                    if 'spoken_password' in st.session_state:
                        del st.session_state.spoken_password

                except Exception as e:
                    st.error(f"❌ Unlock failed! Wrong password or corrupted file. Error: {e}")
                    username = st.session_state.username or "anonymous"
                    log_action(username, "unlock", encrypted_file.name, False)
                    # Clear spoken password on failure too
                    if 'spoken_password' in st.session_state:
                        del st.session_state.spoken_password

# ============================================
# PAGE 4: POPUP DEMO (Educational)
# ============================================
elif menu == "🎭 Popup Demo":
    st.header("🎭 Browser Popup Demo - Educational")
    st.markdown("""
    **Cybersecurity Lesson:**  
    Popups like `alert()`, `confirm()`, and `prompt()` are used in **phishing attacks** 
    to trick users into revealing sensitive information or clicking malicious links.  
    This demo shows how they work so you can recognize them!
    """)
    
    st.warning("⚠️ These popups are REAL browser dialogs. They will block the page until you dismiss them.")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📢 Alert Popup", use_container_width=True):
            st.components.v1.html("""
                <script>
                    alert("🚨 This is an ALERT popup!\\n\\nUsed to display important information.\\nIn phishing, attackers fake this to panic users.");
                </script>
            """, height=0)
            st.success("✅ Alert displayed.")
    
    with col2:
        if st.button("❓ Confirm Popup", use_container_width=True):
            st.components.v1.html("""
                <script>
                    var result = confirm("❓ Do you want to continue?\\n\\nThis is a CONFIRM popup.\\nVictims often click 'OK' without thinking.");
                    if (result) {
                        alert("✅ You clicked OK (YES).");
                    } else {
                        alert("❌ You clicked Cancel (NO).");
                    }
                </script>
            """, height=0)
            st.success("✅ Confirm displayed.")
    
    with col3:
        if st.button("✏️ Prompt Popup", use_container_width=True):
            st.components.v1.html("""
                <script>
                    var userInput = prompt("✏️ Enter your name:\\n\\nThis is a PROMPT popup.\\nAttackers use this to steal info (e.g., 'Enter your password')");
                    if (userInput !== null) {
                        alert("✅ You entered: " + userInput);
                    } else {
                        alert("❌ You clicked Cancel.");
                    }
                </script>
            """, height=0)
            st.success("✅ Prompt displayed.")
    
    st.divider()
    
    # Sequential popups (3 in a row)
    if st.button("⏳ Sequential Popups (3x)", type="primary", use_container_width=True):
        st.components.v1.html("""
            <script>
                alert("1️⃣ First popup: ALERT\\n\\n'Your computer is infected!'");
                var result = confirm("2️⃣ Second popup: CONFIRM\\n\\n'Click OK to scan for viruses.'");
                if (result) {
                    var name = prompt("3️⃣ Third popup: PROMPT\\n\\n'Enter your username to start the scan.'");
                    if (name !== null) {
                        alert("✅ Sequence complete! You entered: " + name);
                    } else {
                        alert("❌ Sequence cancelled at prompt.");
                    }
                } else {
                    alert("❌ Sequence cancelled at confirm.");
                }
            </script>
        """, height=0)
        st.success("✅ 3 sequential popups triggered!")
    
    # Random popups
    st.divider()
    st.subheader("🎲 Annoying Random Popups (Phishing Simulation)")
    st.markdown("""
    **Click 'Start'** – a popup will appear every 3 seconds with a fake warning.  
    This simulates aggressive adware or phishing popups.
    """)
    
    col_start, col_stop = st.columns(2)
    with col_start:
        if st.button("▶️ Start Random Popups", use_container_width=True):
            st.components.v1.html("""
                <script>
                    var messages = [
                        "🎯 Your PC is slowing down!",
                        "🔥 Virus detected! Click OK to remove.",
                        "💰 You won a $1000 gift card!",
                        "⚠️ Your password was leaked!",
                        "📧 You have 5 unread messages.",
                        "🔒 Update your antivirus now!"
                    ];
                    var interval = setInterval(function() {
                        var randomMsg = messages[Math.floor(Math.random() * messages.length)];
                        alert(randomMsg);
                    }, 3000);
                    
                    // Store interval ID so it can be stopped
                    window.randomInterval = interval;
                    
                    // Alert the user that it started
                    alert("🎲 Random popups started! Click 'Stop' to end them.");
                </script>
            """, height=0)
            st.success("✅ Random popups started! Click 'Stop' below to end them.")
    
    with col_stop:
        if st.button("⏹️ Stop Random Popups", use_container_width=True):
            st.components.v1.html("""
                <script>
                    if (window.randomInterval) {
                        clearInterval(window.randomInterval);
                        window.randomInterval = null;
                        alert("🛑 Random popups stopped.");
                    } else {
                        alert("ℹ️ No random popups running.");
                    }
                </script>
            """, height=0)
            st.success("✅ Stop command sent!")
    
    st.divider()
    st.caption("💡 **Educational Purpose Only:** Never use these techniques to trick people without their consent.")

    
        