"""Chạy toàn bộ quy trình bằng một lệnh:

    python run_pipeline.py --config configs/new-york-city.yaml [--skip-llm]

Mỗi bước là một tệp trong src/ có hàm run(cfg). Bước nào chưa có tệp thì được bỏ qua
và in ra thông báo, để nhóm làm dần từng phần mà pipeline vẫn chạy được.
"""
import argparse
import importlib

import yaml

# Thứ tự chạy. KPI chạy sau LLM vì có KPI dùng kết quả LLM.
STEPS = ["download", "qa", "llm", "baseline", "evaluate", "kpi", "viz"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True, help="đường dẫn tệp configs/<city>.yaml")
    p.add_argument("--skip-llm", action="store_true", help="không gọi API, dùng kết quả LLM đã cache")
    args = p.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["snapshots"] = [str(s) for s in cfg["snapshots"]]  # phòng khi quên dấu nháy
    cfg["skip_llm"] = args.skip_llm

    for name in STEPS:
        if name == "llm" and args.skip_llm:
            print("\n### Bỏ qua bước llm (--skip-llm)")
            continue
        try:
            module = importlib.import_module(f"src.{name}")
        except ModuleNotFoundError as e:
            if e.name == f"src.{name}":  # chỉ bỏ qua khi chính tệp bước đó chưa có
                print(f"\n### Bỏ qua bước {name}: chưa có src/{name}.py")
                continue
            raise
        print(f"\n### Bước {name}")
        module.run(cfg)

    print("\nXong.")


if __name__ == "__main__":
    main()
