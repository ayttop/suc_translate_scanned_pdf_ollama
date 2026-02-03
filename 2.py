import fitz  # PyMuPDF
import requests
import json
import arabic_reshaper
from bidi.algorithm import get_display
import os

# --- إعدادات Ollama ---
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "translategemma:4b"  # يمكنك تغيير الموديل حسب المتاح لديك

def translate_text_ollama(text):
    if not text.strip() or len(text.strip()) < 2:
        return text
    
    prompt = f"Translate the following text to Arabic, maintain the same tone. Return ONLY the translation: {text}"
    
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload)
        result = response.json()
        return result.get("response", text).strip()
    except Exception as e:
        print(f"Error calling Ollama: {e}")
        return text

def format_arabic(text):
    # تشكيل النص العربي ليظهر بشكل صحيح (حروف متصلة ومن اليمين لليسار)
    reshaped_text = arabic_reshaper.reshape(text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

def translate_pdf(input_pdf, output_pdf, font_path):
    # فتح ملف الـ PDF الأصلي
    doc = fitz.open(input_pdf)
    
    # التأكد من وجود ملف الخط
    if not os.path.exists(font_path):
        print(f"Error: Font file not found at {font_path}")
        return

    for page in doc:
        # الحصول على الكتل النصية مع إحداثياتها
        # 'dict' تعطينا معلومات تفصيلية عن كل سطر وحجم الخط
        blocks = page.get_text("dict")["blocks"]
        
        for b in blocks:
            if b['type'] == 0:  # كتلة نصية
                for line in b["lines"]:
                    for span in line["spans"]:
                        original_text = span['text']
                        origin = span['origin'] # (x, y) الإحداثيات
                        font_size = span['size']
                        
                        # 1. الترجمة عبر Ollama
                        print(f"Translating: {original_text[:30]}...")
                        translated_text = translate_text_ollama(original_text)
                        
                        # 2. معالجة النص العربي
                        formatted_text = format_arabic(translated_text)
                        
                        # 3. مسح النص الأصلي (إضافة مستطيل أبيض فوق النص القديم)
                        # نستخدم bbox (bounding box) للكتلة النصية
                        rect = span['bbox']
                        page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))
                        
                        # 4. كتابة النص المترجم في نفس المكان
                        # نستخدم insert_text للكتابة بدقة
                        page.insert_text(
                            origin, 
                            formatted_text,
                            fontsize=font_size,
                            fontname="f0",  # اسم مستعار للخط
                            fontfile=font_path,
                            color=(0, 0, 0) # لون أسود
                        )

    # حفظ الملف الجديد
    doc.save(output_pdf)
    doc.close()
    print(f"Finished! Saved to: {output_pdf}")

# --- تشغيل البرنامج ---
# تأكد من تغيير الأسماء لمسارات الملفات لديك
input_file = r"C:\Users\m\Desktop\tttrrr\1.pdf"
output_file = r"C:\Users\m\Desktop\tttrrr\math_book_arabic.pdf"
font_file = "arial.ttf" # يجب توفير ملف خط يدعم العربية

translate_pdf(input_file, output_file, font_file)