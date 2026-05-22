"""
Enhanced FAQ Chatbot with Analytics Dashboard
==============================================
Features: Multi-language | Database | Analytics Dashboard
Run with: streamlit run app_final.py

Dependencies:
    pip install streamlit scikit-learn pandas numpy plotly
    pip install googletrans==4.0.0-rc1
"""

import streamlit as st
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import string
import sqlite3
from datetime import datetime, timedelta
from collections import Counter
import plotly.express as px
import plotly.graph_objects as go

DB_PATH = "faq_chatbot.db"

def init_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS faqs (id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT UNIQUE NOT NULL, answer TEXT NOT NULL, category TEXT DEFAULT 'general', language TEXT DEFAULT 'en', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("CREATE TABLE IF NOT EXISTS chat_history (id INTEGER PRIMARY KEY AUTOINCREMENT, user_query TEXT NOT NULL, bot_response TEXT NOT NULL, matched_question TEXT, confidence_score REAL, language TEXT DEFAULT 'en', timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, rating INTEGER CHECK(rating >= 1 AND rating <= 5), comment TEXT, timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (chat_id) REFERENCES chat_history(id))")
    conn.commit()
    conn.close()

def get_db_connection():
    return sqlite3.connect(DB_PATH)

def load_faqs_from_db():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM faqs", conn)
    conn.close()
    return df

def add_faq_to_db(question, answer, category="general", language="en"):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO faqs (question, answer, category, language) VALUES (?, ?, ?, ?)", (question, answer, category, language))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_faq_from_db(faq_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM faqs WHERE id = ?", (faq_id,))
    conn.commit()
    conn.close()

