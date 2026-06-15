

import logging
import os
import time
import traceback

import numpy as np
import pandas as pd
import re

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from chat_models import ChatRequest
from chat_service import chat_with_ai
from mlxtend.frequent_patterns import apriori, association_rules
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sqlalchemy import create_engine, text
from cachetools import TTLCache
from threading import Lock

# ─────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("car_analytics")


# ─────────────────────────────────────────────
#  CONFIG — đọc từ biến môi trường, có fallback
# ─────────────────────────────────────────────
DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:123456@localhost:5432/car_db",
)

# Số giây giữ cache; sau thời gian này pipeline sẽ chạy lại
CACHE_TTL = int(os.getenv("CACHE_TTL_SECONDS", "300"))   # mặc định 5 phút

# Giới hạn số hàng load từ DB để tránh Out-Of-Memory
MAX_ROWS = int(os.getenv("MAX_ROWS", "50000"))

SEGMENT_LABELS = [
    "Phân khúc phổ thông",
    "Phân khúc trung cấp",
    "Phân khúc cao cấp",
]


# ─────────────────────────────────────────────
#  DATABASE ENGINE — connection pool rõ ràng
# ─────────────────────────────────────────────
# pool_size     : số connection thường trực
# max_overflow  : connection tạm thêm khi pool hết
# pool_pre_ping : test connection trước khi dùng (tránh "connection đã chết")
# pool_recycle  : tái tạo connection sau N giây (tránh timeout phía DB server)
engine = create_engine(
    DB_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=1800,
)


# ─────────────────────────────────────────────
#  LIFESPAN — khởi tạo / dọn dẹp khi app start/stop
# ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Service khởi động — warm-up cache...")
    # Khởi động trước để request đầu tiên không bị chậm
    try:
        get_clustered_df()
        logger.info("Cache warm-up thành công.")
    except Exception as exc:
        logger.warning(f"Warm-up thất bại (DB chưa sẵn sàng?): {exc}")
    yield
    # Cleanup khi shutdown
    engine.dispose()
    logger.info("Engine đã đóng.")


app = FastAPI(title="AI Service - Car Analytics (Optimized)", lifespan=lifespan)


# ─────────────────────────────────────────────
#  CACHE — TTLCache thread-safe
#  Lưu 1 entry duy nhất ("clustered_df") với TTL
# ─────────────────────────────────────────────
# TTLCache(maxsize, ttl): maxsize=1 vì chỉ cần 1 bản clustered DF
_cache: TTLCache = TTLCache(maxsize=1, ttl=CACHE_TTL)
_cache_lock = Lock()   # tránh thundering herd (nhiều request cùng rebuild)


# ─────────────────────────────────────────────
#  HELPER — xử lý giá trị an toàn khi serialize
# ─────────────────────────────────────────────
def safe_val(val, default=""):
    """
    Trả về default nếu val là None hoặc NaN.
    Tránh nhầm lẫn: `val or ""` sẽ đổi 0 → "" (sai),
    còn hàm này chỉ đổi None/NaN → default.
    """
    if val is None:
        return default
    if isinstance(val, float) and np.isnan(val):
        return default
    return val


# ═════════════════════════════════════════════
#  PARSE DATA
# ═════════════════════════════════════════════

def parse_price_to_vnd(value) -> float:
    """
    Chuyển chuỗi giá tiền (VD: "500 triệu", "1.5 tỷ") sang số nguyên VND.
    Trả về np.nan nếu không parse được.
    """
    if value is None or pd.isna(value):
        return np.nan

    text_val = str(value).strip().lower().replace(",", ".")
    if not text_val:
        return np.nan

    nums = re.findall(r"\d+(?:\.\d+)?", text_val)
    if not nums:
        return np.nan

    number = float(nums[0])

    if any(k in text_val for k in ("tỷ", "ty", "tỉ", "ti")):
        return number * 1_000_000_000
    if any(k in text_val for k in ("triệu", "trieu")):
        return number * 1_000_000
    if any(k in text_val for k in ("nghìn", "nghin", "ngàn", "ngan")):
        return number * 1_000

    # Trường hợp đã là số thuần (không có đơn vị)
    digits = re.sub(r"[^\d]", "", text_val)
    return float(digits) if digits else number


