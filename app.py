import os
import glob
import zipfile
import shutil
from datetime import datetime, timedelta

import requests
import pandas as pd
import numpy as np
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# ==============================================================================
# CẤU HÌNH STREAMLIT
# ==============================================================================

st.set_page_config(
    page_title="Hệ thống sàng lọc cổ phiếu tự động",
    layout="wide"
)


# ==============================================================================
# NGUỒN DỮ LIỆU
# ==============================================================================

CAFEF_SOURCE_URL = "https://cafef.vn/du-lieu/du-lieu-download.chn"

# Pattern URL thật của nút "Upto 3 sàn" (Đã điều chỉnh) trên trang CafeF,
# lấy trực tiếp từ HTML của trang vào ngày 04/09/2026, ví dụ cho 03/09/2026:
#   https://cafef1.mediacdn.vn/data/ami_data/20260903/CafeF.SolieuGD.Upto03092026.zip
CAFEF_AMI_BASE_URL = "https://cafef1.mediacdn.vn/data/ami_data"

DATA_DIR = "data"
EXTRACT_DIR = os.path.join(DATA_DIR, "extracted")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(EXTRACT_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)


# ==============================================================================
# GIAO DIỆN: MÀU SẮC, FONT, CSS
# Màu theo quy ước bảng điện Việt Nam: xanh = tăng, đỏ = giảm, vàng = tham chiếu
# ==============================================================================

UP = "#0A9A5B"
DOWN = "#E0383B"
REF = "#D99A06"
INK = "#14202B"
MUTED = "#5F6B76"
LINE = "#DCE2E8"
GRID = "#EEF1F4"
BRAND = "#0B3C49"
SMA20_COLOR = "#2563EB"
SMA50_COLOR = "#F08A00"

FONT = "Be Vietnam Pro, Segoe UI, Arial, sans-serif"

PLOT_CONFIG = {
    "displaylogo": False,
    "displayModeBar": False,   # ẩn thanh công cụ rối mắt; dùng kéo, lăn chuột, nút 1T/3T/6T
    "scrollZoom": True,        # lăn chuột để phóng to / thu nhỏ
    "doubleClick": "reset+autosize"
}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

:root {
    --ink: #14202B;
    --muted: #5F6B76;
    --line: #DCE2E8;
    --paper: #E9EEF2;
    --panel: #FFFFFF;
    --brand: #0B3C49;
    --up: #0A9A5B;
    --down: #E0383B;
    --ref: #D99A06;
    --shadow: 0 1px 2px rgba(20, 32, 43, 0.05), 0 10px 28px rgba(20, 32, 43, 0.06);
}

.stApp,
.stApp p,
.stApp div,
.stApp label,
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp li,
.stApp a,
.stApp button,
.stApp input,
.stApp textarea {
    font-family: 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif !important;
    font-variant-numeric: tabular-nums;
}

.stApp { background: var(--paper); color: var(--ink); }

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.stDeployButton, [data-testid="stDeployButton"], .stAppDeployButton { display: none !important; }

.block-container {
    padding-top: 2rem;
    padding-bottom: 4rem;
    max-width: 1320px;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background: var(--panel);
    border-right: 1px solid var(--line);
}
section[data-testid="stSidebar"][aria-expanded="true"] { min-width: 330px; max-width: 330px; }
section[data-testid="stSidebar"] input { font-size: 0.9rem; }
section[data-testid="stSidebar"] .block-container,
section[data-testid="stSidebar"] > div:first-child { padding-top: 1.4rem; }

.brand { display: flex; align-items: center; gap: 12px; margin-bottom: 1.6rem; }
.brand-name { font-weight: 800; font-size: 1.05rem; line-height: 1.2; }
.brand-sub { color: var(--muted); font-size: 0.78rem; margin-top: 2px; }
.side-h { font-weight: 700; font-size: 0.95rem; margin: 0 0 0.6rem; }

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div { border-radius: 10px !important; }

