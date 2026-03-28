import os
import sys
sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings.huggingface import HuggingFaceInferenceAPIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader

# مسار حفظ قاعدة FAISS
DB_FAISS_PATH = "vectorstore/db_faiss"
os.makedirs(DB_FAISS_PATH, exist_ok=True)

# تحميل متغيرات البيئة
load_dotenv()
HF_TOKEN = os.getenv("HF_TOKEN")

# ابحث في data/ أو في جذر المشروع
DATA_FOLDERS = ["data", "."]


def load_documents():
    """تحميل كل الملفات من مجلد data أو جذر المشروع كـ Document."""
    docs = []
    found_folder = None

    for folder in DATA_FOLDERS:
        if os.path.isdir(folder):
            files = [f for f in os.listdir(folder)
                     if f.lower().endswith((".txt", ".pdf"))]
            if files:
                found_folder = folder
                break

    if not found_folder:
        raise FileNotFoundError(
            "لم يتم العثور على ملفات بيانات (.txt أو .pdf). "
            "ضع madar_dataset.txt في مجلد data/ أو في جذر المشروع."
        )

    for filename in os.listdir(found_folder):
        file_path = os.path.join(found_folder, filename)

        if filename.lower().endswith(".txt"):
            print(f"📄 تحميل ملف نصي: {filename}")
            loader = TextLoader(file_path, encoding="utf-8")
            docs.extend(loader.load())

        elif filename.lower().endswith(".pdf"):
            print(f"📕 تحميل ملف PDF: {filename}")
            loader = PyPDFLoader(file_path)
            docs.extend(loader.load())

    if not docs:
        raise ValueError("لم يتم العثور على أي مستندات.")
    return docs


def build_faiss_vectorstore():
    """بناء قاعدة FAISS من مستندات مجلد data."""
    if not HF_TOKEN:
        raise RuntimeError(
            "متغير البيئة HF_TOKEN غير مضبوط. يرجى ضبطه في ملف .env أو في Render."
        )

    # إذا كانت قاعدة FAISS موجودة مسبقاً لا تُعيد البناء
    index_path = os.path.join(DB_FAISS_PATH, "index.faiss")
    if os.path.isfile(index_path):
        print("✅ قاعدة FAISS موجودة مسبقاً — تم تخطي إعادة البناء.")
        return

    print("🚀 بدء تحميل المستندات ...")
    docs = load_documents()
    print(f"✅ تم تحميل {len(docs)} مستند/صفحة. بدء عملية التقسيم ...")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=200,
        separators=["\n\n", "\n", ".", "؟", "!", " "],
    )
    splits = text_splitter.split_documents(docs)
    print(f"✅ تم تقسيم النصوص إلى {len(splits)} مقطع.")

    print("🧠 إنشاء Embeddings ...")
    embeddings = HuggingFaceInferenceAPIEmbeddings(
        api_key=HF_TOKEN,
        model_name="sentence-transformers/all-MiniLM-L6-v2",
    )

    print("⚙️ بناء قاعدة FAISS ...")
    db = FAISS.from_documents(splits, embeddings)

    print(f"💾 حفظ قاعدة FAISS في: {DB_FAISS_PATH}")
    db.save_local(DB_FAISS_PATH)
    print("🎉 تم إنشاء وحفظ قاعدة FAISS بنجاح!")


if __name__ == "__main__":
    build_faiss_vectorstore()