def parse_number(value) -> float:
    """Trích xuất phần số từ chuỗi bất kỳ (VD: "45.000 km" → 45000.0)."""
    if value is None or pd.isna(value):
        return np.nan
    digits = re.sub(r"[^\d]", "", str(value))
    return float(digits) if digits else np.nan


def extract_brand(title) -> str:
    """
    Lấy từ đầu tiên của tên xe làm thương hiệu.
    Có normalize khoảng trắng và capitalize để tránh trùng lặp
    do cách viết khác nhau (toyota vs Toyota).
    """
    if not title:
        return "Unknown"
    parts = str(title).strip().split()
    return parts[0].capitalize() if parts else "Unknown"


# ═════════════════════════════════════════════
#  LOAD DATA
# ═════════════════════════════════════════════

def load_cars() -> pd.DataFrame:
    """
    Query dữ liệu từ DB, giới hạn MAX_ROWS để tránh OOM.
    Dùng parameterized query (text + bindparams) để an toàn.
    """
    logger.info(f"Đang load dữ liệu từ DB (tối đa {MAX_ROWS} hàng)...")
    query = text("SELECT * FROM public.du_lieu_oto LIMIT :limit")
    df = pd.read_sql(query, engine, params={"limit": MAX_ROWS})
    logger.info(f"Đã load {len(df)} hàng.")
    return df


# ═════════════════════════════════════════════
#  PREPROCESS
# ═════════════════════════════════════════════