def log_chat(user_query, bot_response, matched_question, confidence_score, language="en"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chat_history (user_query, bot_response, matched_question, confidence_score, language) VALUES (?, ?, ?, ?, ?)", (user_query, bot_response, matched_question, confidence_score, language))
    chat_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return chat_id

def get_chat_history(limit=500):
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM chat_history ORDER BY timestamp DESC LIMIT ?", conn, params=(limit,))
    conn.close()
    return df

def get_all_chat_history():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM chat_history ORDER BY timestamp DESC", conn)
    conn.close()
    return df

def get_feedback_stats():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT f.*, c.matched_question FROM feedback f JOIN chat_history c ON f.chat_id = c.id", conn)
    conn.close()
    return df

def add_feedback(chat_id, rating, comment=""):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO feedback (chat_id, rating, comment) VALUES (?, ?, ?)", (chat_id, rating, comment))
    conn.commit()
    conn.close()

def get_faq_usage_stats():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT matched_question, COUNT(*) as usage_count, AVG(confidence_score) as avg_confidence, language FROM chat_history WHERE matched_question IS NOT NULL GROUP BY matched_question ORDER BY usage_count DESC", conn)
    conn.close()
    return df

def get_daily_stats(days=30):
    conn = get_db_connection()
    query = "SELECT DATE(timestamp) as date, COUNT(*) as query_count, AVG(confidence_score) as avg_confidence, language FROM chat_history WHERE timestamp >= date('now', '-" + str(days) + " days') GROUP BY DATE(timestamp), language ORDER BY date DESC"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def get_hourly_distribution():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT strftime('%H', timestamp) as hour, COUNT(*) as count FROM chat_history GROUP BY hour ORDER BY hour", conn)
    conn.close()
    return df

def get_unanswered_queries():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT user_query, timestamp, language FROM chat_history WHERE matched_question IS NULL ORDER BY timestamp DESC LIMIT 50", conn)
    conn.close()
    return df

def seed_default_faqs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM faqs")
    count = cursor.fetchone()[0]
    conn.close()
    if count == 0:
        default_faqs = [
            ("How do I reset my password?", "You can reset your password by clicking Forgot Password on the login page. We will send a reset link to your registered email within 5 minutes.", "account", "en"),
            ("What are your business hours?", "Our business hours are Monday to Friday, 9:00 AM to 6:00 PM EST. We are closed on weekends and public holidays.", "general", "en"),
            ("How do I contact customer support?", "You can reach our support team via live chat on our website, email at support@example.com, or call us at 1-800-123-4567 during business hours.", "support", "en"),
            ("Do you offer international shipping?", "Yes, we ship to over 50 countries worldwide. International shipping typically takes 7-14 business days depending on the destination.", "shipping", "en"),
            ("What payment methods do you accept?", "We accept all major credit cards (Visa, MasterCard, Amex), PayPal, Apple Pay, Google Pay, and bank transfers.", "payment", "en"),
            ("How can I track my order?", "Once your order ships, you will receive an email with a tracking number. You can also track orders in your account dashboard under My Orders.", "shipping", "en"),
            ("What is your refund policy?", "We offer a 30-day money-back guarantee for all purchases. Refunds are processed within 5-7 business days to your original payment method.", "payment", "en"),
            ("How do I update my account email?", "Go to Account Settings > Profile > Email Address. You will need to verify the new email before the change takes effect.", "account", "en"),
            ("Is my data secure with you?", "Absolutely. We use 256-bit SSL encryption and are GDPR compliant. Your data is never sold to third parties.", "security", "en"),
            ("How do I cancel my subscription?", "Go to Account Settings > Subscription > Cancel. You will retain access until the end of your current billing period.", "account", "en"),
            ("Do you have a mobile app?", "Yes! Our mobile app is available on iOS and Android. Download it from the App Store or Google Play Store.", "general", "en"),
            ("How do I change my subscription plan?", "Visit Account Settings > Subscription > Change Plan. Changes take effect at the start of your next billing cycle.", "account", "en"),
            ("What happens if my payment fails?", "If payment fails, we will retry automatically after 3 days. You will receive email notifications. Update your payment method in Account Settings.", "payment", "en"),
            ("How do I delete my account?", "To delete your account, go to Account Settings > Privacy > Delete Account. This action is permanent and cannot be undone.", "account", "en"),
            ("Do you offer student discounts?", "Yes, students get 20% off with a valid .edu email. Verify your status on our Student Discount page.", "payment", "en"),
            ("Can I change my delivery address?", "Yes, you can change your delivery address before the order ships. Go to My Orders and click Edit Address on the pending order.", "shipping", "en"),
            ("How long does shipping take?", "Standard shipping takes 3-5 business days. Express shipping takes 1-2 business days. International shipping takes 7-14 business days.", "shipping", "en"),
            ("Do you have a free trial?", "Yes, we offer a 14-day free trial for all new users. No credit card required to start.", "general", "en"),
            ("How do I upgrade my account?", "Go to Account Settings > Subscription > Upgrade. Choose your new plan and confirm the payment.", "account", "en"),
            ("What currencies do you support?", "We support USD, EUR, GBP, CAD, AUD, and JPY. You can change your preferred currency in Account Settings.", "payment", "en"),
            ("मैं अपना पासवर्ड कैसे रीसेट करूं?", "आप लॉगिन पेज पर Forgot Password क्लिक करके अपना पासवर्ड रीसेट कर सकते हैं। हम आपके रजिस्टर्ड ईमेल पर 5 मिनट के भीतर रीसेट लिंक भेज देंगे।", "account", "hi"),
            ("आपके बिजनेस आवर्स क्या हैं?", "हमारे बिजनेस आवर्स सोमवार से शुक्रवार, सुबह 9:00 से शाम 6:00 EST हैं। हम सप्ताहांत और सार्वजनिक छुट्टियों पर बंद रहते हैं।", "general", "hi"),
            ("मैं कस्टमर सपोर्ट से कैसे संपर्क करूं?", "आप हमारी वेबसाइट पर लाइव चैट, support@example.com पर ईमेल, या बिजनेस आवर्स के दौरान 1-800-123-4567 पर कॉल करके हमसे संपर्क कर सकते हैं।", "support", "hi"),
        ]
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.executemany("INSERT INTO faqs (question, answer, category, language) VALUES (?, ?, ?, ?)", default_faqs)
        conn.commit()
        conn.close()
        return True
    return False

init_database()
seed_default_faqs()

class Translator:
    def __init__(self):
        self.google_translator = None
        try:
            from googletrans import Translator as GT
            self.google_translator = GT()
        except ImportError:
            pass
    
    def detect_language(self, text):
        hindi_chars = set("अआइईउऊएऐओऔअंअःकखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहक्षत्रज्ञ")
        text_chars = set(text.lower())
        if any(c in hindi_chars for c in text_chars):
            return "hi"
        if self.google_translator:
            try:
                result = self.google_translator.detect(text)
                return result.lang
            except:
                pass
        return "en"
    
    def translate_to_english(self, text, source_lang=None):
        if source_lang == "en" or source_lang is None:
            return text
        if self.google_translator:
            try:
                result = self.google_translator.translate(text, src=source_lang, dest="en")
                return result.text
            except:
                pass
        return text
    
    def translate_from_english(self, text, target_lang):
        if target_lang == "en" or target_lang is None:
            return text
        if self.google_translator:
            try:
                result = self.google_translator.translate(text, src="en", dest=target_lang)
                return result.text
            except:
                pass
        return text

translator = Translator()

class TextPreprocessor:
    def __init__(self):
        self.stopwords = set([
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "must", "shall",
            "can", "need", "dare", "ought", "used", "to", "of", "in",
            "for", "on", "with", "at", "by", "from", "as", "into",
            "through", "during", "before", "after", "above", "below",
            "between", "under", "again", "further", "then", "once",
            "here", "there", "when", "where", "why", "how", "all",
            "each", "few", "more", "most", "other", "some", "such",
            "no", "nor", "not", "only", "own", "same", "so", "than",
            "too", "very", "just", "and", "but", "if", "or", "because",
            "until", "while", "i", "me", "my", "myself", "we", "our",
            "you", "your", "he", "him", "his", "she", "her", "it",
            "its", "they", "them", "their", "what", "which", "who",
            "this", "that", "these", "those", "am", "it"
        ])
        self.hindi_stopwords = set([
            "का", "की", "के", "को", "से", "में", "ने", "पर", "है", "हैं",
            "था", "थी", "थे", "हो", "होगा", "होगी", "होंगे", "कर", "किया",
            "करना", "करते", "करती", "रहा", "रही", "रहे",
            "जा", "जाता", "जाती", "जाते", "गया", "गई", "गए", "चुका", "चुकी",
            "चुके", "सकता", "सकती", "सकते", "चाहिए",
            "पड़ता", "पड़ती", "पड़ते", "वाला", "वाली", "वाले", "हुआ", "हुई",
            "हुए", "द्वारा", "और", "या", "लेकिन", "कि", "जो", "तो", "भी",
            "ही", "नहीं", "न", "मत", "अगर", "यदि", "जब", "तब", "क्योंकि",
            "क्यों", "कैसे", "कहाँ", "कब", "किस", "किसने", "किसको", "किससे",
            "किसमें", "किसपर", "यह", "वह", "ये", "वे", "इस", "उस", "इन",
            "उन", "मैं", "मुझे", "मेरा", "मेरी", "मेरे", "हम", "हमें", "हमारा",
            "हमारी", "हमारे", "तुम", "तुम्हें", "तुम्हारा", "तुम्हारी", "तुम्हारे",
            "आप", "आपको", "आपका", "आपकी", "आपके", "वो", "उन्हें", "उनका",
            "उनकी", "उनके", "क्या", "कौन", "किसी", "कुछ", "सब", "सभी",
            "हर", "एक", "दो", "तीन", "चार", "पाँच", "दस", "सौ", "हज़ार",
            "लाख", "करोड़", "पहला", "दूसरा", "तीसरा", "चौथा", "पाँचवाँ"
        ])
    
    def preprocess(self, text, language="en"):
        text = text.lower()
        text = text.translate(str.maketrans("", "", string.punctuation))
        text = " ".join(text.split())
        if language == "hi":
            tokens = [word for word in text.split() if word not in self.hindi_stopwords]
        else:
            tokens = [word for word in text.split() if word not in self.stopwords]
        return " ".join(tokens)

preprocessor = TextPreprocessor()

class FAQChatbot:
    def __init__(self, df, preprocessor):
        self.df = df
        self.preprocessor = preprocessor
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_df=0.9)
        self.tfidf_matrix = self.vectorizer.fit_transform(df["processed_question"])
    
    def get_response(self, user_query, threshold=0.25, language="en"):
        processed_query = self.preprocessor.preprocess(user_query, language)
        query_vector = self.vectorizer.transform([processed_query])
        similarities = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        best_idx = int(np.argmax(similarities))
        best_score = float(similarities[best_idx])
        
        if best_score < threshold:
            fallback = "I am sorry, I could not find a specific answer to your question. Please try rephrasing it, or contact our support team at support@example.com"
            if language == "hi":
                fallback = "क्षमा करें, मुझे आपके सवाल का कोई विशिष्ट उत्तर नहीं मिला। कृपया इसे दोबारा लिखने की कोशिश करें, या हमारी सपोर्ट टीम से support@example.com पर संपर्क करें।"
            return {"answer": fallback, "score": best_score, "matched": None, "language": language}
        
        answer = self.df.iloc[best_idx]["answer"]
        matched_q = self.df.iloc[best_idx]["question"]
        return {"answer": answer, "score": best_score, "matched": matched_q, "language": language}
    
    def reload_faqs(self):
        self.df = load_faqs_from_db()
        self.df["processed_question"] = self.df.apply(lambda row: self.preprocessor.preprocess(row["question"], row.get("language", "en")), axis=1)
        self.tfidf_matrix = self.vectorizer.fit_transform(self.df["processed_question"])

