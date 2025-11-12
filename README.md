# 🔧 AI-Powered Defect-Component Mapping Dashboard

Automatically map elevator maintenance defects to relevant components using OpenAI GPT-4o and historical data analysis.

## 🎯 Features

- **Single Defect Analysis**: Analyze individual defects with AI-powered component mapping
- **Batch Processing**: Process multiple defects at once (100+ defects)
- **Historical Data Integration**: Find similar historical examples to improve accuracy
- **Confidence Scoring**: Get confidence levels (1-10) for each mapping
- **Bilingual Support**: Reasoning provided in both German and English
- **Excel Export**: Download results in Excel format
- **Visual Analytics**: Color-coded confidence levels and component tags

## 📋 Requirements

- Python 3.11 or higher
- OpenAI API key
- Excel files with component and defect data

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

Create `.streamlit/secrets.toml`:

```toml
OPENAI_API_KEY = "your-openai-api-key-here"
```

Or enter it in the sidebar when running the app.

### 3. Prepare Data Files

Place these files in the project directory:
- `T_MD_COMPONENTS.xlsx` - Component definitions (124 components)
- `Defects_Component.xlsx` - Historical defects (6,654 records)

### 4. Run the Application

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## 📊 Data Structure

### T_MD_COMPONENTS.xlsx
| Column | Description |
|--------|-------------|
| MDCOM_NAME | Component name |
| MDCOG_NAME | Category name |

**11 Categories:**
- Komponenten (40 components)
- Schacht (14 components)
- Türen (12 components)
- Steuerung (11 components)
- Antrieb (10 components)
- Sonstiges (10 components)
- Fahrkorb/Gegengewicht (8 components)
- Tableaus (7 components)
- Notruf (4 components)
- Notstrom (4 components)
- Rechnungsprüfung (4 components)

### Defects_Component.xlsx
| Column | Description |
|--------|-------------|
| IMINC_ID | Incident ID |
| IMINC_COMPONENTS | Associated components (comma-separated) |
| IMASM_DEFECTS | Defect descriptions (split by "geringfügig:") |

## 🎨 How It Works

### 1. Data Loading
- Loads component definitions and historical defects
- Parses multi-defect rows (split by "geringfügig:")
- Builds TF-IDF search index for similarity matching

### 2. Similarity Search
- Uses TF-IDF + Cosine Similarity to find similar historical defects
- Returns top 5 most similar examples with similarity scores

### 3. AI Analysis
- Builds comprehensive prompt with:
  - Master component list (grouped by category)
  - Similar historical examples (if enabled)
  - New defect description
  - JSON response format instructions
- Calls OpenAI GPT-4o API
- Parses structured JSON response

### 4. Results Display
- Component tags (color-coded)
- Confidence score with progress bar
- Reasoning in German and English
- Similar historical examples (expandable)

## 📖 Usage Examples

### Single Defect Analysis

1. Load data files from sidebar
2. Enter defect description in German
3. Enable/disable historical data usage
4. Click "Analyze Defect"
5. View results with confidence score and reasoning

### Batch Processing

1. Choose input method:
   - Paste text (one defect per line)
   - Upload Excel file
2. Click "Process Defects"
3. View progress bar and statistics
4. Download results as Excel file

## 🎯 Confidence Levels

- 🟢 **High (8-10)**: Strong match with clear reasoning
- 🟡 **Medium (6-7)**: Good match with some uncertainty
- 🔴 **Low (1-5)**: Weak match, manual review recommended

## 🔒 Security

- API keys never stored in code
- Uses Streamlit secrets management
- Git ignores secrets.toml file
- No data sent to third parties (except OpenAI)

## 📦 Project Structure

```
components/
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── .gitignore                      # Git ignore rules
├── .streamlit/
│   └── secrets.toml.example        # Example secrets file
├── T_MD_COMPONENTS.xlsx            # Component definitions
└── Defects_Component.xlsx          # Historical defects
```

## 🛠️ Technical Details

### Technologies Used
- **Streamlit**: Web interface
- **OpenAI GPT-4o**: AI analysis
- **Pandas**: Data manipulation
- **scikit-learn**: TF-IDF similarity search
- **openpyxl**: Excel file handling

### API Usage
- Model: `gpt-4o`
- Temperature: `0.3` (deterministic)
- Max tokens: `1000`
- Rate limiting: 0.5s delay between batch requests

### Performance
- Single analysis: ~2-3 seconds
- Batch processing: ~2-3 seconds per defect
- 100 defects: ~3-5 minutes

## 🚨 Troubleshooting

### "API Key not found"
- Create `.streamlit/secrets.toml` with your OpenAI API key
- Or enter it in the sidebar

### "File not found"
- Check file paths in sidebar
- Use absolute paths if relative paths don't work
- Ensure Excel files are in correct format

### "Error parsing AI response"
- Check your OpenAI API key is valid
- Verify you have API credits available
- Try again (temporary API issue)

### Slow batch processing
- Expected for large batches (2-3 sec per defect)
- API rate limiting is intentional
- Consider processing in smaller batches

## 📝 License

This project is for internal use only.

## 🤝 Support

For issues or questions, please contact the development team.

## 🎉 Deployment

This application can be deployed to Streamlit Community Cloud for free public access. See deployment instructions in the project documentation.
