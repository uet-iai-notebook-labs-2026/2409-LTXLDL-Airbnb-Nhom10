import yaml, pandas as pd

cfg = yaml.safe_load(open("configs/new-york-city.yaml", encoding="utf-8"))
l = pd.read_csv(cfg["ids"]["listings"], dtype=str)
r = pd.read_csv(cfg["ids"]["reviews"], dtype=str)

print("cột listing_ids:", l.columns.tolist(), "| số dòng:", len(l))
print("ID trùng:", l["id"].duplicated().sum(),
      "| ID không phải số nguyên:", (~l["id"].str.strip().str.fullmatch(r"\d+")).sum())
print("cột review_ids:", r.columns.tolist(), "| số dòng:", len(r),
      "| ID trùng:", r["id"].duplicated().sum())

for m in cfg["snapshots"]:
    d = f'{cfg["paths"]["filtered"]}/{m}'
    lst = pd.read_csv(f"{d}/listings.csv.gz", dtype=str)
    cal = pd.read_csv(f"{d}/calendar.csv.gz", dtype=str, usecols=["listing_id", "date"])
    rev = pd.read_csv(f"{d}/reviews.csv.gz", dtype=str, usecols=["id"])
    print(m,
          "| listing khớp ID:", set(lst["id"]) == set(l["id"]),
          "| calendar khớp:", set(cal["listing_id"]) == set(l["id"]),
          "| review khớp:", set(rev["id"]) == set(r["id"]),
          "| ngày calendar:", cal["date"].min(), "->", cal["date"].max())