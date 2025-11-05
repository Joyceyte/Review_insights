# app.py — Everlab x Stratford SH Branding
import streamlit as st
import pandas as pd
from openai import OpenAI
from collections import Counter
import matplotlib.pyplot as plt
import json

# ---------------------------------
# CONFIGURATION
# ---------------------------------
st.set_page_config(
    page_title="Everlab Review Sentiment",
    page_icon="💬",
    layout="wide"
)

# Custom CSS for Everlab x Stratford SH look
st.markdown("""
    <style>
        /* Global layout */
        .block-container {
            max-width: 1200px;
            padding: 2rem 3rem;
        }

        /* Fonts & headings */
        html, body, [class*="css"]  {
            font-family: 'Inter', sans-serif;
            color: #1A1B1E;
            background-color: #F8FAFC;
        }
        h1, h2, h3 {
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.02em;
        }
        h1 {
            font-size: 2.2rem;
            border-bottom: 3px solid #06B6D4;
            padding-bottom: 0.3rem;
        }

        /* Buttons */
        .stButton>button {
            background: linear-gradient(90deg, #0F172A, #06B6D4);
            color: white !important;
            border-radius: 8px;
            font-weight: 600;
            transition: all 0.3s ease;
        }
        .stButton>button:hover {
            background: linear-gradient(90deg, #06B6D4, #0F172A);
            transform: translateY(-2px);
        }

        /* Tables */
        .dataframe {
            border-radius: 8px;
            overflow: hidden;
            border: 1px solid #E2E8F0;
        }

        /* Metrics styling */
        div[data-testid="stMetricValue"] {
            color: #06B6D4;
        }

        /* Upload box */
        section[data-testid="stFileUploader"] {
            background: #FFFFFF;
            padding: 1.5rem;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }

        /* Subheaders */
        .stMarkdown h2 {
            margin-top: 2rem;
        }

        /* Divider */
        hr {
            border: none;
            height: 1px;
            background-color: #E2E8F0;
            margin: 2rem 0;
        }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------
# OPENAI CONFIG
# ---------------------------------
# Initialize OpenAI client with API key from Streamlit secrets
try:
    api_key = st.secrets["OPENAI_API_KEY"]
    client = OpenAI(api_key=api_key)
except KeyError:
    st.error("⚠️ OPENAI_API_KEY not found in Streamlit secrets. Please add it to `.streamlit/secrets.toml`")
    st.stop()
except Exception as e:
    st.error(f"⚠️ Error loading API key: {e}")
    st.stop()

# ---------------------------------
# DATA HANDLING
# ---------------------------------
CSV_FILE = "reviews_demo.csv"

try:
    df = pd.read_csv(CSV_FILE)
except FileNotFoundError:
    df = pd.DataFrame(columns=[
        "Customer", "Review", "Overall Sentiment", "Sentiment Score",
        "Positive Keywords", "Negative Keywords"
    ])

# ---------------------------------
# UTILITIES
# ---------------------------------
def analyze_review(review_text):
    """Analyze sentiment and extract key terms via OpenAI."""
    prompt = f"""
    Analyze the following customer review and return ONLY a valid JSON object:
    {review_text}

    Required JSON schema (<= 5 items per list):
    {{
      "overall_sentiment": "positive | neutral | negative",
      "sentiment_score": 1-5,
      "positive_keywords": [
        "thorough consultations", "professional staff", ...
      ],
      "negative_keywords": [
        "slow response", "unclear pricing", ...
      ]
    }}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You output JSON only — no commentary, no markdown."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    content = response.choices[0].message.content or ""
    try:
        return json.loads(content)
    except Exception as e:
        st.error(f"Error parsing API response: {e}")
        return None


def save_review(row):
    """Save each processed review."""
    global df
    if isinstance(row.get("Positive Keywords"), list):
        row["Positive Keywords"] = json.dumps(row["Positive Keywords"])
    if isinstance(row.get("Negative Keywords"), list):
        row["Negative Keywords"] = json.dumps(row["Negative Keywords"])
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(CSV_FILE, index=False)


def calculate_summary(df):
    """Aggregate keyword trends and sentiment scores."""
    pos, neg = Counter(), Counter()
    for col, counter in [("Positive Keywords", pos), ("Negative Keywords", neg)]:
        for k in df[col].dropna():
            try:
                lst = json.loads(k) if isinstance(k, str) else k
                counter.update(lst)
            except Exception:
                pass
    avg_score = round(df['Sentiment Score'].mean(), 2) if len(df) > 0 else 0
    return pos.most_common(5), neg.most_common(5), avg_score

# ---------------------------------
# FRONT END
# ---------------------------------
st.title("Everlab Review Sentiment")

st.markdown("""
Gain insights from qualitative feedback at scale.
""")

# --- Upload ---
st.subheader("📁 Bulk Upload Reviews")
uploaded_file = st.file_uploader("Upload CSV file (must include Customer & Review columns)", type=["csv"])

if uploaded_file:
    try:
        upload_df = pd.read_csv(uploaded_file)
        if 'Customer' not in upload_df.columns or 'Review' not in upload_df.columns:
            st.warning("Detected missing columns. Using first two columns instead.")
            upload_df.columns = ['Customer', 'Review'] + list(upload_df.columns[2:])
        st.success(f"✅ Loaded {len(upload_df)} reviews.")
        st.dataframe(upload_df.head(), use_container_width=True)
    except Exception as e:
        st.error(f"Upload failed: {e}")
        upload_df = None

    if st.button("Analyze Reviews", use_container_width=True):
        progress = st.progress(0)
        results = []
        for i, row in upload_df.iterrows():
            res = analyze_review(str(row['Review']))
            if res:
                results.append({
                    "Customer": row['Customer'],
                    "Review": row['Review'],
                    "Overall Sentiment": res["overall_sentiment"],
                    "Sentiment Score": res["sentiment_score"],
                    "Positive Keywords": res["positive_keywords"],
                    "Negative Keywords": res["negative_keywords"]
                })
            progress.progress((i + 1) / len(upload_df))
        if results:
            for r in results:
                save_review(r)
            st.session_state['reviews_analyzed'] = True
            st.success(f"🎉 Analyzed and saved {len(results)} reviews.")
            st.rerun()
        else:
            st.warning("No reviews processed successfully.")

# --- Insights ---
# Only show insights if reviews were analyzed in this session
if st.session_state.get('reviews_analyzed', False):
    # Reload dataframe from CSV to ensure fresh data
    try:
        df = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        df = pd.DataFrame(columns=[
            "Customer", "Review", "Overall Sentiment", "Sentiment Score",
            "Positive Keywords", "Negative Keywords"
        ])

    if len(df) > 0 and "Overall Sentiment" in df.columns and not df["Overall Sentiment"].isna().all():
        st.subheader("📊 Sentiment Insights")
        
        pos_top, neg_top, avg_score = calculate_summary(df)
        summary = pd.DataFrame({
            "Top Positive Feedback": [k for k, _ in pos_top],
            "Top Negative Feedback": [k for k, _ in neg_top],
        })
        
        col1, col2 = st.columns([1, 1])
        with col1:
            st.metric("Average Experience Score", avg_score)
        with col2:
            st.write("")
        
        st.table(summary)
        
        st.markdown("<hr>", unsafe_allow_html=True)

