import fitz  # PyMuPDF
import os
import re
import requests
import arabic_reshaper
from bidi.algorithm import get_display

def translate_text_ollama(text, model="translategemma:4b"):
    """ترجمة النص عبر Ollama"""
    if not text.strip() or len(text) < 2:
        return text
    
    url = "http://localhost:11434/api/generate"
    prompt = f"Translate into proper Modern Standard Arabic: '{text}'. Output ONLY the translated text."
    payload = {"model": model, "prompt": prompt, "stream": False}
    
    try:
        response = requests.post(url, json=payload, timeout=45)
        translated = response.json().get('response', text).strip()
        return re.sub(r'["\'“”«»]', '', translated)
    except Exception as e:
        print(f"⚠️ خطأ في الترجمة: {e}")
        return text

def format_arabic(text):
    """تهيئة النص العربي للعرض الصحيح (الحل الأساسي لاتجاه الكتابة)"""
    if not text.strip():
        return text
    
    # استثناء المعادلات الرياضية
    if re.match(r'^[\d\s\+\-\*\/\=\(\)\.\^²³°%a-zA-Z]+$', text.strip()):
        return text
    
    # ★★★ السطرين الحاسمان لتصحيح الاتجاه ★★★
    reshaped = arabic_reshaper.reshape(text)  # ربط الحروف
    bidi_text = get_display(reshaped)         # إعادة الترتيب من اليمين لليسار
    return bidi_text

def translate_pdf_book(input_pdf, output_pdf):
    """ترجمة كتاب PDF نصي مع الحفاظ على الصور والتنسيق"""
    
    print("="*60)
    print("أداة ترجمة الكتب الإلكترونية مع الحفاظ على التنسيق")
    print("="*60)
    
    # التحقق من Ollama
    try:
        requests.get("http://localhost:11434/api/tags", timeout=5)
        print("✓ خادم Ollama متصل")
    except:
        print("❌ خطأ: خادم Ollama غير متصل!")
        print("  شغّل الأمر التالي في نافذة منفصلة:")
        print("  ollama serve")
        return False
    
    # التحقق من الملف
    if not os.path.exists(input_pdf):
        print(f"❌ الملف غير موجود: {input_pdf}")
        return False
    
    print(f"\nجاري معالجة: {os.path.basename(input_pdf)}")
    doc = fitz.open(input_pdf)
    new_doc = fitz.open()
    
    # معالجة كل صفحة
    for page_num in range(len(doc)):
        page = doc[page_num]
        print(f"\nالصفحة {page_num + 1}/{len(doc)}...")
        
        # إنشاء صفحة جديدة بنفس الأبعاد
        new_page = new_doc.new_page(
            width=page.rect.width,
            height=page.rect.height
        )
        
        # 1. نسخ جميع الصور أولاً (لتكون في الخلفية)
        image_list = page.get_images(full=True)
        for img in image_list:
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            img_rects = page.get_image_rects(img)
            if img_rects:
                new_page.insert_image(img_rects[0], stream=image_bytes)
        
        # 2. استخراج النصوص مع الإحداثيات
        blocks = page.get_text("dict")["blocks"]
        text_blocks = []
        
        for block in blocks:
            if block["type"] == 0:  # كتلة نصية
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        if text and len(text) > 1:
                            text_blocks.append({
                                "text": text,
                                "bbox": span["bbox"],
                                "size": span["size"],
                                "color": span["color"]
                            })
        
        # 3. الترجمة والكتابة
        print(f"  جاري ترجمة {len(text_blocks)} جزء نصي...")
        for i, block in enumerate(text_blocks):
            translated = translate_text_ollama(block["text"])
            formatted = format_arabic(translated)
            
            x0, y0, x1, y1 = block["bbox"]
            
            # تحويل لون النص (من تنسيق fitz إلى RGB)
            r = (block["color"] >> 16) & 0xFF
            g = (block["color"] >> 8) & 0xFF
            b = block["color"] & 0xFF
            rgb_color = (r/255, g/255, b/255)
            
            # ★★★ رسم النص من اليمين لليسار ★★★
            # نبدأ من الحد الأيمن للكتلة مع هامش بسيط
            text_x = x1 - (x1 - x0) * 0.05
            
            new_page.insert_text(
                (text_x, y0 + block["size"] * 0.8),  # موضع رأسي معدّل للعربية
                formatted,
                fontsize=block["size"] * 0.95,       # تقليل طفيف لتجنب التداخل
                color=rgb_color,
                fontname="arabic",                   # استخدام خط عربي مدمج في PDF
                overlay=True
            )
    
    # ★★★ تصحيح الخطأ: الحصول على عدد الصفحات قبل الإغلاق ★★★
    page_count = len(new_doc)
    
    # حفظ المستند
    new_doc.save(output_pdf, garbage=4, deflate=True, clean=True)
    new_doc.close()
    doc.close()
    
    # عرض معلومات النتيجة
    file_size_mb = os.path.getsize(output_pdf) / (1024 * 1024)
    print(f"\n✓ تم إنشاء الكتاب المترجم بنجاح!")
    print(f"  - المسار: {output_pdf}")
    print(f"  - عدد الصفحات: {page_count}")
    print(f"  - الحجم: {file_size_mb:.2f} MB")
    
    return True

# ============================================
# التشغيل المباشر
# ============================================
if __name__ == "__main__":
    # ★★★ عدّل هذه المسارات حسب ملفك ★★★
    INPUT_PDF = r"C:\Users\m\Desktop\tttrrr\1 1.pdf"       # ← ملفك الأصلي
    OUTPUT_PDF = r"C:\Users\m\Desktop\tttrrr\الكتاب_المترجم.pdf"  # ← اسم الملف المترجم
    
    success = translate_pdf_book(INPUT_PDF, OUTPUT_PDF)
    
    if success:
        print("\n" + "="*60)
        print("🎉 تمت الترجمة بنجاح!")
        print("="*60)
        print("\nملاحظات هامة:")
        print("  • تم الحفاظ على جميع الصور في مواضعها الأصلية")
        print("  • النصوص مكتوبة بالعربية من اليمين لليسار بشكل صحيح")
        print("  • افتح الملف بـ Adobe Acrobat أو SumatraPDF لعرضه")
        print("  • قد تظهر بعض الفراغات بسبب اختلاف طول النصوص بعد الترجمة")
    else:
        print("\n❌ فشل الترجمة. تحقق من:")
        print("  1. تشغيل خادم Ollama (ollama serve)")
        print("  2. وجود الملف في المسار المحدد")