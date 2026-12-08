import os
import cv2
from flask import Flask, request, jsonify, send_from_directory
from ultralytics import YOLO

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(BASE_DIR, 'static'))
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

MODEL_DETECT_PATH = os.path.join(BASE_DIR, 'best.pt')
model_detect = YOLO(MODEL_DETECT_PATH)

def is_equipped(item_box, person_box):
    ix1, iy1, ix2, iy2 = item_box
    px1, py1, px2, py2 = person_box
    
    cx = (ix1 + ix2) / 2
    cy = (iy1 + iy2) / 2
    
    person_height = py2 - py1
    adjusted_py1 = py1 - (person_height * 0.15)
    
    return (px1 <= cx <= px2) and (adjusted_py1 <= cy <= py2)

def get_status_text(has_helmet, has_vest):
    if has_helmet and has_vest:
        return "合格"
    elif not has_helmet and has_vest:
        return "無安全帽"
    elif has_helmet and not has_vest:
        return "無反光背心"
    else:
        return "無安全帽+反光背心"

@app.route('/', methods=['GET'])
def index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/upload', methods=['POST'])
def upload_image():
    if 'file' not in request.files:
        return jsonify({'error': '沒有上傳檔案'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '未選擇檔案'}), 400
    
    img_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(img_path)
    
    img = cv2.imread(img_path)
    if img is None:
        return jsonify({'error': '無法讀取圖片'}), 400

    results = model_detect(img, conf=0.5)
    result = results[0]

    helmets = []  # 類別 0
    persons = []  # 類別 1
    vests = []    # 類別 2

    for box in result.boxes:
        xyxy = list(map(int, box.xyxy[0].tolist()))
        cls_id = int(box.cls[0])

        if cls_id == 0:
            helmets.append(xyxy)
        elif cls_id == 1:
            persons.append(xyxy)
        elif cls_id == 2:
            vests.append(xyxy)

    # 依座標由左到右排序
    persons.sort(key=lambda b: b[0])

    status_list = []
    total_persons = len(persons)

    if total_persons == 0:
        status_list.append("未偵測到人員")
    else:
        for idx, p_box in enumerate(persons, start=1):
            xmin, ymin, xmax, ymax = p_box
            
            has_helmet = any(is_equipped(h_box, p_box) for h_box in helmets)
            has_vest = any(is_equipped(v_box, p_box) for v_box in vests)

            status = get_status_text(has_helmet, has_vest)
            is_pass = (status == "合格")
            color = (0, 255, 0) if is_pass else (0, 0, 255)

            # 標示人員的外框
            cv2.rectangle(img, (xmin, ymin), (xmax, ymax), color, 3)

            if total_persons == 1:
                status_list.append(status)
            else:
                # 超過1人時，標示人員編號
                id_text = f"P:{idx}"
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 0.9
                thickness = 2
                (text_w, text_h), _ = cv2.getTextSize(id_text, font, font_scale, thickness)
                
                label_ymin = ymin - text_h - 10 if ymin - text_h - 10 > 0 else ymin
                label_ymax = label_ymin + text_h + 10
                
                cv2.rectangle(img, (xmin, label_ymin), (xmin + text_w + 10, label_ymax), color, -1)
                cv2.putText(img, id_text, (xmin + 5, label_ymax - 5), font, font_scale, (255, 255, 255), thickness)

                # 網頁人員與狀態
                status_list.append(f"人員{idx}：{status}")

    result_img_name = 'result_' + file.filename
    result_img_path = os.path.join(app.config['UPLOAD_FOLDER'], result_img_name)
    cv2.imwrite(result_img_path, img)

    return jsonify({
        'statuses': status_list,
        'img_url': f'/static/uploads/{result_img_name}'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=False)
