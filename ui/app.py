"""Streamlit UI for the SEO Article Generator."""

import json
import time
from datetime import datetime

import httpx
import plotly.graph_objects as go
import streamlit as st
import os

# Configuration - Use environment variable, no secrets file needed
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000/api/v1")

# Page configuration
st.set_page_config(
    page_title="SEO Article Generator",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    /* Main theme colors */
    :root {
        --primary: #6366f1;
        --primary-dark: #4f46e5;
        --success: #10b981;
        --warning: #f59e0b;
        --error: #ef4444;
        --bg-dark: #1e1e2e;
        --bg-card: #27273a;
        --text-primary: #e2e8f0;
        --text-secondary: #94a3b8;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
        padding: 2rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        text-align: center;
    }
    
    .main-header h1 {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.1rem;
        margin-top: 0.5rem;
    }
    
    /* Card styling */
    .metric-card {
        background: linear-gradient(145deg, #27273a 0%, #1e1e2e 100%);
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(99, 102, 241, 0.15);
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #6366f1;
    }
    
    .metric-label {
        color: #94a3b8;
        font-size: 0.9rem;
        margin-top: 0.5rem;
    }
    
    /* Status badges */
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.875rem;
        font-weight: 500;
    }
    
    .status-running {
        background: rgba(99, 102, 241, 0.2);
        color: #818cf8;
        border: 1px solid rgba(99, 102, 241, 0.3);
    }
    
    .status-completed {
        background: rgba(16, 185, 129, 0.2);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    
    .status-failed {
        background: rgba(239, 68, 68, 0.2);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
    
    .status-pending {
        background: rgba(245, 158, 11, 0.2);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.3);
    }
    
    /* Article content styling */
    .article-preview {
        background: #1a1a2e;
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 12px;
        padding: 2rem;
        max-height: 600px;
        overflow-y: auto;
    }
    
    .article-preview h1 {
        color: #e2e8f0;
        border-bottom: 2px solid #6366f1;
        padding-bottom: 0.5rem;
    }
    
    .article-preview h2 {
        color: #c7d2fe;
        margin-top: 1.5rem;
    }
    
    .article-preview h3 {
        color: #a5b4fc;
    }
    
    .article-preview p {
        color: #94a3b8;
        line-height: 1.7;
    }
    
    .article-preview ul, .article-preview ol {
        color: #94a3b8;
    }
    
    /* Sidebar styling */
    .sidebar .sidebar-content {
        background: #1e1e2e;
    }
    
    /* Link cards */
    .link-card {
        background: rgba(99, 102, 241, 0.1);
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }
    
    .link-card h4 {
        color: #818cf8;
        margin: 0 0 0.5rem 0;
        font-size: 0.95rem;
    }
    
    .link-card p {
        color: #94a3b8;
        margin: 0;
        font-size: 0.85rem;
    }
    
    /* FAQ styling */
    .faq-item {
        background: rgba(139, 92, 246, 0.1);
        border-left: 3px solid #8b5cf6;
        padding: 1rem;
        margin-bottom: 1rem;
        border-radius: 0 8px 8px 0;
    }
    
    .faq-question {
        color: #c4b5fd;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    
    .faq-answer {
        color: #94a3b8;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        font-weight: 600;
        border-radius: 8px;
        transition: all 0.2s;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.4);
    }
    
    /* Input styling */
    .stTextInput > div > div > input {
        background: #27273a;
        border: 1px solid rgba(99, 102, 241, 0.3);
        color: #e2e8f0;
    }
    
    .stTextArea > div > div > textarea {
        background: #27273a;
        border: 1px solid rgba(99, 102, 241, 0.3);
        color: #e2e8f0;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


def get_status_badge(status: str) -> str:
    """Generate HTML for status badge."""
    return f'<span class="status-badge status-{status}">{status.upper()}</span>'


def create_seo_score_gauge(score: float) -> go.Figure:
    """Create a gauge chart for SEO score."""
    color = "#10b981" if score >= 70 else "#f59e0b" if score >= 50 else "#ef4444"
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        gauge={
            'axis': {'range': [0, 100], 'tickcolor': "#94a3b8"},
            'bar': {'color': color},
            'bgcolor': "#27273a",
            'bordercolor': "#27273a",
            'steps': [
                {'range': [0, 50], 'color': "rgba(239, 68, 68, 0.2)"},
                {'range': [50, 70], 'color': "rgba(245, 158, 11, 0.2)"},
                {'range': [70, 100], 'color': "rgba(16, 185, 129, 0.2)"},
            ],
        },
        number={'font': {'color': "#e2e8f0", 'size': 40}},
    ))
    
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={'color': "#94a3b8"},
        height=250,
        margin=dict(l=20, r=20, t=40, b=20),
    )
    
    return fig


