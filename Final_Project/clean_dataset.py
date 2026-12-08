import shutil
import yaml
from pathlib import Path

# 路徑 
OLD_DATA = Path(".")                 # 當前資料夾
NEW_DATA = Path("./dataset_3class")  # 清洗後的輸出目錄


FINAL_CLASSES = [
    "helmet",  # ID 0
    "person",  # ID 1
    "vest",    # ID 2
]

# 舊類別名稱轉為新類別名稱
CLASS_MAPPING = {
    "helmet": "helmet",
    "person": "person",
    "vest": "vest",
    "no-helmet": None,
    "no-vest": None,
}

def clean_labels():
    if NEW_DATA.exists():
        shutil.rmtree(NEW_DATA)

    with open(OLD_DATA / "data.yaml", "r", encoding="utf-8") as f:
        old_yaml = yaml.safe_load(f)
    old_names = old_yaml["names"]

    valid_folder = "valid" if (OLD_DATA / "valid").exists() else "val"

    for split in ["train", valid_folder, "test"]:
        src_split_dir = OLD_DATA / split
        src_label_dir = src_split_dir / "labels"
        src_image_dir = src_split_dir / "images"
        
        if not src_split_dir.exists():
            continue
            
        dst_label_dir = NEW_DATA / split / "labels"
        dst_image_dir = NEW_DATA / split / "images"
        dst_label_dir.mkdir(parents=True, exist_ok=True)
        
        # 複製圖片
        if src_image_dir.exists():
            shutil.copytree(src_image_dir, dst_image_dir)
            print(f"已複製 {split}/images，共 {len(list(dst_image_dir.glob('*')))} 張圖片")
        
        # 轉換標註
        if src_label_dir.exists():
            txt_files = list(src_label_dir.glob("*.txt"))
            for txt_file in txt_files:
                new_lines = []
                with open(txt_file, "r", encoding="utf-8") as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) < 5:
                            continue
                            
                        # 使用 pop(0) 取出第一個元素作為 old_id
                        old_id = int(parts.pop(0))
                        old_name = old_names[old_id]
                        target_name = CLASS_MAPPING.get(old_name, None)
                        
                        if target_name is None:
                            continue
                            
                        new_id = FINAL_CLASSES.index(target_name)
                        coords = " ".join(parts[:4])
                        new_lines.append(f"{new_id} {coords}\n")
                        
                with open(dst_label_dir / txt_file.name, "w", encoding="utf-8") as f:
                    f.writelines(new_lines)
            print(f"已處理 {split}/labels，共 {len(txt_files)} 個標註檔")

    new_yaml = {
        "path": str(NEW_DATA.resolve()),
        "train": "train/images",
        "val": f"{valid_folder}/images",
        "nc": len(FINAL_CLASSES),
        "names": FINAL_CLASSES
    }
    if (NEW_DATA / "test" / "images").exists():
        new_yaml["test"] = "test/images"

    with open(NEW_DATA / "data.yaml", "w", encoding="utf-8") as f:
        yaml.dump(new_yaml, f, sort_keys=False, allow_unicode=True)

    print("\n資料集清洗完成！")

if __name__ == "__main__":
    clean_labels()
