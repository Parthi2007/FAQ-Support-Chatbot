# 🤖 Enhanced FAQ Support Chatbot

An intelligent AI-powered FAQ chatbot built using Natural Language Processing (NLP) techniques with multi-language support, SQLite database integration, and a comprehensive analytics dashboard. The chatbot matches user questions with the most similar FAQ using TF-IDF vectorization and cosine similarity, then returns the best-matching answer.

---

## 📋 Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Usage](#usage)
- [How It Works](#how-it-works)
- [Analytics Dashboard](#analytics-dashboard)
- [Database Schema](#database-schema)
- [Project Structure](#project-structure)
- [Screenshots](#screenshots)
- [Future Enhancements](#future-enhancements)

---

## ✨ Features

### 🤖 Core Chatbot Features

- 💬 Interactive Chat Interface
- 🧠 NLP-based FAQ Matching
- ⚡ Real-time Responses
- 📜 Chat History Support
- 🎯 TF-IDF Vectorization
- 🔍 Cosine Similarity Matching
- 🚫 Smart Fallback Response System
- 📚 Dynamic FAQ Management

---

### 🌐 Multi-Language Support

- English and Hindi language support
- Auto language detection
- Language-specific preprocessing
- Cross-language query handling

---

### 🗂 Database Integration

- SQLite database for persistent storage
- Dynamic FAQ add/delete functionality
- Chat history logging
- User feedback system
- Persistent conversation storage

---

### 📊 Analytics Dashboard

- Real-time KPIs
- FAQ usage statistics
- Language distribution charts
- Daily query trends
- Confidence score analysis
- Unanswered query tracking
- Feedback analytics
- CSV export support

---

## 🛠️ Tech Stack

| Technology | Purpose |
|------------|---------|
| **Python** | Core programming language |
| **Streamlit** | Web-based chat UI |
| **Scikit-learn** | TF-IDF vectorization & cosine similarity |
| **Pandas** | Data manipulation and analytics |
| **NumPy** | Numerical computations |
| **Plotly** | Interactive charts and dashboards |
| **SQLite** | Database storage |
| **Googletrans** | Multi-language translation support |

---

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

---

### Step 1: Clone the Repository

```bash
git clone https://github.com/Parthi2007/CodeAlpha_FAQChatbot.git
```

---

### Step 2: Move into the Project Folder

```bash
cd CodeAlpha_FAQChatbot
```

---

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:

```bash
pip install streamlit scikit-learn pandas numpy plotly googletrans==4.0.0-rc1
```

---

## ▶ Run the Application

```bash
streamlit run app_final.py
```

The application will open automatically in your browser at:

```bash
http://localhost:8501
```

---

## 💬 Usage

### Chat Interface

1. Select language from the sidebar:
   - English
   - Hindi
   - Auto-detect

2. Enter your question in the chat box.

3. The chatbot will:
   - Detect the language
   - Match the most relevant FAQ
   - Display confidence score
   - Return the best answer

---

### FAQ Management

- Add new FAQs dynamically
- Delete existing FAQs
- Store FAQs permanently in SQLite database

---

### Analytics Dashboard

The dashboard provides:
- Query statistics
- FAQ usage analysis
- Confidence score trends
- User language analytics
- Feedback ratings

---

## 🔧 How It Works

### 1. FAQ Data Collection

The chatbot stores FAQs in a SQLite database covering:
- AI
- Technology
- Payments
- Security
- Account Support
- General Queries

---

### 2. Text Preprocessing

The chatbot preprocesses text using NLP techniques:

- Lowercasing
- Punctuation removal
- Tokenization
- Stopword removal
- Language filtering

---

### 3. TF-IDF Vectorization

Text data is converted into numerical vectors using TF-IDF for semantic comparison.

---

### 4. Cosine Similarity Matching

```python
similarity = cosine_similarity(user_query_vector, faq_vectors)
```

The chatbot finds the FAQ with the highest similarity score.

---

### 5. Multi-Language Support

- Detect user language
- Translate queries if required
- Process using NLP engine
- Return response in appropriate language

---

### 6. Database Logging

Every interaction stores:
- User query
- Bot response
- Confidence score
- Matched FAQ
- Language
- Timestamp

---

## 📊 Analytics Dashboard

| Metric | Description |
|--------|-------------|
| 📈 Total Queries | Overall chatbot usage |
| 🎯 Average Confidence | Matching quality |
| 🌐 Language Distribution | User language analytics |
| 📅 Daily Trends | Usage over time |
| ❓ Unanswered Queries | FAQ coverage gaps |
| ⭐ Feedback Ratings | User satisfaction |

---

## 🗄️ Database Schema

### Table: `faqs`

| Column | Description |
|--------|-------------|
| id | FAQ ID |
| question | FAQ question |
| answer | FAQ answer |
| category | FAQ category |
| language | Language code |
| created_at | Creation timestamp |

---

### Table: `chat_history`

| Column | Description |
|--------|-------------|
| id | Chat ID |
| user_query | User question |
| bot_response | Bot reply |
| confidence_score | Matching confidence |
| language | Query language |
| timestamp | Interaction timestamp |

---

### Table: `feedback`

| Column | Description |
|--------|-------------|
| id | Feedback ID |
| rating | User rating |
| comment | Optional feedback |
| timestamp | Feedback timestamp |

---

## 📁 Project Structure

```bash
CodeAlpha_FAQChatbot/
│
├── app_final.py
├── faq_chatbot.db
├── requirements.txt
├── README.md
│
├── screenshots/
│
└── exported_data/
```