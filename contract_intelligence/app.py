"""
Contract Intelligence Demo
AI-powered contract querying for energy industry agreements.

Built for NextEra Analytics interview presentation.
Usage: streamlit run app.py
"""

import os
import json
import re
from pathlib import Path
from typing import Optional

import streamlit as st

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

APP_TITLE = "Contract Intelligence"
APP_SUBTITLE = "AI-Powered Contract Analysis for Energy Industry"
SAMPLE_DIR = Path(__file__).parent / "sample_contracts"
CONTRACTS_DIR = Path(__file__).parent / "contracts"

# Pre-loaded sample contracts (display name -> filename)
SAMPLE_CONTRACTS = {
    "WindFarm Alpha - Power Purchase Agreement": "WindFarm_Alpha_PPA.pdf",
    "Solar Ridge - Interconnection Agreement": "Solar_Ridge_LGIA.pdf",
    "Coastal Wind - Land Lease Agreement": "Coastal_Land_Lease.pdf",
    "TurbineSet - Equipment Warranty": "TurbineSet_Warranty.pdf",
}

# Fallback text files if PDFs aren't generated yet
TEXT_FALLBACKS = {
    "WindFarm_Alpha_PPA.pdf": "windfarm_alpha_ppa.txt",
    "Solar_Ridge_LGIA.pdf": "solar_ridge_lgia.txt",
    "Coastal_Land_Lease.pdf": "coastal_land_lease.txt",
    "TurbineSet_Warranty.pdf": "turbineset_warranty.txt",
}

EXAMPLE_QUERIES = [
    "What's the payment schedule?",
    "What happens if we underperform?",
    "What are the penalty clauses?",
    "When do the milestones need to be completed?",
    "What's our financial exposure if performance drops?",
    "What are the termination conditions?",
    "Who are the parties to this agreement?",
    "What insurance coverage is required?",
]

# Claude system prompt for contract analysis
SYSTEM_PROMPT = """You are an expert contract analyst specializing in energy industry agreements.
You analyze contracts with precision and provide clear, actionable answers.

When answering questions about a contract:
1. Provide a clear, direct answer first
2. Always cite specific sections (e.g., "Section 4.2") and reference the relevant article
3. Quote key phrases from the contract when relevant
4. Note any related clauses that might affect the answer
5. Flag any ambiguities or areas where legal review might be needed

Format your response as JSON with this exact structure:
{
    "answer": "Your detailed answer here with section references inline",
    "citations": [
        {"section": "Section X.X", "page_hint": "Article X area", "quote": "relevant quoted text"},
        {"section": "Section Y.Y", "page_hint": "Article Y area", "quote": "relevant quoted text"}
    ],
    "confidence": "high|medium|low",
    "confidence_reason": "Brief explanation of confidence level",
    "related_clauses": ["Section A.A - brief description", "Section B.B - brief description"]
}

Rules:
- confidence should be "high" if the answer is directly stated in the contract
- confidence should be "medium" if the answer requires interpretation of multiple clauses
- confidence should be "low" if the contract is ambiguous or doesn't directly address the question
- Always include at least one citation
- Keep the answer professional but accessible to non-lawyers
- If the question cannot be answered from the contract, say so clearly"""