def api_request(method: str, endpoint: str, **kwargs) -> dict:
    """Make API request with error handling."""
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.request(method, f"{API_BASE_URL}{endpoint}", **kwargs)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        st.error(f"API Error: {e.response.status_code} - {e.response.text}")
        return None
    except httpx.RequestError as e:
        st.error(f"Connection Error: {str(e)}")
        return None


def render_header():
    """Render the main header."""
    st.markdown("""
    <div class="main-header">
        <h1>✍️ SEO Article Generator</h1>
        <p>Generate high-quality, SEO-optimized articles powered by AI</p>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """Render the sidebar with navigation and settings."""
    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        
        page = st.radio(
            "Select Page",
            ["🆕 Generate Article", "📋 View Jobs", "📖 About"],
            label_visibility="collapsed",
        )
        
        st.markdown("---")
        
        st.markdown("## ⚙️ Settings")
        st.text_input(
            "API URL",
            value=API_BASE_URL,
            key="api_url",
            help="Backend API URL",
        )
        
        st.markdown("---")
        
        # Health check
        st.markdown("## 🔌 API Status")
        if st.button("Check Connection"):
            result = api_request("GET", "/health")
            if result:
                st.success(f"✅ Connected - v{result.get('version', '?')}")
            else:
                st.error("❌ Connection Failed")
        
        return page


def render_generate_page():
    """Render the article generation page."""
    st.markdown("## 🆕 Generate New Article")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        topic = st.text_area(
            "📝 Enter Your Topic",
            placeholder="e.g., best productivity tools for remote teams",
            height=100,
            help="Enter the main topic or keyword for your article",
        )
    
    with col2:
        word_count = st.slider(
            "📏 Target Word Count",
            min_value=500,
            max_value=5000,
            value=1500,
            step=100,
        )
        
        language = st.selectbox(
            "🌐 Language",
            options=["en", "es", "fr", "de", "it", "pt"],
            format_func=lambda x: {
                "en": "English",
                "es": "Spanish",
                "fr": "French",
                "de": "German",
                "it": "Italian",
                "pt": "Portuguese",
            }.get(x, x),
        )
    
    if st.button("🚀 Generate Article", use_container_width=True):
        if not topic or len(topic) < 3:
            st.warning("Please enter a topic with at least 3 characters")
            return
        
        with st.spinner("Creating article generation job..."):
            result = api_request(
                "POST",
                "/articles",
                json={
                    "topic": topic,
                    "target_word_count": word_count,
                    "language": language,
                },
            )
        
        if result:
            st.success(f"✅ Job created! ID: `{result['job_id']}`")
            st.session_state["current_job_id"] = result["job_id"]
            st.rerun()
    
    # Show current job if exists
    if "current_job_id" in st.session_state:
        render_job_status(st.session_state["current_job_id"])


def render_job_status(job_id: str):
    """Render job status and results."""
    st.markdown("---")
    st.markdown(f"### 📊 Job Status: `{job_id}`")
    
    result = api_request("GET", f"/articles/{job_id}")
    
    if not result:
        return
    
    status = result.get("status", "unknown")
    
    # Status display
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Status</div>
            {get_status_badge(status)}
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        created = result.get("created_at", "N/A")
        if created and created != "N/A":
            created = datetime.fromisoformat(created.replace("Z", "+00:00")).strftime("%H:%M:%S")
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{created}</div>
            <div class="metric-label">Created At</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{result.get('topic', 'N/A')[:30]}...</div>
            <div class="metric-label">Topic</div>
        </div>
        """, unsafe_allow_html=True)
    
    # Auto-refresh for running jobs
    if status == "running":
        st.info("⏳ Article is being generated... Auto-refreshing every 5 seconds.")
        time.sleep(5)
        st.rerun()
    
    elif status == "failed":
        st.error(f"❌ Job failed: {result.get('error', 'Unknown error')}")
        if st.button("🔄 Resume Job"):
            resume_result = api_request("POST", f"/articles/{job_id}/resume")
            if resume_result:
                st.success("Job resumed!")
                st.rerun()
    
    elif status == "completed":
        render_article_result(result)


