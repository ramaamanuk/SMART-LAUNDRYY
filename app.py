import streamlit as st
import sqlite3
import hashlib
import hmac
import secrets
from pathlib import Path
from datetime import datetime
from PIL import Image
import io

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "smart_laundry.db"
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="Smart Laundry", page_icon="🧺", layout="wide")

# ---------------- DATABASE ----------------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member'
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            weight REAL NOT NULL,
            service TEXT NOT NULL,
            rate INTEGER NOT NULL,
            subtotal INTEGER NOT NULL,
            discount INTEGER NOT NULL,
            total INTEGER NOT NULL,
            payment_method TEXT NOT NULL,
            payment_status TEXT NOT NULL,
            laundry_status TEXT NOT NULL DEFAULT 'Menunggu',
            proof_path TEXT,
            created_at TEXT NOT NULL
        );
        """)
        admin = conn.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        if not admin:
            conn.execute(
                "INSERT INTO users(name, username, password_hash, role) VALUES (?, ?, ?, ?)",
                ("Administrator", "admin", hash_password("admin123"), "admin")
            )

def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + ":" + digest.hex()

def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split(":")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 200_000)
        return hmac.compare_digest(candidate.hex(), digest_hex)
    except Exception:
        return False

def money(value):
    return "Rp" + f"{int(value):,}".replace(",", ".")

def save_upload(uploaded, prefix):
    if uploaded is None:
        return None
    if uploaded.size > 2 * 1024 * 1024:
        st.error("Ukuran gambar maksimal 2 MB.")
        return None
    try:
        image = Image.open(uploaded)
        image.verify()
    except Exception:
        st.error("File harus berupa gambar yang valid.")
        return None
    ext = Path(uploaded.name).suffix.lower()
    if ext not in [".png", ".jpg", ".jpeg", ".webp"]:
        ext = ".png"
    filename = f"{prefix}_{secrets.token_hex(8)}{ext}"
    path = UPLOAD_DIR / filename
    uploaded.seek(0)
    path.write_bytes(uploaded.read())
    return str(path.relative_to(APP_DIR))

def get_setting(key):
    with db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None

def set_setting(key, value):
    with db() as conn:
        conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value)
        )

init_db()

# ---------------- STYLE ----------------
st.markdown("""
<style>
.stApp { background: #f1f5f9; color: #1e293b; }
.block-container { padding-top: 1.6rem; max-width: 1450px; }
[data-testid="stSidebar"] { background: #172554; }
[data-testid="stSidebar"] * { color: white !important; }
h1,h2,h3 { color: #172554; }
div[data-testid="stMetric"] {
 background: white; border-left: 5px solid #2563eb;
 padding: 18px; border-radius: 13px; box-shadow: 0 3px 12px #0000000a;
}
div.stButton > button {
 background: #2563eb; color: white; border: 0; border-radius: 8px;
 font-weight: 600; min-height: 2.6rem;
}
div.stButton > button:hover { background: #1d4ed8; color: white; border: 0; }
.panel {
 background: white; padding: 20px; border-radius: 14px;
 box-shadow: 0 3px 12px #0000000a; margin-bottom: 15px;
}
.small-note { color: #64748b; font-size: .85rem; }
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION ----------------
if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

def current_user():
    return st.session_state.user

def register_user(name, username, password):
    with db() as conn:
        try:
            conn.execute(
                "INSERT INTO users(name,username,password_hash,role) VALUES(?,?,?,'member')",
                (name, username, hash_password(password))
            )
            return True
        except sqlite3.IntegrityError:
            return False

def login_user(username, password):
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    if row and verify_password(password, row["password_hash"]):
        st.session_state.user = dict(row)
        st.session_state.page = "Dashboard"
        return True
    return False

def logout():
    st.session_state.user = None
    st.rerun()

# ---------------- AUTH ----------------
if current_user() is None:
    st.markdown("<h1 style='text-align:center'>🧺 Smart Laundry</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#64748b'>Sistem pemesanan dan pengelolaan laundry</p>", unsafe_allow_html=True)
    left, center, right = st.columns([1, 1.25, 1])
    with center:
        tab_login, tab_register = st.tabs(["Login", "Daftar Member"])
        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                if login_user(username.strip(), password):
                    st.rerun()
                else:
                    st.error("Username atau password salah.")
            st.info("TUNG TUNG SAHUR")
        with tab_register:
            with st.form("register_form"):
                name = st.text_input("Nama lengkap")
                new_username = st.text_input("Username")
                new_password = st.text_input("Password", type="password")
                confirm_password = st.text_input("Ulangi password", type="password")
                submitted_reg = st.form_submit_button("Buat Akun", use_container_width=True)
            if submitted_reg:
                if not name.strip() or not new_username.strip() or not new_password:
                    st.error("Semua kolom wajib diisi.")
                elif len(new_password) < 6:
                    st.error("Password minimal 6 karakter.")
                elif new_password != confirm_password:
                    st.error("Konfirmasi password tidak cocok.")
                elif register_user(name.strip(), new_username.strip(), new_password):
                    st.success("Akun berhasil dibuat. Silakan login.")
                else:
                    st.error("Username sudah digunakan.")
    st.stop()

user = current_user()
is_admin = user["role"] == "admin"

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.markdown("# 🧺 Smart Laundry")
    st.caption(f"{user['name']} · {'Admin' if is_admin else 'Member'}")
    st.divider()
    pages = [
    "Dashboard",
    "Kelola Pesanan",
    "Daftar Member",
    "Pengaturan Pembayaran"
] if is_admin else [
    "Dashboard",
    "Buat Pesanan",
    "Riwayat Pesanan",
    "Akun Saya"
]
    for page in pages:
        if st.button(page, key=f"nav_{page}", use_container_width=True):
            st.session_state.page = page
            st.rerun()
    st.divider()
    if st.button("Keluar", use_container_width=True):
        logout()

page = st.session_state.page
st.title(page)

# ---------------- DATA HELPERS ----------------
def load_orders(member_only=False):
    with db() as conn:
        if member_only:
            return conn.execute(
                "SELECT * FROM orders WHERE username=? ORDER BY id DESC", (user["username"],)
            ).fetchall()
        return conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()

def refresh():
    st.rerun()
# ---------------- DASHBOARD ----------------
if page == "Dashboard":
    all_orders = load_orders(member_only=not is_admin)

    total_orders = len(all_orders)

    processing = sum(
        1 for o in all_orders
        if o["laundry_status"] == "Diproses"
    )

    if is_admin:
        c1, c2, c3 = st.columns(3)

        c1.metric("Total Pesanan", total_orders)
        c2.metric("Pesanan Diproses", processing)

        paid_income = sum(
            o["total"]
            for o in load_orders()
            if o["payment_status"] == "Lunas"
        )

        c3.metric("Total Pendapatan", money(paid_income))

    else:
        c1, c2 = st.columns(2)

        c1.metric("Total Pesanan", total_orders)
        c2.metric("Pesanan Diproses", processing)

    st.markdown(
        "<div class='panel'><h3>Selamat datang di Smart Laundry!</h3>"
        "<p>Kelola layanan laundry dengan lebih mudah dan praktis.</p></div>",
        unsafe_allow_html=True
    )

    st.subheader("Pesanan Terbaru")

    if all_orders:
        rows = [{
            "ID": o["id"],
            "Pelanggan": o["customer_name"],
            "Layanan": o["service"],
            "Berat": f"{o['weight']:g} kg",
            "Total": money(o["total"]),
            "Pembayaran": o["payment_status"],
            "Status": o["laundry_status"]
        } for o in all_orders[:5]]

        st.dataframe(rows, use_container_width=True, hide_index=True)

    else:
        st.info("Belum ada pesanan.")

# ---------------- CREATE ORDER ----------------

elif page == "Buat Pesanan" and not is_admin:

    st.markdown("""
    <div class='panel'>
        <h3>Form Pesanan Laundry</h3>
        <p class='small-note'>Isi data laundry yang ingin dicuci.</p>
    </div>
    """, unsafe_allow_html=True)

    customer_name = st.text_input(
        "Nama pelanggan",
        value=user["name"]
    )

    weight = st.number_input(
        "Berat laundry (kg)",
        min_value=0.5,
        max_value=1000.0,
        value=1.0,
        step=0.5
    )

    service_label = st.selectbox(
        "Jenis layanan",
        [
            "Reguler — Rp5.000/kg",
            "Express — Rp8.000/kg"
        ]
    )

    if service_label.startswith("Reguler"):
        service = "Reguler"
        rate = 5000
    else:
        service = "Express"
        rate = 8000

    # Perhitungan harga otomatis
    subtotal = int(weight * rate)
    discount = int(subtotal * 0.10) if subtotal >= 50000 else 0
    total = subtotal - discount

    st.markdown("### Rincian Pembayaran")

    col1, col2 = st.columns(2)

    col1.metric("Harga per kg", money(rate))
    col2.metric("Berat Laundry", f"{weight:g} kg")

    st.write(f"Subtotal: {money(subtotal)}")
    st.write(f"Diskon: {money(discount)}")

    st.success(f"TOTAL PEMBAYARAN: {money(total)}")

    st.divider()

    # Pilihan metode pembayaran
    method = st.selectbox(
        "Metode pembayaran",
        ["Tunai", "Transfer", "QRIS"]
    )

    if method == "QRIS":

        st.subheader("Pembayaran QRIS")

        qris_path = get_setting("qris_path")

        if qris_path and (APP_DIR / qris_path).exists():
            st.image(
                str(APP_DIR / qris_path),
                caption="Scan QRIS untuk membayar",
                width=280
            )
        else:
            st.warning("QRIS belum diunggah oleh Admin.")

    elif method == "Transfer":

        st.subheader("Informasi Transfer Bank")

        bank_name = get_setting("bank_name")
        bank_account = get_setting("bank_account")
        bank_holder = get_setting("bank_holder")

        if bank_name and bank_account and bank_holder:

            st.info(f"""
            **Bank:** {bank_name}

            **Nomor Rekening:** {bank_account}

            **Atas Nama:** {bank_holder}

            **Total Transfer:** {money(total)}
            """)

        else:
            st.warning(
                "Informasi rekening belum ditambahkan oleh Admin."
            )

    proof_upload = None

    if method in ["Transfer", "QRIS"]:
        proof_upload = st.file_uploader(
            "Upload bukti pembayaran",
            type=["png", "jpg", "jpeg", "webp"],
            key="member_payment_proof"
        )

    if st.button("Buat Pesanan", use_container_width=True):

        if not customer_name.strip():
            st.error("Nama pelanggan wajib diisi.")

        elif method == "QRIS" and not get_setting("qris_path"):
            st.error("QRIS belum tersedia.")

        elif method == "Transfer" and not (
            get_setting("bank_name")
            and get_setting("bank_account")
            and get_setting("bank_holder")
        ):
            st.error("Informasi rekening belum tersedia.")

        else:

            proof_path = None

            if proof_upload is not None:
                proof_path = save_upload(
                    proof_upload,
                    "proof"
                )

                if proof_path is None:
                    st.stop()

            if method == "Tunai":
                payment_status = "Belum Dibayar"

            elif proof_path:
                payment_status = "Menunggu Verifikasi"

            else:
                payment_status = "Belum Dibayar"

            with db() as conn:

                conn.execute("""
                    INSERT INTO orders(
                        username,
                        customer_name,
                        weight,
                        service,
                        rate,
                        subtotal,
                        discount,
                        total,
                        payment_method,
                        payment_status,
                        laundry_status,
                        proof_path,
                        created_at
                    )
                    VALUES(
                        ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, 'Menunggu', ?, ?
                    )
                """, (
                    user["username"],
                    customer_name.strip(),
                    weight,
                    service,
                    rate,
                    subtotal,
                    discount,
                    total,
                    method,
                    payment_status,
                    proof_path,
                    datetime.now().strftime("%d-%m-%Y %H:%M")
                ))

            st.success("Pesanan berhasil dibuat.")
            st.rerun()

# ---------------- ORDER MANAGEMENT ----------------
elif page == "Kelola Pesanan" and is_admin:
    orders = load_orders()
    if not orders:
        st.info("Belum ada pesanan.")
    for order in orders:
        with st.expander(f"#{order['id']} · {order['customer_name']} · {money(order['total'])}"):
            a, b = st.columns(2)
            a.write(f"**Member:** {order['username']}")
            a.write(f"**Layanan:** {order['service']} · {order['weight']:g} kg")
            a.write(f"**Tanggal:** {order['created_at']}")
            b.write(f"**Metode:** {order['payment_method']}")
            b.write(f"**Pembayaran:** {order['payment_status']}")
            b.write(f"**Status laundry:** {order['laundry_status']}")
            if order["proof_path"] and (APP_DIR / order["proof_path"]).exists():
                st.image(str(APP_DIR / order["proof_path"]), caption="Bukti pembayaran", width=300)
                x, y = st.columns(2)
                if x.button("Terima Pembayaran", key=f"approve_{order['id']}"):
                    with db() as conn:
                        conn.execute("UPDATE orders SET payment_status='Lunas' WHERE id=?", (order["id"],))
                    st.success("Pembayaran diterima.")
                    st.rerun()
                if y.button("Tolak Pembayaran", key=f"reject_{order['id']}"):
                    with db() as conn:
                        conn.execute("UPDATE orders SET payment_status='Ditolak' WHERE id=?", (order["id"],))
                    st.warning("Pembayaran ditolak.")
                    st.rerun()
            elif order["payment_method"] in ["QRIS", "Transfer"]:
                st.caption("Belum ada bukti pembayaran.")
            status = st.selectbox("Status laundry", ["Menunggu", "Diproses", "Selesai"],
                                  index=["Menunggu","Diproses","Selesai"].index(order["laundry_status"]),
                                  key=f"status_{order['id']}")
            if st.button("Simpan Status", key=f"save_status_{order['id']}"):
                with db() as conn:
                    conn.execute("UPDATE orders SET laundry_status=? WHERE id=?", (status, order["id"]))
                st.success("Status diperbarui.")
                st.rerun()
            if order["payment_method"] == "Tunai" and order["payment_status"] != "Lunas":
                if st.button("Tandai Tunai Lunas", key=f"cash_{order['id']}"):
                    with db() as conn:
                        conn.execute("UPDATE orders SET payment_status='Lunas' WHERE id=?", (order["id"],))
                    st.rerun()

# ---------------- MEMBER HISTORY ----------------
elif page == "Riwayat Pesanan" and not is_admin:
    orders = load_orders(member_only=True)
    if orders:
        data = [{
            "Tanggal": o["created_at"], "Layanan": o["service"], "Berat": f"{o['weight']:g} kg",
            "Total": money(o["total"]), "Pembayaran": o["payment_status"], "Status": o["laundry_status"]
        } for o in orders]
        st.dataframe(data, use_container_width=True, hide_index=True)
    else:
        st.info("Riwayat pesanan masih kosong.")

# ---------------- MEMBERS ----------------
elif page == "Daftar Member" and is_admin:
    with db() as conn:
        members = conn.execute("SELECT name, username FROM users WHERE role='member' ORDER BY name").fetchall()
    if members:
        st.dataframe([{"Nama": m["name"], "Username": m["username"]} for m in members],
                     use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada member terdaftar.")


# ---------------- PAYMENT SETTINGS ----------------

elif page == "Pengaturan Pembayaran" and is_admin:

    st.subheader("Pengaturan Pembayaran")

    st.markdown("### Pengaturan QRIS")

    uploaded_qris = st.file_uploader(
        "Upload gambar QRIS",
        type=["png", "jpg", "jpeg", "webp"],
        key="admin_qris"
    )

    if uploaded_qris:
        st.image(uploaded_qris, width=250)

    st.divider()

    st.markdown("### Pengaturan Transfer Bank")

    bank_name = st.text_input(
        "Nama Bank",
        value=get_setting("bank_name") or "",
        key="admin_bank_name"
    )

    bank_account = st.text_input(
        "Nomor Rekening",
        value=get_setting("bank_account") or "",
        key="admin_bank_account"
    )

    bank_holder = st.text_input(
        "Nama Pemilik Rekening",
        value=get_setting("bank_holder") or "",
        key="admin_bank_holder"
    )

    if st.button(
        "Simpan Pengaturan Pembayaran",
        use_container_width=True
    ):

        if not bank_name.strip() or not bank_account.strip() or not bank_holder.strip():

            st.error("Lengkapi semua informasi rekening.")

        else:

            set_setting("bank_name", bank_name.strip())
            set_setting("bank_account", bank_account.strip())
            set_setting("bank_holder", bank_holder.strip())

            if uploaded_qris is not None:

                path = save_upload(
                    uploaded_qris,
                    "qris"
                )

                if path:
                    set_setting("qris_path", path)

            st.success(
                "Pengaturan pembayaran berhasil disimpan."
            )

            st.rerun()

    saved_qris = get_setting("qris_path")

    if saved_qris and (APP_DIR / saved_qris).exists():

        st.caption("QRIS yang tersimpan:")

        st.image(
            str(APP_DIR / saved_qris),
            width=250
        )

# ---------------- ACCOUNT ----------------
elif page == "Akun Saya" and not is_admin:
    st.subheader("Informasi Akun")
    st.write(f"**Nama:** {user['name']}")
    st.write(f"**Username:** {user['username']}")
    st.write("**Role:** Member")
    st.info("Untuk mengganti password, hubungi Admin aplikasi.")