section[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    background: var(--brand);
    color: #fff;
    border: 0;
    border-radius: 10px;
    padding: 0.6rem 1rem;
    font-weight: 600;
}
section[data-testid="stSidebar"] .stButton > button:hover { background: #0F5566; color: #fff; }
section[data-testid="stSidebar"] .stButton > button:focus-visible { outline: 3px solid #7FC4D3; outline-offset: 2px; }
.side-src { color: var(--muted); font-size: 0.82rem; margin-top: 0.8rem; }
.side-src a { color: var(--brand); font-weight: 600; }

/* ---------- Tiêu đề trang ---------- */
.page-head h1 {
    font-size: 1.5rem;
    font-weight: 800;
    letter-spacing: -0.015em;
    margin: 0;
    padding: 0;
}
.page-head p { color: var(--muted); font-size: 0.88rem; margin: 4px 0 20px; }

/* ---------- Hero: mã đang xem ---------- */
.hero {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 22px 36px;
    background: var(--brand);
    color: #fff;
    border-radius: 22px;
    padding: 28px 34px;
    box-shadow: var(--shadow);
}
.hero-ticker {
    font-size: 3.2rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1;
    display: flex;
    align-items: center;
    gap: 14px;
}
.hero-tag {
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0;
    border: 1px solid rgba(255, 255, 255, 0.4);
    border-radius: 7px;
    padding: 3px 10px;
}
.hero-meta { color: rgba(255, 255, 255, 0.7); font-size: 0.82rem; margin-top: 6px; }
.hero-id .hero-ticker + .hero-meta { margin-top: 12px; }
.board { display: flex; gap: 22px; margin-top: 16px; flex-wrap: wrap; }
.board div { display: flex; flex-direction: column; gap: 2px; }
.board span { font-size: 0.74rem; color: rgba(255, 255, 255, 0.66); }
.board b { font-size: 1.02rem; font-weight: 700; }
.hero-mid { flex: 1 1 220px; min-width: 200px; height: 110px; }
.hero-mid svg { width: 100%; height: 100%; display: block; }
.hero-px { text-align: right; }
.hero-price { font-size: 2.7rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1; }
.hero-chg {
    display: inline-block;
    font-size: 0.98rem;
    font-weight: 700;
    border-radius: 999px;
    padding: 4px 14px;
    margin-top: 10px;
    background: rgba(255, 255, 255, 0.1);
}
.hero-chg.up { color: #62E3A6; }
.hero-chg.down { color: #FF9A9A; }
.hero-chg.ref { color: #F4CC62; }
.hero-sig { border-radius: 16px; padding: 14px 24px; min-width: 132px; text-align: center; }
.hero-sig-l { font-size: 0.78rem; opacity: 0.85; }
.hero-sig-v { font-size: 1.8rem; font-weight: 800; line-height: 1.2; }
.sig-BUY { background: var(--up); color: #fff; }
.sig-SELL { background: var(--down); color: #fff; }
.sig-HOLD { background: var(--ref); color: #1E1500; }

/* ---------- Ô chỉ số (bento) ---------- */
.tiles {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 12px;
    margin: 14px 0 0;
}
.tile { border-radius: 18px; padding: 16px 18px 15px; background: var(--tint, #fff); color: var(--tink, var(--ink)); }
.tile-l { font-size: 0.8rem; font-weight: 500; opacity: 0.8; display: flex; align-items: center; gap: 7px; }
.tile-l i { width: 9px; height: 9px; border-radius: 50%; display: inline-block; background: var(--dot, currentColor); }
.tile-v { font-size: 1.5rem; font-weight: 800; margin-top: 6px; letter-spacing: -0.01em; }
.tile-n { font-size: 0.76rem; opacity: 0.72; margin-top: 3px; }
@media (max-width: 1000px) {
    .tiles { grid-template-columns: repeat(2, 1fr); }
    .hero-ticker { font-size: 2.4rem; }
    .hero-px { text-align: left; }
}

/* ---------- Tiêu đề từng khối ---------- */
.sec { margin: 34px 0 12px; display: flex; align-items: baseline; gap: 6px 14px; flex-wrap: wrap; }
.sec-t { font-size: 1.18rem; font-weight: 800; letter-spacing: -0.01em; }
.sec-d { color: var(--muted); font-size: 0.84rem; }

/* ---------- Biểu đồ ---------- */
div[data-testid="stPlotlyChart"] {
    background: var(--panel);
    border-radius: 20px;
    padding: 14px 14px 8px;
    box-shadow: var(--shadow);
}

/* ---------- Tổng hợp tín hiệu ---------- */
.sigtiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 0 0 16px; }
.sgt { border-radius: 18px; padding: 16px 20px; background: var(--tint); color: var(--tink); }
.sgt-n { font-size: 2.2rem; font-weight: 800; line-height: 1.05; letter-spacing: -0.02em; }
.sgt-l { font-size: 0.86rem; font-weight: 600; margin-top: 4px; }
.sgt-b { height: 6px; border-radius: 999px; background: rgba(255, 255, 255, 0.7); margin-top: 12px; overflow: hidden; }
.sgt-b i { display: block; height: 100%; border-radius: 999px; background: var(--bar); }
.sgt-p { font-size: 0.76rem; opacity: 0.75; margin-top: 6px; }
@media (max-width: 1000px) { .sigtiles { grid-template-columns: repeat(2, 1fr); } }

div[data-testid="stDataFrame"] {
    border-radius: 18px;
    overflow: hidden;
    box-shadow: var(--shadow);
}

div[role="radiogroup"] label { font-weight: 600; }
"""


def render_html(markup: str, target=st):
    # Gộp thành 1 dòng để Markdown không hiểu nhầm khoảng trắng đầu dòng là code block
    target.markdown(" ".join(markup.split()), unsafe_allow_html=True)


def inject_css():
    render_html(f"<style>{CSS}</style>")


def section_head(title: str, desc: str = ""):
    desc_html = f"<span class='sec-d'>{desc}</span>" if desc else ""
    render_html(
        f"<div class='sec'><span class='sec-t'>{title}</span>{desc_html}</div>"
    )


def fmt_num(value, spec: str = "{:,.2f}") -> str:
    return spec.format(value) if pd.notna(value) else "-"


def board_color(value, reference):
    # Quy ước bảng điện: cao hơn tham chiếu = xanh, thấp hơn = đỏ, bằng = vàng
    if pd.isna(reference):
        return "#FFFFFF"
    if value > reference:
        return "#62E3A6"
    if value < reference:
        return "#FF9A9A"
    return "#F4CC62"


def sparkline_svg(values, up: bool) -> str:
    vals = [float(v) for v in values]

    if len(vals) < 2:
        return ""

    if len(vals) > 140:
        idx = np.linspace(0, len(vals) - 1, 140).astype(int)
        vals = [vals[i] for i in idx]

    width, height = 600, 110
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    n = len(vals)

    points = [
        (
            i / (n - 1) * width,
            height - 8 - (v - lo) / span * (height - 24)
        )
        for i, v in enumerate(vals)
    ]

    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
    area = f"{line} L{width},{height} L0,{height} Z"
    color = "#62E3A6" if up else "#FF9A9A"

    return (
        f'<svg viewBox="0 0 {width} {height}" preserveAspectRatio="none" aria-hidden="true">'
        f'<defs><linearGradient id="sparkfill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{color}" stop-opacity="0.38"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/>'
        f'</linearGradient></defs>'
        f'<path d="{area}" fill="url(#sparkfill)"/>'
        f'<path d="{line}" fill="none" stroke="{color}" stroke-width="2.2" '
        f'stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'</svg>'
    )


def style_fig(fig, height: int, top_margin: int = 46):
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=58, t=top_margin, b=38),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=INK, size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.0,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=12)
        ),
        hovermode="x unified",
        hoverlabel=dict(
            font_family=FONT,
            bgcolor="rgba(255,255,255,0.96)",
            bordercolor=LINE,
            font_color=INK
        ),
        dragmode="pan",
        xaxis_rangeslider_visible=False
    )

    # Trục ngày: luôn hiện ngày/tháng/năm ở đáy biểu đồ, bỏ khoảng trống cuối tuần
    fig.update_xaxes(
        showgrid=False,
        linecolor=LINE,
        tickformat="%d/%m/%y",
        hoverformat="%d/%m/%Y",
        tickfont=dict(size=11, color=MUTED),
        tickangle=0,
        nticks=9,
        automargin=True,
        rangebreaks=[dict(bounds=["sat", "mon"])],
        showspikes=True,
        spikemode="across",
        spikesnap="cursor",
        spikecolor="#9AA7B2",
        spikethickness=1,
        spikedash="dot"
    )

    # Trục giá đặt bên phải như các sàn giao dịch
    fig.update_yaxes(
        side="right",
        gridcolor=GRID,
        zeroline=False,
        showline=False,
        tickfont=dict(size=11, color=MUTED),
        automargin=True
    )

    return fig


def show_plot(fig):
    st.plotly_chart(
        fig,
        theme=None,
        config=PLOT_CONFIG
    )


def show_df(obj, height=None):
    # Tương thích nhiều phiên bản Streamlit (width="stretch" là cú pháp mới)
    try:
        st.dataframe(
            obj,
            width="stretch",
            hide_index=True,
            height=height
        )
    except TypeError:
        st.dataframe(
            obj,
            use_container_width=True,
            hide_index=True,
            height=height
        )


def style_map(styler, func, subset):
    fn = getattr(styler, "map", None) or styler.applymap
    return fn(func, subset=subset)


def color_signal(value):
    palette = {
        "BUY": "background-color:#DDF3E8;color:#06643A;font-weight:700",
        "SELL": "background-color:#FBE0E0;color:#9B1C1C;font-weight:700"
    }

    return palette.get(
        value,
        "background-color:#F1F3F5;color:#5F6B76;font-weight:600"
    )


def color_rsi(value):
    if pd.isna(value):
        return ""
    if value >= 70:
        return "color:#B42323;font-weight:600"
    if value <= 30:
        return "color:#067A47;font-weight:600"
    return ""


# ==============================================================================
# TASK 1: AUTOMATED DATA PIPELINE
# ==============================================================================

def _build_cafef_upto_url(date: datetime, raw: bool = False) -> str:
    
    date_folder = date.strftime("%Y%m%d")
    date_suffix = date.strftime("%d%m%Y")
    raw_part = "Raw." if raw else ""
    filename = f"CafeF.SolieuGD.{raw_part}Upto{date_suffix}.zip"
    return f"{CAFEF_AMI_BASE_URL}/{date_folder}/{filename}"


def download_cafef_data(max_days_back: int = 10) -> str | None:
   
    today = datetime.now()

    for i in range(max_days_back):
        check_date = today - timedelta(days=i)
        url = _build_cafef_upto_url(check_date)
        local_path = os.path.join(DATA_DIR, os.path.basename(url))

        if os.path.exists(local_path):
            return local_path  # Đã có sẵn, không cần tải lại

        try:
            resp = requests.get(url, timeout=20)
        except requests.RequestException:
            continue


        if resp.status_code == 200 and resp.content[:2] == b"PK":
            with open(local_path, "wb") as f:
                f.write(resp.content)
            return local_path

    return None


def extract_zip_files():
    """
    Tự động tìm và giải nén tất cả file ZIP trong thư mục data.
    Người dùng không cần giải nén thủ công.
    """

    zip_files = glob.glob(
        os.path.join(DATA_DIR, "*.zip")
    )

    extracted_count = 0

    for zip_file in zip_files:

        try:

            with zipfile.ZipFile(
                zip_file,
                "r"
            ) as zip_ref:

                zip_ref.extractall(
                    EXTRACT_DIR
                )

            extracted_count += 1

        except Exception as e:

            st.warning(
                f"Không thể giải nén {os.path.basename(zip_file)}: {e}"
            )

    return extracted_count


def find_latest_file(patterns):
    """
    Tự động tìm file dữ liệu mới nhất.
    """

    files = []

    for pattern in patterns:

        files.extend(
            glob.glob(pattern)
        )

    if not files:
        return None

    return max(
        files,
        key=os.path.getmtime
    )


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    """
    Tự động:
    1. Quét file dữ liệu
    2. Đọc dữ liệu
    3. Chuẩn hóa
    4. Xử lý missing values
    5. Xử lý duplicate
    6. Chuẩn hóa ngày và numeric
    7. Loại bỏ quan sát không hợp lệ
    8. Hợp nhất dữ liệu HOSE, HNX, UPCOM
    """

    # --------------------------------------------------------------------------
    # Tự động tải dữ liệu mới nhất từ CafeF (Task 1 - Download)
    # --------------------------------------------------------------------------

    downloaded_path = download_cafef_data()

    if downloaded_path is None:
        st.warning(
            "Không tải được dữ liệu mới từ CafeF (có thể do mất mạng hoặc "
            "CafeF chưa đăng dữ liệu hôm nay). Hệ thống sẽ dùng dữ liệu đã "
            "có sẵn trong thư mục 'data/' (nếu có)."
        )

    # --------------------------------------------------------------------------
    # Tự động giải nén các file ZIP
    # --------------------------------------------------------------------------

    extract_zip_files()

    # --------------------------------------------------------------------------
    # Tìm file của 3 sàn
    # --------------------------------------------------------------------------

    file_patterns = {

        "HOSE": [
            os.path.join(
                DATA_DIR,
                "CafeF.HSX.*.csv"
            ),
            os.path.join(
                EXTRACT_DIR,
                "**",
                "CafeF.HSX.*.csv"
            )
        ],

        "HNX": [
            os.path.join(
                DATA_DIR,
                "CafeF.HNX.*.csv"
            ),
            os.path.join(
                EXTRACT_DIR,
                "**",
                "CafeF.HNX.*.csv"
            )
        ],

        "UPCOM": [
            os.path.join(
                DATA_DIR,
                "CafeF.UPCOM.*.csv"
            ),
            os.path.join(
                EXTRACT_DIR,
                "**",
                "CafeF.UPCOM.*.csv"
            )
        ]
    }

    dfs = []

    # --------------------------------------------------------------------------
    # Đọc dữ liệu từng sàn
    # --------------------------------------------------------------------------

    for exchange, patterns in file_patterns.items():

        files = []

        for pattern in patterns:

            files.extend(
                glob.glob(
                    pattern,
                    recursive=True
                )
            )

        # Loại bỏ file trùng
        files = list(
            set(files)
        )

        if not files:
            continue

        # Chọn file mới nhất
        latest_file = max(
            files,
            key=os.path.getmtime
        )

        try:

            df = pd.read_csv(
                latest_file
            )

            # Chuẩn hóa tên cột
            df.columns = [
                str(c)
                .strip()
                .replace("<", "")
                .replace(">", "")
                .title()
                for c in df.columns
            ]

            # Chuẩn hóa tên Date
            if "Dtyyyymmdd" in df.columns:

                df.rename(
                    columns={
                        "Dtyyyymmdd": "Date"
                    },
                    inplace=True
                )

            # Thêm thông tin sàn
            df["Exchange"] = exchange

            dfs.append(df)

        except Exception as e:

            st.warning(
                f"Không thể đọc file {latest_file}: {e}"
            )

    # --------------------------------------------------------------------------
    # Kiểm tra dữ liệu
    # --------------------------------------------------------------------------

    if not dfs:

        return pd.DataFrame()

    # --------------------------------------------------------------------------
    # Hợp nhất dữ liệu
    # --------------------------------------------------------------------------

    all_data = pd.concat(
        dfs,
        ignore_index=True
    )

    # --------------------------------------------------------------------------
    # Kiểm tra cột bắt buộc
    # --------------------------------------------------------------------------

    required_columns = [
        "Ticker",
        "Date",
        "Open",
        "High",
        "Low",
        "Close",
        "Volume"
    ]

    missing_columns = [
        col
        for col in required_columns
        if col not in all_data.columns
    ]

    if missing_columns:

        st.error(
            "Thiếu cột dữ liệu bắt buộc: "
            + ", ".join(missing_columns)
        )

        return pd.DataFrame()

    # --------------------------------------------------------------------------
    # Chuẩn hóa Date
    # --------------------------------------------------------------------------

    all_data["Date"] = pd.to_datetime(
        all_data["Date"]
        .astype(str)
        .str.replace(
            ".0",
            "",
            regex=False
        ),
        format="%Y%m%d",
        errors="coerce"
    )

    # --------------------------------------------------------------------------
    # Chuẩn hóa Numeric
    # --------------------------------------------------------------------------

    numeric_columns = [
        "Open",
        "High",
        "Low",
        "Close",
        "Volume"
    ]

    for col in numeric_columns:

        all_data[col] = pd.to_numeric(
            all_data[col],
            errors="coerce"
        )

    # --------------------------------------------------------------------------
    # Chuẩn hóa Ticker
    # --------------------------------------------------------------------------

    all_data["Ticker"] = (
        all_data["Ticker"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    # --------------------------------------------------------------------------
    # Xử lý Missing Values
    # --------------------------------------------------------------------------

    all_data.dropna(
        subset=[
            "Ticker",
            "Date",
            "Open",
            "High",
            "Low",
            "Close",
            "Volume"
        ],
        inplace=True
    )

    # --------------------------------------------------------------------------
    # Xử lý Duplicate
    # --------------------------------------------------------------------------

    all_data.drop_duplicates(
        subset=[
            "Ticker",
            "Date"
        ],
        keep="last",
        inplace=True
    )

    # --------------------------------------------------------------------------
    # Loại bỏ dữ liệu không hợp lệ
    # --------------------------------------------------------------------------

    all_data = all_data[
        (all_data["Open"] > 0) &
        (all_data["High"] > 0) &
        (all_data["Low"] > 0) &
        (all_data["Close"] > 0) &
        (all_data["Volume"] >= 0)
    ]

    # --------------------------------------------------------------------------
    # Kiểm tra logic OHLC
    # --------------------------------------------------------------------------

    all_data = all_data[
        (all_data["High"] >= all_data["Low"]) &
        (all_data["High"] >= all_data["Open"]) &
        (all_data["High"] >= all_data["Close"]) &
        (all_data["Low"] <= all_data["Open"]) &
        (all_data["Low"] <= all_data["Close"])
    ]

    # --------------------------------------------------------------------------
    # Sắp xếp
    # --------------------------------------------------------------------------

    all_data.sort_values(
        by=[
            "Ticker",
            "Date"
        ],
        inplace=True
    )

    all_data.reset_index(
        drop=True,
        inplace=True
    )

    # --------------------------------------------------------------------------
    # Lưu dữ liệu đã xử lý
    # --------------------------------------------------------------------------

    processed_file = os.path.join(
        PROCESSED_DIR,
        "stock_data_processed.csv"
    )

    all_data.to_csv(
        processed_file,
        index=False,
        encoding="utf-8-sig"
    )

    return all_data


# ==============================================================================
# TASK 3: TECHNICAL ANALYSIS & TRADING SIGNAL
# ==============================================================================

def calculate_indicators(
    df_single_stock: pd.DataFrame
) -> pd.DataFrame:

    data = (
        df_single_stock
        .copy()
        .sort_values("Date")
        .reset_index(drop=True)
    )

    # --------------------------------------------------------------------------
    # 1. SMA20 - TREND
    # --------------------------------------------------------------------------

    data["SMA20"] = (
        data["Close"]
        .rolling(window=20)
        .mean()
    )

    # --------------------------------------------------------------------------
    # 2. SMA50 - TREND
    # --------------------------------------------------------------------------

    data["SMA50"] = (
        data["Close"]
        .rolling(window=50)
        .mean()
    )

    # --------------------------------------------------------------------------
    # 3. RSI14 - MOMENTUM
    # --------------------------------------------------------------------------

    delta = data["Close"].diff()

    gain = (
        delta
        .where(delta > 0, 0)
        .rolling(window=14)
        .mean()
    )

    loss = (
        -delta
        .where(delta < 0, 0)
        .rolling(window=14)
        .mean()
    )

    rs = gain / loss.replace(
        0,
        np.nan
    )

    data["RSI14"] = (
        100 -
        (
            100 /
            (1 + rs)
        )
    )

    # --------------------------------------------------------------------------
    # 4. MACD - TREND + MOMENTUM
    # --------------------------------------------------------------------------

    ema12 = (
        data["Close"]
        .ewm(
            span=12,
            adjust=False
        )
        .mean()
    )

    ema26 = (
        data["Close"]
        .ewm(
            span=26,
            adjust=False
        )
        .mean()
    )

    data["MACD"] = (
        ema12 - ema26
    )

    data["MACD_Signal"] = (
        data["MACD"]
        .ewm(
            span=9,
            adjust=False
        )
        .mean()
    )

    # --------------------------------------------------------------------------
    # 5. VOLUME MA20 - VOLUME
    # --------------------------------------------------------------------------

    data["Volume_MA20"] = (
        data["Volume"]
        .rolling(window=20)
        .mean()
    )

    # --------------------------------------------------------------------------
    # 6. TRADING SIGNAL
    # --------------------------------------------------------------------------

    data["Signal"] = "HOLD"

    # BUY:
    # SMA20 cắt lên SMA50
    # RSI < 70

    buy_condition = (
        (data["SMA20"] > data["SMA50"]) &
        (
            data["SMA20"].shift(1)
            <=
            data["SMA50"].shift(1)
        ) &
        (data["RSI14"] < 70)
    )

    # SELL:
    # SMA20 cắt xuống SMA50

    sell_condition = (
        (data["SMA20"] < data["SMA50"]) &
        (
            data["SMA20"].shift(1)
            >=
            data["SMA50"].shift(1)
        )
    )

    data.loc[
        buy_condition,
        "Signal"
    ] = "BUY"

    data.loc[
        sell_condition,
        "Signal"
    ] = "SELL"

    return data


@st.cache_data(show_spinner=False)
def process_all_universe(
    df_all: pd.DataFrame
) -> pd.DataFrame:

    processed_list = []

    for ticker, group in df_all.groupby(
        "Ticker"
    ):

        # Cần ít nhất 50 phiên để tính SMA50
        if len(group) >= 50:

            processed_group = (
                calculate_indicators(
                    group
                )
            )

            processed_list.append(
                processed_group
            )

    if processed_list:

        return pd.concat(
            processed_list,
            ignore_index=True
        )

    return pd.DataFrame()


# ==============================================================================
# TASK 2: MARKET VISUALIZATION PLATFORM
# ==============================================================================

def render_dashboard(
    df_with_signals,
    sidebar
):

    # ==========================================================================
    # SIDEBAR - BỘ LỌC
    # ==========================================================================

    sidebar.markdown(
        "<div class='side-h'>Bộ lọc cổ phiếu</div>",
        unsafe_allow_html=True
    )

    available_exchanges = sorted(
        df_with_signals[
            "Exchange"
        ]
        .unique()
    )

    selected_exchange = sidebar.selectbox(
        "1. Chọn sàn giao dịch",
        available_exchanges
    )

    df_exchange = df_with_signals[
        df_with_signals["Exchange"]
        == selected_exchange
    ]

    available_tickers = sorted(
        df_exchange[
            "Ticker"
        ]
        .unique()
    )

    selected_ticker = sidebar.selectbox(
        "2. Chọn mã cổ phiếu",
        available_tickers
    )

    df_ticker = df_exchange[
        df_exchange["Ticker"]
        == selected_ticker
    ].copy()

    df_ticker.sort_values(
        "Date",
        inplace=True
    )

    df_ticker.reset_index(
        drop=True,
        inplace=True
    )

    min_date = (
        df_ticker["Date"]
        .min()
        .date()
    )

    max_date = (
        df_ticker["Date"]
        .max()
        .date()
    )

    # Mặc định xem 6 tháng gần nhất cho dễ đọc; kéo rộng ra nếu cần
    default_start = max(
        min_date,
        max_date - timedelta(days=180)
    )

    date_range = sidebar.date_input(
        "3. Chọn khoảng thời gian",
        value=[
            default_start,
            max_date
        ],
        min_value=min_date,
        max_value=max_date,
        format="DD/MM/YYYY"
    )

    if isinstance(
        date_range,
        (list, tuple)
    ):

        if len(date_range) == 2:

            start_date = date_range[0]
            end_date = date_range[1]

        elif len(date_range) == 1:

            start_date = date_range[0]
            end_date = date_range[0]

        else:

            start_date = min_date
            end_date = max_date

    else:

        start_date = date_range
        end_date = date_range

    # ==========================================================================
    # FILTER DATA
    # ==========================================================================

    df_display = df_ticker[
        (df_ticker["Date"] >= pd.to_datetime(start_date)) &
        (df_ticker["Date"] <= pd.to_datetime(end_date))
    ].copy()

    if df_display.empty:

        st.warning(
            "Không có dữ liệu "
            "trong khoảng thời gian đã chọn."
        )

        return

    latest_row = df_display.iloc[-1]

    # Giá đóng cửa phiên liền trước (lấy từ toàn bộ lịch sử của mã)
    prev_idx = latest_row.name - 1

    if prev_idx >= 0:

        previous_close = df_ticker.loc[prev_idx, "Close"]

        price_change_pct = (
            (latest_row["Close"] - previous_close)
            / previous_close
            * 100
        )

    else:

        previous_close = np.nan
        price_change_pct = 0

    signal = latest_row.get(
        "Signal",
        "HOLD"
    )

    if price_change_pct > 0:
        chg_cls, arrow = "up", "▲"
    elif price_change_pct < 0:
        chg_cls, arrow = "down", "▼"
    else:
        chg_cls, arrow = "ref", "–"

    # ==========================================================================
    # HERO: MÃ ĐANG XEM + GIÁ + KHUYẾN NGHỊ
    # ==========================================================================

    spark = sparkline_svg(
        df_display["Close"],
        up=df_display["Close"].iloc[-1] >= df_display["Close"].iloc[0]
    )

    ref_text = fmt_num(previous_close)
    ref_color = "#F4CC62"

    render_html(f"""
        <div class="hero">
            <div class="hero-id">
                <div class="hero-ticker">
                    {selected_ticker}
                    <span class="hero-tag">{selected_exchange}</span>
                </div>
                <div class="hero-meta">Phiên gần nhất {latest_row["Date"].strftime("%d/%m/%Y")}, {len(df_display):,} phiên trong khoảng đã chọn</div>
                <div class="board">
                    <div><span>Tham chiếu</span><b style="color:{ref_color}">{ref_text}</b></div>
                    <div><span>Mở cửa</span><b style="color:{board_color(latest_row["Open"], previous_close)}">{latest_row["Open"]:,.2f}</b></div>
                    <div><span>Cao nhất</span><b style="color:{board_color(latest_row["High"], previous_close)}">{latest_row["High"]:,.2f}</b></div>
                    <div><span>Thấp nhất</span><b style="color:{board_color(latest_row["Low"], previous_close)}">{latest_row["Low"]:,.2f}</b></div>
                </div>
            </div>
            <div class="hero-mid">{spark}</div>
            <div class="hero-px">
                <div class="hero-price">{latest_row["Close"]:,.2f}</div>
                <div class="hero-chg {chg_cls}">{arrow} {price_change_pct:+.2f}%</div>
            </div>
            <div class="hero-sig sig-{signal}">
                <div class="hero-sig-l">Khuyến nghị</div>
                <div class="hero-sig-v">{signal}</div>
            </div>
        </div>
    """)

    # ==========================================================================
    # Ô CHỈ SỐ
    # ==========================================================================

    rsi_value = latest_row["RSI14"]

    if pd.isna(rsi_value):
        rsi_note = ""
        rsi_tint, rsi_ink = "#EDEFF6", "#2F3A55"
    elif rsi_value >= 70:
        rsi_note = "Vùng quá mua"
        rsi_tint, rsi_ink = "#FFE2E2", "#8E1E1E"
    elif rsi_value <= 30:
        rsi_note = "Vùng quá bán"
        rsi_tint, rsi_ink = "#D9F4E6", "#06603A"
    else:
        rsi_note = "Trung tính"
        rsi_tint, rsi_ink = "#EDEFF6", "#2F3A55"

    if pd.notna(latest_row["SMA20"]) and pd.notna(latest_row["SMA50"]):

        sma_note = (
            "SMA20 trên SMA50"
            if latest_row["SMA20"] > latest_row["SMA50"]
            else "SMA20 dưới SMA50"
        )

    else:

        sma_note = ""

    def tile(label, value, note="", tint="#FFFFFF", ink=INK, dot=None):

        dot_html = f"<i style='--dot:{dot}'></i>" if dot else ""
        note_html = f"<div class='tile-n'>{note}</div>" if note else ""

        return (
            f"<div class='tile' style='--tint:{tint};--tink:{ink}'>"
            f"<div class='tile-l'>{dot_html}{label}</div>"
            f"<div class='tile-v'>{value}</div>"
            f"{note_html}"
            f"</div>"
        )

    render_html(
        "<div class='tiles'>"
        + tile(
            "Khối lượng",
            f"{int(latest_row['Volume']):,}",
            "Phiên gần nhất",
            tint="#DDF1F2",
            ink="#0B4A52"
        )
        + tile(
            "Cao nhất / Thấp nhất",
            f"{df_display['High'].max():,.2f} / {df_display['Low'].min():,.2f}",
            "Trong khoảng đã chọn",
            tint="#EDE6FF",
            ink="#43287F"
        )
        + tile(
            "SMA20",
            fmt_num(latest_row["SMA20"]),
            tint="#E1EAFF",
            ink="#163A8A",
            dot=SMA20_COLOR
        )
        + tile(
            "SMA50",
            fmt_num(latest_row["SMA50"]),
            sma_note,
            tint="#FFEBD0",
            ink="#7A4300",
            dot=SMA50_COLOR
        )
        + tile(
            "RSI14",
            fmt_num(rsi_value),
            rsi_note,
            tint=rsi_tint,
            ink=rsi_ink
        )
        + "</div>"
    )

    # ==========================================================================
    # CANDLESTICK + VOLUME
    # ==========================================================================

    section_head(
        "Giá và khối lượng",
        "Kéo để di chuyển, lăn chuột để phóng to, bấm đúp để đặt lại. Tam giác là phiên có tín hiệu BUY hoặc SELL."
    )

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[
            0.76,
            0.24
        ]
    )

    fig.add_trace(

        go.Candlestick(
            x=df_display["Date"],
            open=df_display["Open"],
            high=df_display["High"],
            low=df_display["Low"],
            close=df_display["Close"],
            name="Giá",
            increasing_line_color=UP,
            increasing_fillcolor=UP,
            decreasing_line_color=DOWN,
            decreasing_fillcolor=DOWN
        ),

        row=1,
        col=1
    )

    fig.add_trace(

        go.Scatter(
            x=df_display["Date"],
            y=df_display["SMA20"],
            mode="lines",
            name="SMA20",
            line=dict(color=SMA20_COLOR, width=1.8)
        ),

        row=1,
        col=1
    )

    fig.add_trace(

        go.Scatter(
            x=df_display["Date"],
            y=df_display["SMA50"],
            mode="lines",
            name="SMA50",
            line=dict(color=SMA50_COLOR, width=1.8)
        ),

        row=1,
        col=1
    )

    buy_points = df_display[
        df_display["Signal"] == "BUY"
    ]

    sell_points = df_display[
        df_display["Signal"] == "SELL"
    ]

    if not buy_points.empty:

        fig.add_trace(

            go.Scatter(
                x=buy_points["Date"],
                y=buy_points["Low"] * 0.97,
                mode="markers",
                name="BUY",
                marker=dict(
                    symbol="triangle-up",
                    size=13,
                    color=UP,
                    line=dict(color="#FFFFFF", width=1.2)
                )
            ),

            row=1,
            col=1
        )

    if not sell_points.empty:

        fig.add_trace(

            go.Scatter(
                x=sell_points["Date"],
                y=sell_points["High"] * 1.03,
                mode="markers",
                name="SELL",
                marker=dict(
                    symbol="triangle-down",
                    size=13,
                    color=DOWN,
                    line=dict(color="#FFFFFF", width=1.2)
                )
            ),

            row=1,
            col=1
        )

    volume_colors = np.where(
        df_display["Close"] >= df_display["Open"],
        UP,
        DOWN
    )

    fig.add_trace(

        go.Bar(
            x=df_display["Date"],
            y=df_display["Volume"],
            name="Khối lượng",
            marker_color=volume_colors,
            opacity=0.5
        ),

        row=2,
        col=1
    )

    fig.add_trace(

        go.Scatter(
            x=df_display["Date"],
            y=df_display["Volume_MA20"],
            mode="lines",
            name="KL trung bình 20 phiên",
            line=dict(color=INK, width=1.2, dash="dot")
        ),

        row=2,
        col=1
    )

    style_fig(fig, 740, top_margin=52)

    fig.update_yaxes(
        tickformat=",.1f",
        row=1,
        col=1
    )

    fig.update_yaxes(
        tickformat=".2s",
        row=2,
        col=1
    )

    # Nút chọn nhanh 1T / 3T / 6T / 1N / Tất cả (T = tháng, N = năm)
    fig.update_xaxes(
        rangeselector=dict(
            buttons=[
                dict(count=1, label="1T", step="month", stepmode="backward"),
                dict(count=3, label="3T", step="month", stepmode="backward"),
                dict(count=6, label="6T", step="month", stepmode="backward"),
                dict(count=1, label="1N", step="year", stepmode="backward"),
                dict(step="all", label="Tất cả")
            ],
            x=1,
            xanchor="right",
            y=1.0,
            yanchor="bottom",
            bgcolor="#EEF2F5",
            activecolor="#BFE0E8",
            bordercolor=LINE,
            borderwidth=1,
            font=dict(size=12, color=INK, family=FONT)
        ),
        row=1,
        col=1
    )

    # Thanh trượt thời gian ở đáy: kéo hai đầu để thu phóng, biểu đồ giá tự co giãn theo
    fig.update_xaxes(
        rangeslider=dict(
            visible=True,
            thickness=0.07,
            bgcolor="#F3F6F8",
            bordercolor=LINE,
            borderwidth=1
        ),
        row=2,
        col=1
    )

    show_plot(fig)

    # ==========================================================================
    # MACD + RSI (cạnh nhau)
    # ==========================================================================

    col_macd, col_rsi = st.columns(2)

    with col_macd:

        section_head(
            "MACD",
            "Cột xanh: MACD trên đường tín hiệu."
        )

        macd_hist = (
            df_display["MACD"]
            - df_display["MACD_Signal"]
        )

        macd_fig = go.Figure()

        macd_fig.add_trace(
            go.Bar(
                x=df_display["Date"],
                y=macd_hist,
                name="Histogram",
                marker_color=np.where(
                    macd_hist >= 0,
                    UP,
                    DOWN
                ),
                opacity=0.45
            )
        )

        macd_fig.add_trace(
            go.Scatter(
                x=df_display["Date"],
                y=df_display["MACD"],
                mode="lines",
                name="MACD",
                line=dict(color=SMA20_COLOR, width=1.8)
            )
        )

        macd_fig.add_trace(
            go.Scatter(
                x=df_display["Date"],
                y=df_display["MACD_Signal"],
                mode="lines",
                name="Signal",
                line=dict(color=SMA50_COLOR, width=1.8)
            )
        )

        style_fig(macd_fig, 340)

        macd_fig.update_xaxes(nticks=5)

        show_plot(macd_fig)

    with col_rsi:

        section_head(
            "RSI14",
            "Trên 70 là quá mua, dưới 30 là quá bán."
        )

        rsi_fig = go.Figure()

        rsi_fig.add_hrect(
            y0=30,
            y1=70,
            fillcolor="rgba(11, 60, 73, 0.05)",
            line_width=0
        )

        rsi_fig.add_trace(
            go.Scatter(
                x=df_display["Date"],
                y=df_display["RSI14"],
                mode="lines",
                name="RSI14",
                line=dict(color=BRAND, width=2)
            )
        )

        rsi_fig.add_hline(
            y=70,
            line_dash="dash",
            line_color=DOWN,
            line_width=1
        )

        rsi_fig.add_hline(
            y=30,
            line_dash="dash",
            line_color=UP,
            line_width=1
        )

        style_fig(rsi_fig, 340)

        rsi_fig.update_xaxes(nticks=5)

        rsi_fig.update_yaxes(
            range=[0, 100],
            tickvals=[0, 30, 50, 70, 100]
        )

        show_plot(rsi_fig)

    # ==========================================================================
    # STOCK SCREENER
    # ==========================================================================

    # LƯU Ý: dùng .tail(1) thay vì .last() sau groupby. groupby().last() lấy
    # giá trị KHÔNG-null cuối cùng của TỪNG CỘT một cách độc lập — nếu 1 cột
    # (vd RSI14) bị NaN đúng ở dòng mới nhất, nó sẽ lấy nhầm giá trị từ một
    # ngày cũ hơn cho riêng cột đó, làm sai lệch cả dòng. .tail(1) đảm bảo
    # toàn bộ các cột trong 1 dòng luôn đến từ đúng cùng một ngày.
    df_screener = (
        df_with_signals
        .sort_values("Date")
        .groupby("Ticker", as_index=False)
        .tail(1)
        .reset_index(drop=True)
    )

    screener_columns = [
        "Ticker",
        "Exchange",
        "Close",
        "RSI14",
        "MACD",
        "Signal",
        "Date"
    ]

    df_screener_display = (
        df_screener[
            screener_columns
        ]
        .rename(
            columns={
                "Date": "Signal Date"
            }
        )
    )

    signal_counts = (
        df_screener_display[
            "Signal"
        ]
        .value_counts()
    )

    # --------------------------------------------------------------------------
    # Tổng hợp tín hiệu
    # --------------------------------------------------------------------------

    section_head(
        "Tổng hợp tín hiệu",
        "Tín hiệu của phiên mới nhất, trên toàn bộ mã đủ dữ liệu ở cả 3 sàn."
    )

    total_codes = max(len(df_screener_display), 1)

    def sig_tile(label, count, tint, ink, bar):

        share = count / total_codes * 100

        return (
            f"<div class='sgt' style='--tint:{tint};--tink:{ink};--bar:{bar}'>"
            f"<div class='sgt-n'>{count:,}</div>"
            f"<div class='sgt-l'>{label}</div>"
            f"<div class='sgt-b'><i style='width:{share:.1f}%'></i></div>"
            f"<div class='sgt-p'>{share:.1f}% số mã</div>"
            f"</div>"
        )

    render_html(
        "<div class='sigtiles'>"
        + sig_tile("BUY", int(signal_counts.get("BUY", 0)), "#D9F4E6", "#06603A", UP)
        + sig_tile("SELL", int(signal_counts.get("SELL", 0)), "#FFE2E2", "#8E1E1E", DOWN)
        + sig_tile("HOLD", int(signal_counts.get("HOLD", 0)), "#FFF0CC", "#6B4A00", REF)
        + sig_tile("Tổng số mã", len(df_screener_display), "#E4E9EE", "#27323D", "#5F6B76")
        + "</div>"
    )

    # --------------------------------------------------------------------------
    # Bảng Stock Screener
    # --------------------------------------------------------------------------

    section_head(
        "Stock Screener",
        "Mã có tín hiệu BUY và SELL được xếp lên đầu."
    )

    signal_filter = st.radio(
        "Lọc theo tín hiệu",
        ["Tất cả", "BUY", "SELL", "HOLD"],
        horizontal=True,
        label_visibility="collapsed"
    )

    signal_order = {
        "BUY": 0,
        "SELL": 1,
        "HOLD": 2
    }

    df_table = df_screener_display.copy()

    if signal_filter != "Tất cả":

        df_table = df_table[
            df_table["Signal"] == signal_filter
        ]

    df_table = (
        df_table
        .assign(_order=df_table["Signal"].map(signal_order))
        .sort_values(["_order", "Ticker"])
        .drop(columns="_order")
        .reset_index(drop=True)
        .rename(
            columns={
                "Ticker": "Mã",
                "Exchange": "Sàn",
                "Close": "Giá đóng cửa",
                "Signal": "Tín hiệu",
                "Signal Date": "Ngày"
            }
        )
    )

    styled_table = df_table.style.format(
        {
            "Giá đóng cửa": "{:,.2f}",
            "RSI14": "{:,.2f}",
            "MACD": "{:,.4f}",
            "Ngày": lambda d: d.strftime("%d/%m/%Y")
        },
        na_rep="-"
    )

    styled_table = style_map(
        styled_table,
        color_signal,
        ["Tín hiệu"]
    )

    styled_table = style_map(
        styled_table,
        color_rsi,
        ["RSI14"]
    )

    table_height = min(
        460,
        36 * (len(df_table) + 1) + 6
    )

    show_df(
        styled_table,
        height=table_height
    )

    st.caption(
        f"Đang hiển thị {len(df_table):,} mã."
    )


# ==============================================================================
# TASK 4: FULL SYSTEM INTEGRATION
# ==============================================================================

def main():

    inject_css()

    # Hai vùng trong sidebar: bộ lọc nằm trên, nút cập nhật và nguồn dữ liệu nằm dưới
    sidebar_top = st.sidebar.container()
    sidebar_bottom = st.sidebar.container()

    render_html(
        """
        <div class="brand">
            <svg width="40" height="40" viewBox="0 0 34 34" aria-hidden="true">
                <rect width="34" height="34" rx="10" fill="#0B3C49"/>
                <g stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round">
                    <line x1="10" y1="8" x2="10" y2="26"/>
                    <line x1="17" y1="6" x2="17" y2="24"/>
                    <line x1="24" y1="9" x2="24" y2="27"/>
                </g>
                <rect x="8" y="13" width="4" height="8" rx="1" fill="#FF8A8A"/>
                <rect x="15" y="10" width="4" height="9" rx="1" fill="#62E3A6"/>
                <rect x="22" y="12" width="4" height="10" rx="1" fill="#62E3A6"/>
            </svg>
            <div>
                <div class="brand-name">Sàng lọc cổ phiếu</div>
                <div class="brand-sub">HOSE, HNX, UPCOM</div>
            </div>
        </div>
        """,
        target=sidebar_top
    )

    # --------------------------------------------------------------------------
    # Nút cập nhật dữ liệu
    # --------------------------------------------------------------------------

    sidebar_bottom.markdown("---")

    if sidebar_bottom.button(
        "Cập nhật dữ liệu"
    ):

        st.cache_data.clear()
        st.rerun()

    # --------------------------------------------------------------------------
    # Hiển thị nguồn dữ liệu
    # --------------------------------------------------------------------------

    render_html(
        f"<div class='side-src'>Nguồn dữ liệu: "
        f"<a href='{CAFEF_SOURCE_URL}' target='_blank'>CafeF</a></div>",
        target=sidebar_bottom
    )

    # --------------------------------------------------------------------------
    # Tiêu đề trang
    # --------------------------------------------------------------------------

    render_html(
        """
        <div class="page-head">
            <h1>Hệ thống Phân tích &amp; Sàng lọc Cổ phiếu Tự động</h1>
            <p>Nguồn dữ liệu: CafeF | HOSE - HNX - UPCOM</p>
        </div>
        """
    )

    # --------------------------------------------------------------------------
    # DATA PIPELINE
    # --------------------------------------------------------------------------

    with st.spinner(
        "Đang quét và xử lý dữ liệu CafeF..."
    ):

        df_raw = load_data()

    # --------------------------------------------------------------------------
    # TECHNICAL ANALYSIS
    # --------------------------------------------------------------------------

    if not df_raw.empty:

        with st.spinner(
            "Đang tính toán Technical Indicators "
            "và tạo tín hiệu..."
        ):

            df_final = process_all_universe(
                df_raw
            )

        # ----------------------------------------------------------------------
        # DASHBOARD
        # ----------------------------------------------------------------------

        if not df_final.empty:

            render_dashboard(
                df_final,
                sidebar_top
            )

        else:

            st.error(
                "Không có cổ phiếu nào "
                "đủ tối thiểu 50 phiên dữ liệu."
            )

    else:

        st.error(
            "Không tìm thấy dữ liệu CafeF."
        )

        st.info(
            "Hãy đặt file CSV hoặc ZIP dữ liệu "
            "CafeF vào thư mục 'data'. "
            "Hệ thống sẽ tự động giải nén, đọc "
            "và xử lý dữ liệu."
        )


# ==============================================================================
# CHẠY CHƯƠNG TRÌNH
# ==============================================================================

if __name__ == "__main__":
    main()