# ---------------------------------------------------------------------------
# PDF Extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(pdf_file) -> str:
    """Extract text from an uploaded PDF file or file path."""
    if PyPDF2 is None:
        st.error("PyPDF2 is not installed. Run: pip install PyPDF2")
        return ""

    try:
        if isinstance(pdf_file, (str, Path)):
            with open(pdf_file, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                pages = []
                for i, page in enumerate(reader.pages):
                    text = page.extract_text() or ""
                    pages.append(f"[Page {i + 1}]\n{text}")
                return "\n\n".join(pages)
        else:
            reader = PyPDF2.PdfReader(pdf_file)
            pages = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                pages.append(f"[Page {i + 1}]\n{text}")
            return "\n\n".join(pages)
    except Exception as e:
        st.error(f"Error reading PDF: {str(e)}")
        return ""


def load_sample_contract(filename: str) -> str:
    """Load a sample contract, trying PDF first then falling back to text."""
    pdf_path = SAMPLE_DIR / filename
    if pdf_path.exists():
        return extract_text_from_pdf(pdf_path)

    # Fallback to text file
    txt_filename = TEXT_FALLBACKS.get(filename)
    if txt_filename:
        txt_path = CONTRACTS_DIR / txt_filename
        if txt_path.exists():
            with open(txt_path, "r", encoding="utf-8") as f:
                content = f.read()
            # Add page markers for citation purposes
            lines = content.split("\n")
            page_size = 60  # lines per "page"
            pages = []
            for i in range(0, len(lines), page_size):
                page_num = (i // page_size) + 1
                page_lines = lines[i : i + page_size]
                pages.append(f"[Page {page_num}]\n" + "\n".join(page_lines))
            return "\n\n".join(pages)

    return ""


# ---------------------------------------------------------------------------
# Claude API Integration
# ---------------------------------------------------------------------------

def get_api_key() -> Optional[str]:
    """Get Anthropic API key from environment or session state."""
    # Check environment first
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if key:
        return key

    # Check session state (from sidebar input)
    if "api_key" in st.session_state and st.session_state.api_key:
        return st.session_state.api_key

    return None


def query_contract(contract_text: str, question: str, api_key: str) -> dict:
    """Send a contract query to Claude and parse the response."""
    if anthropic is None:
        return {
            "error": "Anthropic SDK not installed. Run: pip install anthropic"
        }

    try:
        client = anthropic.Anthropic(api_key=api_key)

        user_message = f"""Here is the contract text:

---CONTRACT START---
{contract_text}
---CONTRACT END---

Question: {question}

Analyze the contract and answer the question. Respond with the JSON format specified."""

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        response_text = response.content[0].text

        # Parse JSON from response (handle markdown code blocks)
        json_text = response_text
        if "```json" in json_text:
            json_text = json_text.split("```json")[1].split("```")[0]
        elif "```" in json_text:
            json_text = json_text.split("```")[1].split("```")[0]

        result = json.loads(json_text.strip())
        return result

    except json.JSONDecodeError:
        # If JSON parsing fails, return the raw text as the answer
        return {
            "answer": response_text,
            "citations": [],
            "confidence": "medium",
            "confidence_reason": "Response was not in structured format",
            "related_clauses": [],
        }
    except anthropic.AuthenticationError:
        return {"error": "Invalid API key. Please check your Anthropic API key."}
    except anthropic.RateLimitError:
        return {
            "error": "API rate limit reached. Please wait a moment and try again."
        }
    except anthropic.APIError as e:
        return {"error": f"API error: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}


# ---------------------------------------------------------------------------
# UI Components
# ---------------------------------------------------------------------------

def render_header():
    """Render the app header."""
    st.markdown(
        """
        <div style="text-align: center; padding: 1rem 0 0.5rem 0;">
            <h1 style="color: #0e4c92; margin-bottom: 0.2rem; font-size: 2.2rem;">
                📄 Contract Intelligence
            </h1>
            <p style="color: #2e8b57; font-size: 1.1rem; margin-top: 0;">
                AI-Powered Contract Analysis for Energy Industry
            </p>
            <hr style="border: 1px solid #e0e0e0; margin-top: 0.5rem;">
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_confidence_badge(confidence: str):
    """Render a colored confidence indicator."""
    colors = {
        "high": ("#1b7a3d", "#d4edda", "High Confidence"),
        "medium": ("#856404", "#fff3cd", "Medium Confidence"),
        "low": ("#721c24", "#f8d7da", "Low Confidence"),
    }
    text_color, bg_color, label = colors.get(
        confidence, ("#6c757d", "#e2e3e5", "Unknown")
    )
    st.markdown(
        f"""
        <span style="
            background-color: {bg_color};
            color: {text_color};
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 0.85rem;
            font-weight: 600;
            border: 1px solid {text_color}33;
        ">{label}</span>
        """,
        unsafe_allow_html=True,
    )


def render_answer(result: dict):
    """Render the AI answer with citations and confidence."""
    if "error" in result:
        st.error(f"**Error:** {result['error']}")
        return

    # Main answer
    st.markdown("### Answer")
    st.markdown(result.get("answer", "No answer available."))

    st.markdown("---")

    # Confidence and citations side by side
    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown("#### Confidence")
        confidence = result.get("confidence", "medium")
        render_confidence_badge(confidence)
        reason = result.get("confidence_reason", "")
        if reason:
            st.caption(reason)

    with col2:
        citations = result.get("citations", [])
        if citations:
            st.markdown("#### Source Citations")
            for i, cite in enumerate(citations, 1):
                section = cite.get("section", "N/A")
                page_hint = cite.get("page_hint", "")
                quote = cite.get("quote", "")
                location = section
                if page_hint:
                    location += f" ({page_hint})"

                st.markdown(
                    f"""<div style="
                        background-color: #f8f9fa;
                        border-left: 3px solid #0e4c92;
                        padding: 8px 12px;
                        margin-bottom: 8px;
                        border-radius: 0 4px 4px 0;
                    ">
                        <strong>{location}</strong><br>
                        <em style="color: #555; font-size: 0.9rem;">"{quote}"</em>
                    </div>""",
                    unsafe_allow_html=True,
                )

    # Related clauses
    related = result.get("related_clauses", [])
    if related:
        st.markdown("---")
        st.markdown("#### Related Clauses")
        for clause in related:
            st.markdown(f"- {clause}")


def render_sidebar():
    """Render the sidebar with configuration and contract selection."""
    with st.sidebar:
        st.markdown(
            """
            <div style="text-align: center; padding: 0.5rem 0;">
                <h3 style="color: #0e4c92;">⚙️ Configuration</h3>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # API Key input
        st.markdown("#### API Key")
        api_key = get_api_key()
        if api_key:
            st.success("API key configured", icon="✓")
        else:
            key_input = st.text_input(
                "Anthropic API Key",
                type="password",
                placeholder="sk-ant-...",
                help="Enter your Anthropic API key. Get one at console.anthropic.com",
                key="api_key_input",
            )
            if key_input:
                st.session_state.api_key = key_input
                st.rerun()
            st.info("Set `ANTHROPIC_API_KEY` env var or enter above.")

        st.markdown("---")

        # Contract selection
        st.markdown("#### Select Contract")

        source = st.radio(
            "Contract source:",
            ["Sample Contracts", "Upload PDF"],
            label_visibility="collapsed",
        )

        contract_text = ""
        contract_name = ""

        if source == "Sample Contracts":
            selected = st.selectbox(
                "Choose a sample contract:",
                list(SAMPLE_CONTRACTS.keys()),
                index=0,
            )
            if selected:
                filename = SAMPLE_CONTRACTS[selected]
                contract_text = load_sample_contract(filename)
                contract_name = selected
                if contract_text:
                    word_count = len(contract_text.split())
                    st.caption(f"Loaded: {word_count:,} words")
                else:
                    st.warning("Could not load contract. Run generate_pdfs.py first.")

        else:
            uploaded = st.file_uploader(
                "Upload a PDF contract",
                type=["pdf"],
                help="Upload a PDF contract to analyze",
            )
            if uploaded:
                contract_text = extract_text_from_pdf(uploaded)
                contract_name = uploaded.name
                if contract_text:
                    word_count = len(contract_text.split())
                    st.caption(f"Extracted: {word_count:,} words from {uploaded.name}")

        # Store in session state
        st.session_state.contract_text = contract_text
        st.session_state.contract_name = contract_name

        st.markdown("---")

        # About section
        st.markdown(
            """
            <div style="
                background-color: #f0f7f0;
                padding: 12px;
                border-radius: 8px;
                border: 1px solid #c3e6c3;
            ">
                <h4 style="color: #0e4c92; margin-top: 0;">About</h4>
                <p style="font-size: 0.85rem; color: #333;">
                    This tool uses Claude AI to analyze energy
                    industry contracts and answer natural language
                    queries with source citations.
                </p>
                <p style="font-size: 0.8rem; color: #666; margin-bottom: 0;">
                    Built for NextEra Analytics<br>
                    Powered by Anthropic Claude
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_query_section():
    """Render the main query input and results area."""
    contract_text = st.session_state.get("contract_text", "")
    contract_name = st.session_state.get("contract_name", "")

    if not contract_text:
        st.info(
            "👈 Select a sample contract or upload a PDF from the sidebar to get started."
        )
        return

    # Active contract indicator
    st.markdown(
        f"""
        <div style="
            background-color: #e8f4f8;
            padding: 10px 16px;
            border-radius: 8px;
            border: 1px solid #b8daff;
            margin-bottom: 1rem;
        ">
            <strong style="color: #0e4c92;">Active Contract:</strong>
            <span style="color: #333;">{contract_name}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Query input
    st.markdown("### Ask a Question")

    query = st.text_input(
        "Enter your question about the contract:",
        placeholder="e.g., What are the penalty clauses?",
        label_visibility="collapsed",
        key="query_input",
    )

    # Example queries as clickable buttons
    st.markdown(
        "<p style='color: #666; font-size: 0.85rem; margin-bottom: 0.3rem;'>Try an example:</p>",
        unsafe_allow_html=True,
    )

    # Show example queries in a grid
    cols = st.columns(2)
    for i, example in enumerate(EXAMPLE_QUERIES):
        col = cols[i % 2]
        with col:
            if st.button(
                example,
                key=f"example_{i}",
                use_container_width=True,
            ):
                st.session_state.active_query = example
                st.rerun()

    # Use active query if an example was clicked
    active_query = st.session_state.get("active_query", "")
    if active_query and not query:
        query = active_query
        st.session_state.active_query = ""

    # Process query
    if query:
        api_key = get_api_key()
        if not api_key:
            st.warning(
                "Please enter your Anthropic API key in the sidebar to query contracts."
            )
            return

        st.markdown("---")

        with st.spinner("Analyzing contract..."):
            result = query_contract(contract_text, query, api_key)

        # Display the question
        st.markdown(
            f"""
            <div style="
                background-color: #f0f0f5;
                padding: 10px 16px;
                border-radius: 8px;
                margin-bottom: 1rem;
                border-left: 4px solid #0e4c92;
            ">
                <strong>Q:</strong> {query}
            </div>
            """,
            unsafe_allow_html=True,
        )

        render_answer(result)

    # Contract preview (collapsed by default)
    with st.expander("📃 View Contract Text", expanded=False):
        st.text_area(
            "Contract content",
            contract_text[:10000] + ("\n..." if len(contract_text) > 10000 else ""),
            height=300,
            disabled=True,
            label_visibility="collapsed",
        )


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Custom CSS
    st.markdown(
        """
        <style>
            /* Main container padding */
            .block-container {
                padding-top: 1rem;
                padding-bottom: 1rem;
            }

            /* Sidebar styling */
            [data-testid="stSidebar"] {
                background-color: #fafcff;
            }

            /* Button styling */
            .stButton > button {
                background-color: #ffffff;
                border: 1px solid #d0d5dd;
                color: #344054;
                font-size: 0.8rem;
                padding: 0.3rem 0.8rem;
                border-radius: 6px;
                transition: all 0.2s;
                text-align: left;
            }
            .stButton > button:hover {
                background-color: #e8f4f8;
                border-color: #0e4c92;
                color: #0e4c92;
            }

            /* Text input styling */
            .stTextInput > div > div > input {
                border: 2px solid #d0d5dd;
                border-radius: 8px;
                padding: 0.6rem 1rem;
                font-size: 1rem;
            }
            .stTextInput > div > div > input:focus {
                border-color: #0e4c92;
                box-shadow: 0 0 0 2px rgba(14, 76, 146, 0.1);
            }

            /* Hide Streamlit branding */
            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}

            /* Expander styling */
            .streamlit-expanderHeader {
                font-size: 0.95rem;
                color: #0e4c92;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    render_header()
    render_sidebar()
    render_query_section()


if __name__ == "__main__":
    main()