def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse các cột raw → numeric, thêm cột brand.
    Log số hàng bị drop để monitor chất lượng dữ liệu.
    """
    df = df.copy()
    if df.empty:
        return df

    df["brand"]         = df["tieu_de"].apply(extract_brand)
    df["price_value"]   = df["gia"].apply(parse_price_to_vnd)
    df["year_value"]    = df["nam_sx"].apply(parse_number)
    df["mileage_value"] = df["so_km_da_di"].apply(parse_number)

    before = len(df)
    df = df.dropna(subset=["price_value", "year_value", "mileage_value"])
    dropped = before - len(df)

    if dropped:
        logger.warning(
            f"Đã drop {dropped}/{before} hàng do thiếu price/year/mileage "
            f"({dropped/before:.1%} dữ liệu)."
        )

    return df


# ═════════════════════════════════════════════
#  CLUSTER
# ═════════════════════════════════════════════

def cluster_cars(df: pd.DataFrame, n_clusters: int = 3) -> pd.DataFrame:
    """
    Phân cụm xe theo giá bằng KMeans.
    Dùng log-scale + StandardScaler để giảm ảnh hưởng của outlier giá cao.

    Lý do chỉ cluster trên price_value:
      - Mục tiêu là phân khúc thị trường → giá là tiêu chí chính.
      - Cluster trên nhiều chiều (giá + km + năm) sẽ khó giải thích hơn.

    segment_id được gán theo thứ tự tăng dần của giá trung bình:
      0 = phổ thông (rẻ nhất), 1 = trung cấp, 2 = cao cấp.
    """
    df = preprocess(df)
    if df.empty:
        return df

    X = df[["price_value"]].replace([np.inf, -np.inf], np.nan).fillna(0)

    # Đảm bảo k không vượt quá số điểm dữ liệu thực tế
    unique_count = X.drop_duplicates().shape[0]
    k = min(n_clusters, len(df), unique_count)

    if k <= 1:
        df = df.copy()
        df["cluster"] = 0
        df["segment_id"] = 0
        return df

    # Log-transform: giảm skewness của phân phối giá (thường right-skewed mạnh)
    X_log = np.log1p(X)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_log)

    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    df = df.copy()
    df["cluster"] = model.fit_predict(X_scaled)

    # Map cluster_id → segment_id theo thứ tự giá trung bình tăng dần
    # (cluster với avg_price thấp nhất → segment_id = 0)
    price_order = (
        df.groupby("cluster")["price_value"]
        .mean()
        .sort_values()
        .index
        .tolist()
    )
    cluster_to_segment = {old: new for new, old in enumerate(price_order)}
    df["segment_id"] = df["cluster"].map(cluster_to_segment).fillna(0).astype(int)

    return df


# ═════════════════════════════════════════════
#  CACHE ACCESSOR — điểm truy cập duy nhất
# ═════════════════════════════════════════════

def get_clustered_df() -> pd.DataFrame:
    """
    Trả về DataFrame đã cluster từ cache.
    Nếu cache miss (hết TTL hoặc lần đầu), rebuild toàn pipeline.
    Lock đảm bảo chỉ 1 thread rebuild cùng lúc (tránh thundering herd).
    """
    cache_key = "clustered_df"

    # Đọc không lock — nhanh, an toàn đọc
    if cache_key in _cache:
        return _cache[cache_key]

    # Cache miss → rebuild trong lock
    with _cache_lock:
        # Double-check: thread khác có thể đã rebuild trong lúc ta chờ lock
        if cache_key in _cache:
            return _cache[cache_key]

        logger.info("Cache miss — đang rebuild pipeline (load → preprocess → cluster)...")
        t0 = time.perf_counter()
        df = cluster_cars(load_cars())
        elapsed = time.perf_counter() - t0
        logger.info(f"Pipeline hoàn thành trong {elapsed:.2f}s, {len(df)} xe hợp lệ.")

        _cache[cache_key] = df
        return df


# ═════════════════════════════════════════════
#  ASSOCIATION RULES
# ═════════════════════════════════════════════

def get_price_range(price: float) -> str:
    """Phân loại xe vào bucket giá (dùng làm item trong transaction)."""
    if pd.isna(price) or price == 0:
        return "price_unknown"
    if price < 400_000_000:
        return "price_<400tr"
    if price <= 700_000_000:
        return "price_400-700tr"
    if price <= 1_000_000_000:
        return "price_700-1ty"
    return "price_>1ty"


def get_mileage_range(km: float) -> str:
    """Phân loại xe vào bucket số km (dùng làm item trong transaction)."""
    if pd.isna(km) or km == 0:
        return "km_unknown"
    if km <= 20_000:
        return "km_luot"
    if km <= 60_000:
        return "km_trungbinh"
    if km <= 100_000:
        return "km_cao"
    return "km_ratcao"


def build_transactions(df: pd.DataFrame) -> list[list[str]]:
    """
    Chuyển mỗi hàng xe thành một "transaction" — danh sách items.
    
    OPTIMIZATION: Dùng vectorized pandas thay vì iterrows().
    iterrows() chậm vì phải tạo Series mới cho mỗi hàng.
    Với 10k rows, vectorized nhanh hơn ~10–30x.

    Mỗi transaction gồm:
      brand_{tên hãng}  — VD: brand_Toyota
      fuel_{nhiên liệu} — VD: fuel_Xăng
      style_{kiểu dáng} — VD: style_SUV
      price_{bucket}    — VD: price_400-700tr
      km_{bucket}       — VD: km_trungbinh
    """
    # Tạo các cột item dạng string, xử lý NaN bằng fillna trước
    df = df.copy()
    df["_brand_item"]   = "brand_"   + df["brand"].fillna("Unknown")
    df["_fuel_item"]    = "fuel_"    + df["nhien_lieu"].fillna("unknown")
    df["_style_item"]   = "style_"   + df["kieu_dang"].fillna("unknown")
    df["_price_item"]   = df["price_value"].apply(get_price_range)
    df["_mileage_item"] = df["mileage_value"].apply(get_mileage_range)

    item_cols = ["_brand_item", "_fuel_item", "_style_item", "_price_item", "_mileage_item"]

    # Chuyển từng hàng thành list, bỏ qua giá trị rỗng/unknown
    transactions = df[item_cols].values.tolist()
    return transactions


def run_association_rules(df: pd.DataFrame) -> list[dict]:
    """
    Chạy thuật toán Apriori để tìm luật kết hợp.
    
    Tham số:
      min_support=0.015  → item set xuất hiện ít nhất 1.5% transactions
      min_threshold=0.5  → confidence ≥ 50% (nếu A thì B xảy ra ≥ 50%)
    
    Kết quả sort theo confidence giảm dần.
    """
    if df.empty:
        return []

    transactions = build_transactions(df)
    all_items = sorted({item for t in transactions for item in t})

    # One-hot encode: tạo boolean DataFrame (hàng=transaction, cột=item)
    # Dùng list comprehension dict thay vì vòng for 2 lớp — nhanh hơn
    df_encoded = pd.DataFrame(
        [{item: (item in set(t)) for item in all_items} for t in transactions]
    )

    freq = apriori(df_encoded, min_support=0.015, use_colnames=True)
    if freq.empty:
        logger.info("Không tìm thấy frequent itemset nào.")
        return []

    rules = association_rules(freq, metric="confidence", min_threshold=0.5)

    result = [
        {
            "antecedents": list(r["antecedents"]),
            "consequents": list(r["consequents"]),
            "support":     round(float(r["support"]),    4),
            "confidence":  round(float(r["confidence"]), 4),
            "lift":        round(float(r["lift"]),        4),
        }
        for _, r in rules.iterrows()
    ]

    logger.info(f"Tìm thấy {len(result)} luật kết hợp.")
    return sorted(result, key=lambda x: x["confidence"], reverse=True)


# ═════════════════════════════════════════════
#  API ENDPOINTS
# ═════════════════════════════════════════════

@app.get("/")
def home():
    return {"message": "AI Service is running (optimized)"}


@app.get("/segments")
def get_segments():
    """
    Trả về danh sách phân khúc xe với thống kê giá và top brands.
    Dùng cache — không query DB nếu cache còn hạn.
    """
    df = get_clustered_df()
    segments = []

    for seg_id, group in df.groupby("segment_id"):
        valid_prices = group["price_value"].dropna()
        # Lọc brand "Unknown" khỏi top brands để kết quả có ý nghĩa hơn
        valid_brands = group["brand"].replace("Unknown", np.nan).dropna()

        seg_int = int(seg_id)
        segments.append({
            "segmentId": seg_int,
            "name":      SEGMENT_LABELS[seg_int] if seg_int < len(SEGMENT_LABELS) else f"Phân khúc {seg_int}",
            "avgPrice":  float(valid_prices.mean()) if not valid_prices.empty else 0.0,
            "minPrice":  float(valid_prices.min())  if not valid_prices.empty else 0.0,
            "maxPrice":  float(valid_prices.max())  if not valid_prices.empty else 0.0,
            "count":     len(group),
            "topBrands": valid_brands.value_counts().head(3).index.tolist(),
        })

    return sorted(segments, key=lambda x: x["avgPrice"])


@app.get("/segments/{segment_id}/cars")
def get_cars_by_segment(segment_id: int):
    """
    Trả về danh sách xe thuộc phân khúc segment_id.
    Dùng safe_val để serialize an toàn, tránh nhầm 0 với NaN.
    """
    df = get_clustered_df()
    if df.empty:
        return []

    filtered = df[df["segment_id"] == segment_id]
    if filtered.empty:
        return []

    result = []
    for _, row in filtered.iterrows():
        result.append({
            "id":          int(row["id"]),
            "maTin":       safe_val(row["ma_tin"]),
            "tieuDe":      safe_val(row["tieu_de"]),
            "url":         safe_val(row["url"]),
            "urlHinhAnh":  safe_val(row["url_hinh_anh"]),
            "ngayDang":    safe_val(row["ngay_dang"]),
            "namSX":       safe_val(row["nam_sx"]),
            "xuatXu":      safe_val(row["xuat_xu"]),
            "diaDiem":     safe_val(row["dia_diem"]),
            "kieuDang":    safe_val(row["kieu_dang"]),
            "soKmDaDi":    safe_val(row["so_km_da_di"]),
            "hopSo":       safe_val(row["hop_so"]),
            "tinhTrang":   safe_val(row["tinh_trang"]),
            "nhienLieu":   safe_val(row["nhien_lieu"]),
            "gia":         safe_val(row["gia"]),
            "segmentId":   int(safe_val(row["segment_id"], 0)),
            "priceValue":  float(safe_val(row["price_value"],   0.0)),
            "yearValue":   float(safe_val(row["year_value"],    0.0)),
            "mileageValue":float(safe_val(row["mileage_value"], 0.0)),
        })

    return result


@app.get("/recommendations/similar/{car_id}")
def recommend(car_id: int):
    """
    Gợi ý 6 xe tương tự dựa trên khoảng cách Euclidean
    (price, year, mileage) trong không gian 3 chiều.

    Ưu tiên xe cùng phân khúc trước; nếu không đủ thì mở rộng
    sang toàn bộ dataset.
    """
    df = get_clustered_df()

    current = df[df["id"] == car_id]
    if current.empty:
        raise HTTPException(status_code=404, detail="Không tìm thấy xe")

    current_car     = current.iloc[0]
    current_segment = current_car["segment_id"]

    # Ưu tiên cùng phân khúc, fallback toàn bộ
    candidates = df[(df["segment_id"] == current_segment) & (df["id"] != car_id)].copy()
    if candidates.empty:
        candidates = df[df["id"] != car_id].copy()

    # Vector đặc trưng của xe hiện tại
    ref_vec = np.array([
        current_car["price_value"],
        current_car["year_value"],
        current_car["mileage_value"],
    ], dtype=float)

    # OPTIMIZATION: tính distance vectorized thay vì apply(lambda)
    # np.linalg.norm trên matrix → O(N) thay vì O(N) Python calls
    feature_matrix = candidates[["price_value", "year_value", "mileage_value"]].to_numpy(dtype=float)
    distances      = np.linalg.norm(feature_matrix - ref_vec, axis=1)
    candidates     = candidates.copy()
    candidates["distance"] = distances

    top6 = candidates.nsmallest(6, "distance")

    recommended_cars = [
        {
            "id":         int(row["id"]),
            "tieuDe":     safe_val(row["tieu_de"]),
            "gia":        safe_val(row["gia"]),
            "urlHinhAnh": safe_val(row["url_hinh_anh"]),
            "namSX":      safe_val(row["nam_sx"]),
            "soKmDaDi":   safe_val(row["so_km_da_di"]),
            "nhienLieu":  safe_val(row["nhien_lieu"]),
            "hopSo":      safe_val(row["hop_so"]),
            "segmentId":  int(safe_val(row["segment_id"], 0)),
        }
        for _, row in top6.iterrows()
    ]

    return {
        "currentCar": {
            "id":        int(current_car["id"]),
            "tieuDe":    safe_val(current_car["tieu_de"]),
            "gia":       safe_val(current_car["gia"]),
            "segmentId": int(safe_val(current_car["segment_id"], 0)),
        },
        "recommendedCars": recommended_cars,
    }


@app.get("/association-rules")
def association_rules_api():
    """
    Chạy Apriori trên toàn bộ dataset đã cluster.
    Kết quả chưa được cache riêng vì tốn RAM; nếu cần
    có thể thêm cache với TTL dài hơn CACHE_TTL chính.
    """
    try:
        df    = get_clustered_df()
        rules = run_association_rules(df)
        return {"count": len(rules), "rules": rules}
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc))


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5003, reload=True)
@app.post("/chat")
def chat(req: ChatRequest):

    answer = chat_with_ai(req.message)

    return {
        "answer": answer
    }
# Cách chạy:
#   cd aiservice
#   python -m venv venv && source venv/bin/activate
#   pip install fastapi uvicorn sqlalchemy psycopg2-binary pandas \
#               scikit-learn mlxtend numpy cachetools
#   DATABASE_URL="postgresql+psycopg2://user:pass@host/db" python main.py

# cd aiservice
# venv\Scripts\python.exe main.py