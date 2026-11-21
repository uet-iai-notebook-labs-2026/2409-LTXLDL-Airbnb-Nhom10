"""Bước viz: sinh hình tự động vào figures/ theo 3 góc nhìn của đề.

Không gian:  01_ban_do_vung.png, 02_kpi_theo_vung.png, 03_dang_ky_theo_vung.png
Thời gian:   04_kpi3_theo_moc.png
LLM:         05_llm_khia_canh.png, 06_kpi7_theo_vung.png, 07_llm_vs_baseline.png (tập chỉnh),
             08_tap_cham_dung_theo_lop.png (tập chấm)

Đầu vào: data/processed/kpi_all.csv (kpi.py), data/processed/qa/listings.csv.gz (qa.py),
         data/processed/llm_cache.jsonl (llm.py), reports/llm_eval.csv và reports/llm_confusion_cham.csv (evaluate.py).
Thiếu tệp nào thì bỏ qua hình đó và in thông báo, không dừng pipeline.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # vẽ không cần màn hình, chạy được trên máy chấm
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pandas as pd

# Bảng màu tham chiếu (đã kiểm tra phân biệt được với người mù màu) — dùng theo thứ tự cố định
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"
XAM, XAM_NHAT, CHU, CHU_PHU = "#8a8985", "#d9d8d4", "#0b0b0b", "#52514e"

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.edgecolor": XAM_NHAT, "axes.labelcolor": CHU_PHU, "xtick.color": CHU_PHU,
    "ytick.color": CHU_PHU, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": XAM_NHAT, "grid.linewidth": 0.6, "figure.dpi": 150,
})


def luu(fig, path):
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  {path}")


def doc_kpi(path):
    k = pd.read_csv(path)
    if "area" not in k.columns and "analysis_area" in k.columns:
        k = k.rename(columns={"analysis_area": "area"})
    return k


def chu_thich_nguon(fig, text):
    fig.text(0.01, -0.02, text, fontsize=8, color=CHU_PHU, ha="left", va="top")


# ---------- 1. Không gian ----------
def ban_do_vung(lst, areas, out):
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(lst["longitude"], lst["latitude"], s=6, color=C1, alpha=0.55, linewidths=0)
    for ten, (x0, y0, x1, y1) in areas.items():
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, edgecolor=CHU_PHU, linewidth=1))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, ten, ha="center", va="center", fontsize=11,
                fontweight="bold", color=CHU, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
    ax.set_xlabel("Kinh độ"); ax.set_ylabel("Vĩ độ"); ax.set_aspect(1.32)
    ax.set_title("1.000 listing mẫu nằm trong 8 vùng phân tích (mốc cuối)", loc="left")
    chu_thich_nguon(fig, "Nguồn: Inside Airbnb (CC BY 4.0); vùng theo sheet «Vùng» của giảng viên.")
    luu(fig, out)


def kpi_theo_vung(k, snap, out):
    ds = [("KPI1_ty_le_ngan_han", "KPI 1 · Nguyên căn < 30 đêm (%)"),
          ("KPI3_ngay_kin_90t", "KPI 3 · Ngày đã kín trong 90 ngày (%)"),
          ("KPI4_co_review_12t", "KPI 4 · Có review trong 12 tháng (%)"),
          ("KPI5_chu_co_>=2_listing", "KPI 5 · Thuộc chủ có ≥ 2 listing (%)"),
          ("KPI6_gia_trung_vi", "KPI 6 · Giá trung vị một đêm (USD)")]
    ds = [d for d in ds if d[0] in set(k["kpi"])]
    fig, axes = plt.subplots(1, len(ds), figsize=(3.1 * len(ds), 4.2), sharey=True)
    for ax, (ma, ten) in zip(axes, ds):
        d = k[(k.kpi == ma) & (k.snapshot == snap) & (k.area != "ALL")].sort_values("area", ascending=False)
        tong = k[(k.kpi == ma) & (k.snapshot == snap) & (k.area == "ALL")]["value"]
        ax.barh(d["area"], d["value"], color=C1, height=0.62)
        if len(tong):
            ax.axvline(tong.iloc[0], color=CHU_PHU, linestyle="--", linewidth=1)
        for y, v in zip(d["area"], d["value"]):
            ax.text(v, y, f" {v:.0f}" if "USD" in ten else f" {v:.1f}", va="center", fontsize=8, color=CHU)
        ax.set_title(ten, loc="left", fontsize=9.5); ax.grid(axis="y", visible=False)
        ax.set_xlim(0, d["value"].max() * 1.25)
    fig.suptitle(f"Các KPI theo 8 vùng, mốc {snap} (nét đứt = giá trị của cả mẫu)", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    luu(fig, out)


def dang_ky_theo_vung(k, snap, out):
    nhom = [("KPI2_da_dang_ky", "Có số đăng ký OSE", C1), ("KPI2_mien_tru", "Ghi Exempt (miễn)", C2),
            ("KPI2_khong_co", "Trống", C3)]
    nhom = [n for n in nhom if n[0] in set(k["kpi"])]
    if not nhom:
        print("  [bỏ qua] 03: không thấy KPI 2 trong kpi_all.csv"); return
    d = k[(k.snapshot == snap) & (k.kpi.isin([n[0] for n in nhom]))].pivot(index="area", columns="kpi", values="value")
    nvals = k[(k.snapshot == snap) & (k.kpi == nhom[0][0])].set_index("area")["n"]
    order = [a for a in sorted(d.index) if a != "ALL"] + ["ALL"]
    d = d.reindex(order[::-1]).fillna(0)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    left = pd.Series(0.0, index=d.index)
    for ma, ten, mau in nhom:
        ax.barh([f"{a} (n={int(nvals.get(a, 0))})" for a in d.index], d[ma], left=left, color=mau,
                edgecolor="white", linewidth=2, height=0.66, label=ten)
        left += d[ma]
    ax.set_xlim(0, 100); ax.set_xlabel("% listing cho thuê < 30 đêm")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False)
    ax.set_title(f"Listing ngắn hạn: đã đăng ký OSE hay thuộc diện miễn, mốc {snap}", loc="left")
    ax.grid(axis="y", visible=False)
    luu(fig, out)


# ---------- 2. Thời gian ----------
def kpi3_theo_moc(k, out):
    d = k[k.kpi == "KPI3_ngay_kin_90t"].copy()
    if d.empty:
        print("  [bỏ qua] 04: không thấy KPI 3"); return
    snaps = sorted(d.snapshot.unique())
    tong = d[d.area == "ALL"].set_index("snapshot").reindex(snaps)["value"]
    vung = sorted(a for a in d.area.unique() if a != "ALL")
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.6), sharex=True, sharey=True)
    nhan = [f"T{int(s[5:7])}/{s[2:4]}" for s in snaps]  # T9/25 = tháng 9 năm 2025
    for ax, a in zip(axes.flat, vung):
        v = d[d.area == a].set_index("snapshot").reindex(snaps)["value"]
        ax.plot(nhan, tong.values, color=XAM, linewidth=1.5, linestyle="--", label="cả mẫu")
        ax.plot(nhan, v.values, color=C1, linewidth=2, marker="o", markersize=5, label=a)
        ax.set_title(a, loc="left")
        ax.text(len(nhan) - 1, v.values[-1], f" {v.values[-1]:.0f}%", fontsize=8, va="center", color=CHU)
    axes.flat[0].legend(["cả mẫu", "vùng"], fontsize=8, frameon=False, loc="lower left")
    for ax in axes[:, 0]:
        ax.set_ylabel("% ngày đã kín")
    fig.suptitle("KPI 3 · Tỉ lệ ngày đã kín trong 90 ngày tới, theo 4 mốc (T9/25 = tháng 9 năm 2025)",
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    luu(fig, out)


# ---------- 3. LLM ----------
def llm_khia_canh(llm, aspects, out):
    def dem(col):
        s = llm[col].apply(lambda v: v if isinstance(v, list) else [])
        return pd.Series([a for xs in s for a in xs]).value_counts().reindex(aspects, fill_value=0)
    khen, che = dem("aspects_pos"), dem("aspects_neg")
    order = khen.sort_values().index
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, s, ten, mau in ((axes[0], khen, "Được khen", C1), (axes[1], che, "Bị chê", C2)):
        s = s.reindex(order)
        ax.barh(s.index, s.values, color=mau, height=0.62)
        for y, v in zip(s.index, s.values):
            ax.text(v, y, f" {v}", va="center", fontsize=8, color=CHU)
        ax.set_title(f"{ten} (số review)", loc="left"); ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(s.max(), 1) * 1.2)
    sent = llm["sentiment"].value_counts()
    fig.suptitle(f"Kết quả LLM trên {len(llm)} review mẫu: khía cạnh được khen và bị chê  "
                 f"(positive {sent.get('positive', 0)}, mixed {sent.get('mixed', 0)}, negative {sent.get('negative', 0)})",
                 x=0.01, ha="left", fontweight="bold", fontsize=10.5)
    fig.tight_layout()
    luu(fig, out)


def kpi7_theo_vung(k, out):
    d = k[k.kpi == "KPI7_do_on_an_toan_LLM"]
    if d.empty:
        print("  [bỏ qua] 06: chưa có KPI 7 (cần kết quả LLM)"); return
    tong = d[d.area == "ALL"]["value"].iloc[0]
    d = d[d.area != "ALL"].sort_values("area", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh([f"{a} (n={int(n)})" for a, n in zip(d.area, d.n)], d.value, color=C2, height=0.62)
    ax.axvline(tong, color=CHU_PHU, linestyle="--", linewidth=1)
    for y, (v, n) in enumerate(zip(d.value, d.n)):
        ax.text(v, y, f" {v:.1f}% (≈{round(v * n / 100)} review)", va="center", fontsize=8, color=CHU)
    ax.set_xlim(0, d.value.max() * 1.6); ax.set_xlabel("% review trong mẫu LLM chê độ ồn hoặc an toàn")
    ax.set_title(f"KPI 7 · Review chê độ ồn / an toàn theo vùng (LLM) — nét đứt = cả mẫu {tong:.1f}%", loc="left")
    ax.grid(axis="y", visible=False)
    chu_thich_nguon(fig, "n nhỏ: chênh lệch giữa các vùng chỉ là vài review, cần thận trọng khi so sánh.")
    luu(fig, out)


def llm_vs_baseline(ev, out):
    d = ev[(ev.nhiem_vu == "sentiment") & (ev.lop.isna() | (ev.lop == ""))]
    d = d.pivot(index="phuong_phap", columns="chi_so", values="gia_tri")
    ten = {"doan_bua": "Đoán bừa (mọi review = nhãn nhiều nhất)", "baseline": "Baseline (VADER + từ khoá)", "llm": "LLM (Gemini)"}
    d = d.reindex([p for p in ("doan_bua", "baseline", "llm") if p in d.index])
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
    for ax, chi, tieu_de in ((axes[0], "accuracy", "Accuracy"), (axes[1], "macro_f1", "Macro-F1")):
        mau = [XAM, C2, C1][-len(d):]
        ax.barh([ten[p] for p in d.index], d[chi], color=mau, height=0.6)
        for y, v in enumerate(d[chi]):
            ax.text(v, y, f" {v:.2f}", va="center", fontsize=9, color=CHU)
        ax.set_xlim(0, 1.1); ax.set_title(tieu_de, loc="left"); ax.grid(axis="y", visible=False)
    fig.suptitle("Chấm sentiment trên 100 nhãn tay: accuracy cao do đa số là positive, macro-F1 cho thấy khác biệt",
                 x=0.01, ha="left", fontweight="bold", fontsize=10.5)
    fig.tight_layout()
    luu(fig, out)


def dung_theo_lop(conf, out):
    """Tập chấm: số review LLM và baseline đoán đúng, theo từng lớp cảm xúc.

    Thanh dài = % đoán đúng trong lớp (để lớp ít review vẫn nhìn rõ); số trên thanh = đúng / tổng.
    Đọc bảng nhầm lẫn reports/llm_confusion_cham.csv: số đúng của một lớp là ô nằm trên đường chéo.
    """
    lop = ["positive", "mixed", "negative"]
    dem = {}
    for pp in ("llm", "baseline"):
        d = conf[conf["phuong_phap"] == pp].set_index("nhan_tay")
        dem[pp] = {c: (int(d.loc[c, c]), int(d.loc[c, lop].sum())) for c in lop if c in d.index}
    tong = {c: n for c, (_, n) in dem["llm"].items() if n > 0}
    N = sum(tong.values())
    if N == 0:
        print("  [bỏ qua] 08: bảng nhầm lẫn của tập chấm trống"); return
    da_so = max(tong, key=tong.get)

    # nhóm thanh: cả tập trước, sau đó các lớp ít review (nơi hai phương pháp khác nhau), positive cuối
    thu_tu = [c for c in ("mixed", "negative", "positive") if c in tong]
    nhom = [("Cả tập", {pp: (sum(dem[pp][c][0] for c in thu_tu), N) for pp in dem})]
    nhom += [(c.capitalize(), {pp: dem[pp][c] for pp in dem}) for c in thu_tu]

    fig, ax = plt.subplots(figsize=(8, 0.75 * len(nhom) + 1.6))
    h, khe = 0.2, 0.02  # bề dày thanh và khe trắng giữa hai thanh (đơn vị trục y)
    for j, (pp, mau, ten) in enumerate((("llm", C1, "LLM (Gemini)"), ("baseline", C2, "Baseline (VADER + từ khoá)"))):
        for i, (_, v) in enumerate(nhom):
            dung, n = v[pp]
            y = i + (j - 0.5) * (h + khe)
            ax.barh(y, 100 * dung / n, height=h, color=mau, label=ten if i == 0 else None)
            ax.text(100 * dung / n + 1, y, f"{dung}/{n}", va="center", fontsize=8.5, color=CHU)
    ax.set_yticks(range(len(nhom)))
    ax.set_yticklabels([f"{ten} ({v['llm'][1]} review)" for ten, v in nhom])
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("% review đoán đúng trong lớp")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=9)
    ax.set_title(f"Số trên thanh = review đoán đúng / tổng. Đoán bừa (mọi review = {da_so}) đúng {tong[da_so]}/{N}.",
                 loc="left", fontsize=9, fontweight="normal", color=CHU_PHU, pad=24)
    fig.suptitle("Tập chấm: LLM và baseline đoán đúng bao nhiêu review, theo từng lớp cảm xúc",
                 x=0.01, ha="left", fontweight="bold", fontsize=10.5)
    fig.tight_layout()
    chu_thich_nguon(fig, "Tập chấm data/samples/labels_cham.csv: review nhóm tự chọn, baseline không được xây trên tập này.")
    luu(fig, out)


# ---------- hàm chính ----------
def run(cfg):
    out = Path("figures"); out.mkdir(exist_ok=True)
    snap = str(cfg.get("kpi", {}).get("price_snapshot", cfg["snapshots"][-1]))
    p_kpi = Path("data/processed/kpi_all.csv")
    p_lst = Path(cfg.get("paths", {}).get("qa", "data/processed/qa")) / "listings.csv.gz"
    p_llm = Path(cfg.get("llm", {}).get("cache", "data/processed/llm_cache.jsonl"))
    p_eval = Path(cfg.get("paths", {}).get("reports", "reports")) / "llm_eval.csv"

    areas = cfg.get("qa", {}).get("areas", {})
    if p_lst.exists() and areas:
        lst = pd.read_csv(p_lst, usecols=["snapshot", "longitude", "latitude"], low_memory=False)
        ban_do_vung(lst[lst.snapshot.astype(str) == snap], areas, out / "01_ban_do_vung.png")
    else:
        print(f"  [bỏ qua] 01: chưa có {p_lst} hoặc qa.areas trong config")

    if p_kpi.exists():
        k = doc_kpi(p_kpi)
        kpi_theo_vung(k, snap, out / "02_kpi_theo_vung.png")
        dang_ky_theo_vung(k, snap, out / "03_dang_ky_theo_vung.png")
        kpi3_theo_moc(k, out / "04_kpi3_theo_moc.png")
        kpi7_theo_vung(k, out / "06_kpi7_theo_vung.png")
    else:
        print(f"  [bỏ qua] 02-04, 06: chưa có {p_kpi}")

    if p_llm.exists():
        llm = pd.read_json(p_llm, lines=True, dtype={"review_id": str})
        llm_khia_canh(llm, cfg.get("llm", {}).get("aspects", []), out / "05_llm_khia_canh.png")
    else:
        print(f"  [bỏ qua] 05: chưa có {p_llm}")

    if p_eval.exists():
        llm_vs_baseline(pd.read_csv(p_eval), out / "07_llm_vs_baseline.png")
    else:
        print(f"  [bỏ qua] 07: chưa có {p_eval}")

    p_conf_cham = p_eval.parent / "llm_confusion_cham.csv"
    if p_conf_cham.exists():
        dung_theo_lop(pd.read_csv(p_conf_cham), out / "08_tap_cham_dung_theo_lop.png")
    else:
        print(f"  [bỏ qua] 08: chưa có {p_conf_cham} (tập chấm chưa được chấm)")