def render_analytics_dashboard():
    st.header("📊 Analytics Dashboard")
    st.markdown("---")
    
    all_chats = get_all_chat_history()
    faq_usage = get_faq_usage_stats()
    daily_stats = get_daily_stats(30)
    hourly_dist = get_hourly_distribution()
    unanswered = get_unanswered_queries()
    feedback_df = get_feedback_stats()
    
    st.subheader("📈 Key Metrics")
    kpi_cols = st.columns(4)
    
    total_queries = len(all_chats)
    answered_queries = len(all_chats[all_chats["matched_question"].notna()]) if not all_chats.empty else 0
    unanswered_count = len(all_chats[all_chats["matched_question"].isna()]) if not all_chats.empty else 0
    avg_confidence = all_chats["confidence_score"].mean() if not all_chats.empty and len(all_chats) > 0 else 0
    
    with kpi_cols[0]:
        st.metric("Total Queries", total_queries)
    with kpi_cols[1]:
        st.metric("Answered", answered_queries)
    with kpi_cols[2]:
        st.metric("Unanswered", unanswered_count)
    with kpi_cols[3]:
        st.metric("Avg Confidence", f"{avg_confidence:.1%}")
    
    st.markdown("---")
    
    chart_cols = st.columns(2)
    
    with chart_cols[0]:
        st.subheader("📊 FAQ Usage (Top 10)")
        if not faq_usage.empty:
            top_faqs = faq_usage.head(10)
            fig = px.bar(
                top_faqs,
                x="usage_count",
                y="matched_question",
                orientation="h",
                color="usage_count",
                color_continuous_scale="Blues",
                labels={"matched_question": "FAQ Question", "usage_count": "Times Asked"}
            )
            fig.update_layout(height=400, yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No FAQ usage data yet. Start chatting!")
    
    with chart_cols[1]:
        st.subheader("🌍 Language Distribution")
        if not all_chats.empty:
            lang_counts = all_chats["language"].value_counts().reset_index()
            lang_counts.columns = ["language", "count"]
            lang_map = {"en": "English", "hi": "Hindi"}
            lang_counts["language"] = lang_counts["language"].map(lang_map).fillna(lang_counts["language"])
            fig = px.pie(
                lang_counts,
                values="count",
                names="language",
                color_discrete_sequence=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No language data yet.")
    
    chart_cols2 = st.columns(2)
    
    with chart_cols2[0]:
        st.subheader("📅 Daily Query Trends (Last 30 Days)")
        if not daily_stats.empty:
            daily_stats["date"] = pd.to_datetime(daily_stats["date"])
            fig = px.line(
                daily_stats,
                x="date",
                y="query_count",
                color="language",
                markers=True,
                labels={"date": "Date", "query_count": "Number of Queries", "language": "Language"}
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No daily data yet.")
    
    with chart_cols2[1]:
        st.subheader("⏰ Hourly Activity Pattern")
        if not hourly_dist.empty:
            hourly_dist["hour"] = hourly_dist["hour"].astype(int)
            hourly_dist["hour_label"] = hourly_dist["hour"].apply(lambda x: f"{x:02d}:00")
            fig = px.bar(
                hourly_dist,
                x="hour_label",
                y="count",
                color="count",
                color_continuous_scale="Viridis",
                labels={"hour_label": "Hour of Day", "count": "Queries"}
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hourly data yet.")
    
    st.markdown("---")
    
    st.subheader("🎯 Confidence Score Distribution")
    if not all_chats.empty:
        answered_chats = all_chats[all_chats["confidence_score"] > 0]
        if not answered_chats.empty:
            fig = px.histogram(
                answered_chats,
                x="confidence_score",
                nbins=20,
                color_discrete_sequence=["#1f77b4"],
                labels={"confidence_score": "Confidence Score", "count": "Frequency"}
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No confidence score data yet.")
    else:
        st.info("No data yet.")
    
    st.markdown("---")
    
    st.subheader("❓ Unanswered Queries (Needs New FAQs)")
    if not unanswered.empty:
        st.dataframe(unanswered[["user_query", "timestamp", "language"]], use_container_width=True)
        st.info(f"💡 Consider adding {len(unanswered)} new FAQs to improve coverage!")
    else:
        st.success("Great! All queries have been answered so far.")
    
    st.markdown("---")
    
    st.subheader("⭐ User Feedback Ratings")
    if not feedback_df.empty:
        rating_counts = feedback_df["rating"].value_counts().sort_index().reset_index()
        rating_counts.columns = ["rating", "count"]
        fig = px.bar(
            rating_counts,
            x="rating",
            y="count",
            color="rating",
            color_continuous_scale="RdYlGn",
            labels={"rating": "Star Rating", "count": "Number of Ratings"}
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
        
        avg_rating = feedback_df["rating"].mean()
        st.metric("Average Rating", f"{avg_rating:.1f} / 5.0")
    else:
        st.info("No feedback data yet. Users can rate responses with stars!")
    
    st.markdown("---")
    
    st.subheader("📥 Export Data")
    export_cols = st.columns(3)
    with export_cols[0]:
        if not all_chats.empty:
            csv = all_chats.to_csv(index=False)
            st.download_button("Download Chat History CSV", csv, "chat_history.csv", "text/csv")
    with export_cols[1]:
        if not faq_usage.empty:
            csv = faq_usage.to_csv(index=False)
            st.download_button("Download FAQ Usage CSV", csv, "faq_usage.csv", "text/csv")
    with export_cols[2]:
        if not feedback_df.empty:
            csv = feedback_df.to_csv(index=False)
            st.download_button("Download Feedback CSV", csv, "feedback.csv", "text/csv")

st.set_page_config(
    page_title="Enhanced FAQ Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: bold; color: #1f77b4; text-align: center; margin-bottom: 0.5rem; }
    .sub-header { font-size: 1rem; color: #666; text-align: center; margin-bottom: 2rem; }
    .confidence-high { color: #28a745; font-weight: bold; }
    .confidence-medium { color: #ffc107; font-weight: bold; }
    .confidence-low { color: #dc3545; font-weight: bold; }
    .feature-badge { display: inline-block; padding: 4px 12px; border-radius: 12px; font-size: 0.8rem; margin: 2px; }
    .db-badge { background-color: #e8f5e9; color: #388e3c; border: 1px solid #388e3c; }
    .lang-badge { background-color: #f3e5f5; color: #7b1fa2; border: 1px solid #7b1fa2; }
    .analytics-badge { background-color: #e1f5fe; color: #0277bd; border: 1px solid #0277bd; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">🤖 Enhanced FAQ Support Chatbot</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Multi-language 🌐 | Database 💾 | Analytics 📊</div>', unsafe_allow_html=True)

cols = st.columns(3)
with cols[0]:
    st.markdown('<span class="feature-badge lang-badge">🌐 Multi-language (EN/HI)</span>', unsafe_allow_html=True)
with cols[1]:
    st.markdown('<span class="feature-badge db-badge">🗂 SQLite Database</span>', unsafe_allow_html=True)
with cols[2]:
    st.markdown('<span class="feature-badge analytics-badge">📊 Analytics Dashboard</span>', unsafe_allow_html=True)

st.divider()

df = load_faqs_from_db()
df["processed_question"] = df.apply(lambda row: preprocessor.preprocess(row["question"], row.get("language", "en")), axis=1)

@st.cache_resource
def load_chatbot():
    return FAQChatbot(df, preprocessor)

bot = load_chatbot()

if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_language" not in st.session_state:
    st.session_state.current_language = "en"

tab1, tab2 = st.tabs(["💬 Chat", "📊 Analytics Dashboard"])

with tab1:
    with st.sidebar:
        st.header("⚙️ Settings")
        
        st.subheader("🌐 Language")
        lang_options = {"en": "🇺🇸 English", "hi": "🇮🇳 Hindi (हिन्दी)", "auto": "🔍 Auto-detect"}
        selected_lang = st.selectbox("Select language:", options=list(lang_options.keys()), format_func=lambda x: lang_options[x], index=0)
        st.session_state.current_language = selected_lang
        
        st.divider()
        
        st.subheader("🗂 FAQ Management")
        
        with st.expander("➕ Add New FAQ"):
            new_question = st.text_input("Question:")
            new_answer = st.text_area("Answer:", height=100)
            new_category = st.selectbox("Category:", ["general", "account", "payment", "shipping", "support", "security"])
            new_lang = st.selectbox("Language:", ["en", "hi"])
            
            if st.button("Add FAQ", use_container_width=True):
                if new_question and new_answer:
                    success = add_faq_to_db(new_question, new_answer, new_category, new_lang)
                    if success:
                        bot.reload_faqs()
                        st.success("FAQ added successfully!")
                        st.rerun()
                    else:
                        st.error("This question already exists!")
                else:
                    st.warning("Please fill in both question and answer.")
        
        with st.expander("📋 View/Delete FAQs"):
            faqs_df = load_faqs_from_db()
            for _, row in faqs_df.iterrows():
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.write(f"**{row['question']}** ({row['language']})")
                with col2:
                    if st.button("🗑️", key=f"del_{row['id']}"):
                        delete_faq_from_db(row["id"])
                        bot.reload_faqs()
                        st.rerun()
        
        st.divider()
        
        st.subheader("📜 Chat History")
        if st.button("View History", use_container_width=True):
            history_df = get_chat_history(20)
            if not history_df.empty:
                st.dataframe(history_df[["user_query", "bot_response", "confidence_score", "timestamp"]], use_container_width=True)
            else:
                st.info("No chat history yet.")
        
        st.divider()
        
        st.subheader("📋 Available FAQs")
        faqs_df = load_faqs_from_db()
        for i, (_, row) in enumerate(faqs_df.iterrows(), 1):
            lang_flag = "🇮🇳" if row["language"] == "hi" else "🇺🇸"
            st.write(f"{i}. {lang_flag} {row['question']}")
    
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("matched"):
                score = message.get("score", 0)
                if score >= 0.5:
                    color_class = "confidence-high"
                    label = "High"
                elif score >= 0.35:
                    color_class = "confidence-medium"
                    label = "Medium"
                else:
                    color_class = "confidence-low"
                    label = "Low"
                
                lang_badge = "🇮🇳 HI" if message.get("language") == "hi" else "🇺🇸 EN"
                st.caption(f"Matched: \"{message['matched']}\" | Confidence: <span class='{color_class}'>{label} ({score:.1%})</span> | Language: {lang_badge}", unsafe_allow_html=True)
            
            if message["role"] == "assistant" and message.get("chat_id"):
                fb_cols = st.columns(5)
                for i in range(1, 6):
                    with fb_cols[i-1]:
                        if st.button(f"⭐{i}", key=f"fb_{message['chat_id']}_{i}"):
                            add_feedback(message["chat_id"], i)
                            st.toast(f"Thanks for your {i}-star rating!")
    
    prompt = st.chat_input("Ask me anything...", key="chat_input")
    
    if prompt:
        detected_lang = selected_lang
        if selected_lang == "auto":
            detected_lang = translator.detect_language(prompt)
        
        query_for_processing = prompt
        if detected_lang != "en":
            query_for_processing = translator.translate_to_english(prompt, detected_lang)
        
        st.session_state.messages.append({"role": "user", "content": prompt, "language": detected_lang})
        
        with st.chat_message("user"):
            st.markdown(prompt)
            if detected_lang != "en":
                st.caption(f"Detected language: {detected_lang.upper()}")
        
        result = bot.get_response(query_for_processing, language=detected_lang)
        answer = result["answer"]
        score = result["score"]
        matched = result["matched"]
        response_lang = result["language"]
        
        if detected_lang != "en" and response_lang == "en":
            answer = translator.translate_from_english(answer, detected_lang)
        
        chat_id = log_chat(prompt, answer, matched, score, detected_lang)
        
        msg_data = {"role": "assistant", "content": answer, "score": score, "language": response_lang, "chat_id": chat_id}
        if matched:
            msg_data["matched"] = matched
        st.session_state.messages.append(msg_data)
        
        with st.chat_message("assistant"):
            st.markdown(answer)
            if matched:
                if score >= 0.5:
                    color_class = "confidence-high"
                    label = "High"
                elif score >= 0.35:
                    color_class = "confidence-medium"
                    label = "Medium"
                else:
                    color_class = "confidence-low"
                    label = "Low"
                
                lang_badge = "🇮🇳 HI" if response_lang == "hi" else "🇺🇸 EN"
                st.caption(f"Matched: \"{matched}\" | Confidence: <span class='{color_class}'>{label} ({score:.1%})</span> | Language: {lang_badge}", unsafe_allow_html=True)
            
            fb_cols = st.columns(5)
            for i in range(1, 6):
                with fb_cols[i-1]:
                    if st.button(f"⭐{i}", key=f"fb_new_{chat_id}_{i}"):
                        add_feedback(chat_id, i)
                        st.toast(f"Thanks for your {i}-star rating!")
    
    if st.session_state.messages:
        if st.button("🗑️ Clear Chat", type="secondary"):
            st.session_state.messages = []
            st.rerun()

with tab2:
    render_analytics_dashboard()

st.divider()
st.caption("Built with ❤️ using Streamlit | TF-IDF + Cosine Similarity | SQLite Database | Plotly Analytics")
