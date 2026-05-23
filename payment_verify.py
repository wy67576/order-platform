"""
付款截图OCR核验
用Tesseract识别付款截图中的金额，与客户输入比对
"""
import os, re
from PIL import Image
import pytesseract

PROOF_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'payment_proofs')

def ensure_dirs(order_id):
    d = os.path.join(PROOF_DIR, order_id)
    os.makedirs(d, exist_ok=True)
    return d

def extract_amount_from_text(text):
    """
    从OCR文本中提取金额数字，优先级从高到低：
    1. ¥/￥符号紧邻的数字（¥50、￥200.00）
    2. 金额/到账/收款/转账 等关键词后的数字
    3. 数字+元
    4. 行内孤立的合适大小数字
    """
    # 去除多余空白
    text = re.sub(r'\s+', '', text)

    # 模式1: ¥/￥+数字（最高优先级）
    m = re.search(r'[¥￥](\d+\.?\d*)', text)
    if m:
        try:
            v = float(m.group(1))
            if 1 <= v <= 100000:
                return v
        except ValueError:
            pass

    # 模式2: 关键词后的数字
    m = re.search(r'(?:金额|到账|收款|转账|交易)[：:\s]*(\d+\.?\d*)', text)
    if m:
        try:
            v = float(m.group(1))
            if 1 <= v <= 100000:
                return v
        except ValueError:
            pass

    # 模式3: 数字+元
    m = re.search(r'(\d+\.?\d*)\s*元', text)
    if m:
        try:
            v = float(m.group(1))
            if 1 <= v <= 100000:
                return v
        except ValueError:
            pass

    # 模式4: 行内孤立数字（排除日期/电话号码格式）
    # 找所有数字，过滤掉4位年份、1-2位小数字
    all_nums = re.findall(r'\d+\.?\d*', text)
    candidates = []
    for n in all_nums:
        try:
            v = float(n)
            # 过滤明显不是金额的：年份(20xx)、日期(01-31)、时间
            if 5 <= v <= 5000:
                candidates.append(v)
        except ValueError:
            pass

    if candidates:
        # 取最常见的值（出现次数最多的）
        from collections import Counter
        counter = Counter(candidates)
        # 如果是多个相近的值，取中位数
        sorted_vals = sorted(set(candidates))
        if len(sorted_vals) == 1:
            return sorted_vals[0]
        # 取出现次数最多的
        most_common = counter.most_common(1)[0][0]
        return most_common

    return None


def ocr_amount(image_path):
    """
    对付款截图进行OCR，提取金额
    返回 (amount, raw_text) 或 (None, error_msg)
    """
    try:
        img = Image.open(image_path)
        
        # 预处理：转灰度
        if img.mode != 'L':
            img = img.convert('L')
        
        # 阈值二值化
        img = img.point(lambda x: 0 if x < 160 else 255)
        
        # OCR识别
        text = pytesseract.image_to_string(img, lang='chi_sim+eng', config='--oem 3 --psm 6')
        text = text.strip()
        
        amount = extract_amount_from_text(text)
        return amount, text
    except Exception as e:
        return None, str(e)


def verify_payment(image_path, claimed_amount, tolerance=1.0):
    """
    核验付款金额
    image_path: 截图路径
    claimed_amount: 客户声称的金额
    tolerance: 允许误差（元）
    
    返回 (success, actual_amount, message, raw_text)
    """
    actual, raw_text = ocr_amount(image_path)
    
    if actual is None:
        return False, None, "无法识别截图中的金额，请上传清晰的转账成功截图", raw_text
    
    diff = abs(actual - claimed_amount)
    if diff <= tolerance:
        return True, actual, f"✅ 核验通过：截图显示 ¥{actual:.0f}，与填写一致", raw_text
    else:
        return False, actual, f"❌ 金额不匹配：截图显示 ¥{actual:.0f}，你填了 ¥{claimed_amount:.0f}", raw_text