def render_article_result(result: dict):
    """Render the completed article with all metadata."""
    article = result.get("article")
    
    if not article:
        st.warning("Article data not available")
        return
    
    st.markdown("---")
    
    # Tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📄 Article", "📊 SEO Analysis", "🔗 Links", "❓ FAQ", "📋 Raw Data"
    ])
    
    with tab1:
        render_article_content(article)
    
    with tab2:
        render_seo_analysis(article)
    
    with tab3:
        render_links(article)
    
    with tab4:
        render_faq(article)
    
    with tab5:
        st.json(article)


def render_article_content(article: dict):
    """Render the article content."""
    st.markdown("### 📄 Generated Article")
    
    # Meta info
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Title:** {article.get('title', 'N/A')}")
    with col2:
        st.markdown(f"**Word Count:** {article.get('word_count', 0):,}")
    
    st.markdown(f"**Meta Description:** {article.get('meta_description', 'N/A')}")
    
    st.markdown("---")
    
    # Article content
    content = article.get("content", "")
    st.markdown(f"""
    <div class="article-preview">
        {content}
    </div>
    """, unsafe_allow_html=True)
    
    # Download button
    st.download_button(
        label="📥 Download Article (HTML)",
        data=content,
        file_name="article.html",
        mime="text/html",
    )


def render_seo_analysis(article: dict):
    """Render SEO analysis and scores."""
    st.markdown("### 📊 SEO Analysis")
    
    seo_score = article.get("seo_score", {})
    keyword_analysis = article.get("keyword_analysis", {})
    
    # Score gauges
    col1, col2 = st.columns(2)
    
    with col1:
        overall = seo_score.get("overall", 0)
        fig = create_seo_score_gauge(overall)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("<p style='text-align: center; color: #94a3b8;'>Overall SEO Score</p>", unsafe_allow_html=True)
    
    with col2:
        # Individual scores
        scores = [
            ("Keyword", seo_score.get("keyword_score", 0)),
            ("Structure", seo_score.get("structure_score", 0)),
            ("Readability", seo_score.get("readability_score", 0)),
            ("Meta Tags", seo_score.get("meta_score", 0)),
        ]
        
        for label, score in scores:
            color = "#10b981" if score >= 70 else "#f59e0b" if score >= 50 else "#ef4444"
            st.markdown(f"""
            <div style="margin-bottom: 0.5rem;">
                <span style="color: #94a3b8;">{label}:</span>
                <span style="color: {color}; font-weight: 600;">{score:.0f}%</span>
                <div style="background: #27273a; border-radius: 4px; height: 8px; margin-top: 4px;">
                    <div style="background: {color}; width: {score}%; height: 100%; border-radius: 4px;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Keyword analysis
    st.markdown("### 🔑 Keyword Analysis")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="font-size: 1rem;">{keyword_analysis.get('primary_keyword', 'N/A')}</div>
            <div class="metric-label">Primary Keyword</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{keyword_analysis.get('keyword_density', 0):.1f}%</div>
            <div class="metric-label">Keyword Density</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{keyword_analysis.get('keyword_occurrences', 0)}</div>
            <div class="metric-label">Occurrences</div>
        </div>
        """, unsafe_allow_html=True)
    
    # Secondary keywords
    secondary = keyword_analysis.get("secondary_keywords", [])
    if secondary:
        st.markdown("**Secondary Keywords:**")
        st.markdown(" • ".join([f"`{kw}`" for kw in secondary]))


