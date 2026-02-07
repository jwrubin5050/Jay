# Contract Intelligence Demo

AI-powered contract analysis tool for energy industry agreements. Query contracts using natural language and get answers with source citations, confidence levels, and related clause references.

Built for NextEra Analytics interview presentation.

## Features

- **PDF Upload**: Upload any PDF contract for analysis
- **Sample Contracts**: Pre-loaded energy industry contracts (PPA, LGIA, Land Lease, Warranty)
- **Natural Language Queries**: Ask questions in plain English
- **Source Citations**: Every answer includes section references and quoted text
- **Confidence Scoring**: AI rates its confidence in each answer
- **Related Clauses**: Identifies related contract provisions

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate sample PDFs (optional)

```bash
python generate_pdfs.py
```

The app works without this step — it falls back to the text contract files.

### 3. Set your API key

```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Or enter it in the sidebar when running the app.

### 4. Run the app

```bash
streamlit run app.py
```

## Sample Contracts

| Contract | Type | Key Terms |
|----------|------|-----------|
| WindFarm Alpha PPA | Power Purchase Agreement | 20-year term, $45/MWh, 35% capacity factor |
| Solar Ridge LGIA | Interconnection Agreement | June 2025 target, $2.3M cost, milestone penalties |
| Coastal Land Lease | Land Lease | 30-year term, $12,500/mo, 2% escalation |
| TurbineSet Warranty | Equipment Warranty | 5-year coverage, 95% efficiency guarantee |

## Example Queries

- "What's the payment schedule?"
- "What happens if we underperform?"
- "What are the penalty clauses?"
- "When do the milestones need to be completed?"
- "What's our financial exposure if performance drops?"

## Deployment to Streamlit Cloud

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repo
4. Set `ANTHROPIC_API_KEY` in Streamlit Cloud secrets
5. Deploy

## Tech Stack

- **Frontend**: Streamlit
- **AI**: Anthropic Claude (claude-sonnet-4-20250514)
- **PDF Processing**: PyPDF2
- **PDF Generation**: fpdf2

## Project Structure

```
contract_intelligence/
├── app.py                  # Main Streamlit application
├── generate_pdfs.py        # Script to generate sample PDFs
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .streamlit/
│   └── config.toml         # Streamlit theming
├── contracts/              # Source text for sample contracts
│   ├── windfarm_alpha_ppa.txt
│   ├── solar_ridge_lgia.txt
│   ├── coastal_land_lease.txt
│   └── turbineset_warranty.txt
└── sample_contracts/       # Generated PDF contracts
    ├── WindFarm_Alpha_PPA.pdf
    ├── Solar_Ridge_LGIA.pdf
    ├── Coastal_Land_Lease.pdf
    └── TurbineSet_Warranty.pdf
```