def render_links(article: dict):
    """Render internal and external link suggestions."""
    st.markdown("### 🔗 Link Suggestions")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏠 Internal Links")
        internal_links = article.get("internal_links", [])
        
        if not internal_links:
            st.info("No internal link suggestions")
        else:
            for link in internal_links:
                st.markdown(f"""
                <div class="link-card">
                    <h4>"{link.get('anchor_text', '')}"</h4>
                    <p><strong>Target:</strong> {link.get('suggested_target', '')}</p>
                    <p><strong>Context:</strong> {link.get('placement_context', '')}</p>
                </div>
                """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("#### 🌐 External References")
        external_refs = article.get("external_references", [])
        
        if not external_refs:
            st.info("No external reference suggestions")
        else:
            for ref in external_refs:
                st.markdown(f"""
                <div class="link-card">
                    <h4>{ref.get('title', 'Unknown')}</h4>
                    <p><strong>Type:</strong> {ref.get('source_type', '')}</p>
                    <p><strong>URL:</strong> <a href="{ref.get('url', '#')}" target="_blank">{ref.get('url', '')[:50]}...</a></p>
                    <p><strong>Use for:</strong> {ref.get('citation_context', '')}</p>
                </div>
                """, unsafe_allow_html=True)


def render_faq(article: dict):
    """Render FAQ section."""
    st.markdown("### ❓ FAQ Section")
    
    faq_section = article.get("faq_section", [])
    
    if not faq_section:
        st.info("No FAQ items generated")
        return
    
    for i, faq in enumerate(faq_section, 1):
        st.markdown(f"""
        <div class="faq-item">
            <div class="faq-question">Q{i}: {faq.get('question', '')}</div>
            <div class="faq-answer">{faq.get('answer', '')}</div>
        </div>
        """, unsafe_allow_html=True)


def render_jobs_page():
    """Render the jobs list page."""
    st.markdown("## 📋 Article Generation Jobs")
    
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            options=["all", "pending", "running", "completed", "failed"],
        )
    
    with col2:
        limit = st.number_input("Results", min_value=5, max_value=100, value=20)
    
    with col3:
        if st.button("🔄 Refresh"):
            st.rerun()
    
    # Fetch jobs
    params = {"limit": limit}
    if status_filter != "all":
        params["status"] = status_filter
    
    result = api_request("GET", "/articles", params=params)
    
    if not result:
        return
    
    jobs = result.get("jobs", [])
    total = result.get("total", 0)
    
    st.markdown(f"**Showing {len(jobs)} of {total} jobs**")
    
    if not jobs:
        st.info("No jobs found")
        return
    
    # Jobs table
    for job in jobs:
        with st.container():
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
            
            with col1:
                st.markdown(f"**{job.get('topic', 'N/A')[:50]}...**")
                st.caption(f"ID: `{job.get('job_id', 'N/A')}`")
            
            with col2:
                status = job.get("status", "unknown")
                st.markdown(get_status_badge(status), unsafe_allow_html=True)
            
            with col3:
                created = job.get("created_at", "N/A")
                if created and created != "N/A":
                    created = datetime.fromisoformat(created.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
                st.caption(f"Created: {created}")
            
            with col4:
                if st.button("View", key=f"view_{job.get('job_id')}"):
                    st.session_state["current_job_id"] = job.get("job_id")
                    st.session_state["page"] = "🆕 Generate Article"
                    st.rerun()
            
            st.markdown("---")


def render_about_page():
    """Render the about page."""
    st.markdown("## 📖 About SEO Article Generator")
    
    st.markdown("""
    ### What is this?
    
    The SEO Article Generator is an intelligent agent-based system that creates 
    high-quality, SEO-optimized articles. It uses:
    
    - **SerpAPI** to analyze what's ranking on search engines
    - **OpenAI GPT-4** to generate human-quality content
    - **LangGraph** for workflow orchestration and checkpointing
    
    ### How it works
    
    1. **SERP Analysis**: Fetches and analyzes the top 10 search results for your topic
    2. **Outline Generation**: Creates a structured outline based on what's ranking
    3. **Content Writing**: Generates full article content following SEO best practices
    4. **SEO Validation**: Scores the content and triggers revisions if needed
    5. **Output Assembly**: Compiles the final article with links and metadata
    
    ### Features
    
    - ✅ Keyword-optimized content
    - ✅ Proper heading hierarchy (H1, H2, H3)
    - ✅ Meta descriptions
    - ✅ Internal link suggestions
    - ✅ External reference recommendations
    - ✅ FAQ section generation
    - ✅ SEO quality scoring
    - ✅ Job persistence and resume capability
    
    ### Architecture
    """)
    
    st.code("""
    ┌─────────────────────────────────────────────────────────┐
    │                    Streamlit UI                         │
    └─────────────────────────┬───────────────────────────────┘
                              │
    ┌─────────────────────────▼───────────────────────────────┐
    │                    FastAPI Backend                      │
    └─────────────────────────┬───────────────────────────────┘
                              │
    ┌─────────────────────────▼───────────────────────────────┐
    │                  LangGraph Workflow                     │
    │  analyze_serp → generate_outline → write_content →     │
    │  validate_seo ⟲ → build_final_output                   │
    └─────────────────────────┬───────────────────────────────┘
                              │
    ┌─────────────────────────▼───────────────────────────────┐
    │          SerpAPI    │    OpenAI    │  In-Memory Store   │
    └─────────────────────────────────────────────────────────┘
    """, language="text")


def main():
    """Main application entry point."""
    render_header()
    page = render_sidebar()
    
    if page == "🆕 Generate Article":
        render_generate_page()
    elif page == "📋 View Jobs":
        render_jobs_page()
    elif page == "📖 About":
        render_about_page()


if __name__ == "__main__":
    main()
