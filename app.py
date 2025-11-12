"""
AI-Powered Defect-Component Mapping Dashboard
Automatically maps elevator maintenance defects to relevant components using OpenAI GPT-4o.
"""

import streamlit as st
import pandas as pd
from typing import List, Dict, Tuple, Optional
import json
import re
from openai import OpenAI
import time
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import io
import fitz  # PyMuPDF
from PIL import Image
import base64
import hashlib

# Page configuration
st.set_page_config(
    page_title="Defect-Component Mapper",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern Figma-inspired UI
st.markdown("""
<style>
    /* Import modern font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Global styles */
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main container styling */
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 2rem;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1f36 0%, #0f1419 100%);
    }

    [data-testid="stSidebar"] .element-container {
        color: #ffffff;
    }

    /* Headers */
    h1, h2, h3 {
        font-weight: 600;
        letter-spacing: -0.02em;
        color: #1a1f36;
    }

    h1 {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    h2 {
        font-size: 1.75rem;
        margin-top: 2rem;
    }

    h3 {
        font-size: 1.25rem;
        margin-top: 1.5rem;
    }

    /* Card styling */
    .analysis-card {
        background: white;
        border-radius: 16px;
        padding: 24px;
        margin: 16px 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05), 0 1px 3px rgba(0, 0, 0, 0.1);
        border: 1px solid #e5e7eb;
        transition: all 0.3s ease;
    }

    .analysis-card:hover {
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
        transform: translateY(-2px);
    }

    /* Confidence badges - Modern flat design */
    .confidence-high {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        padding: 20px 24px;
        margin: 16px 0;
        border-radius: 12px;
        font-weight: 600;
        font-size: 15px;
        box-shadow: 0 4px 6px rgba(16, 185, 129, 0.2);
        border: none;
    }

    .confidence-medium {
        background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        color: white;
        padding: 20px 24px;
        margin: 16px 0;
        border-radius: 12px;
        font-weight: 600;
        font-size: 15px;
        box-shadow: 0 4px 6px rgba(245, 158, 11, 0.2);
        border: none;
    }

    .confidence-low {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: white;
        padding: 20px 24px;
        margin: 16px 0;
        border-radius: 12px;
        font-weight: 600;
        font-size: 15px;
        box-shadow: 0 4px 6px rgba(239, 68, 68, 0.2);
        border: none;
    }

    /* Component tags - Minimalist pills */
    .component-tag {
        display: inline-block;
        padding: 10px 20px;
        margin: 6px 8px 6px 0;
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
        color: white;
        border-radius: 24px;
        font-weight: 500;
        font-size: 14px;
        letter-spacing: 0.01em;
        box-shadow: 0 2px 4px rgba(99, 102, 241, 0.2);
        transition: all 0.2s ease;
    }

    .component-tag:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(99, 102, 241, 0.3);
    }

    /* Validation badges */
    .validation-badge {
        display: inline-block;
        padding: 8px 16px;
        margin: 4px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 13px;
        letter-spacing: 0.03em;
        text-transform: uppercase;
    }

    .validation-confirmed {
        background: #ecfdf5;
        color: #059669;
        border: 1.5px solid #a7f3d0;
    }

    .validation-reasonable {
        background: #fef3c7;
        color: #d97706;
        border: 1.5px solid #fde68a;
    }

    .validation-questionable {
        background: #fee2e2;
        color: #dc2626;
        border: 1.5px solid #fecaca;
    }

    /* Text areas and inputs */
    .stTextArea textarea {
        border-radius: 12px;
        border: 2px solid #e5e7eb;
        padding: 12px;
        font-family: 'Inter', sans-serif;
        transition: border-color 0.2s ease;
    }

    .stTextArea textarea:focus {
        border-color: #6366f1;
        box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
    }

    /* Buttons */
    .stButton button {
        border-radius: 10px;
        font-weight: 600;
        padding: 12px 24px;
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
        border: none;
        color: white;
        font-size: 15px;
        letter-spacing: 0.01em;
        transition: all 0.2s ease;
        box-shadow: 0 4px 6px rgba(99, 102, 241, 0.2);
    }

    .stButton button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(99, 102, 241, 0.3);
    }

    /* Progress bar */
    .stProgress .st-bo {
        background: linear-gradient(90deg, #6366f1 0%, #8b5cf6 100%);
        border-radius: 10px;
    }

    /* Expanders */
    .streamlit-expanderHeader {
        background: #f9fafb;
        border-radius: 10px;
        font-weight: 500;
        color: #1a1f36;
        padding: 12px 16px;
    }

    /* Tables */
    .dataframe {
        border: none !important;
        border-radius: 12px;
        overflow: hidden;
    }

    .dataframe thead tr {
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
        color: white !important;
    }

    .dataframe thead th {
        padding: 16px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        letter-spacing: 0.02em !important;
        text-transform: uppercase !important;
        border: none !important;
    }

    .dataframe tbody tr {
        border-bottom: 1px solid #f3f4f6 !important;
        transition: background-color 0.2s ease;
    }

    .dataframe tbody tr:hover {
        background-color: #f9fafb !important;
    }

    .dataframe tbody td {
        padding: 14px 16px !important;
        font-size: 14px !important;
        color: #374151 !important;
        border: none !important;
    }

    /* Info/Success/Warning/Error boxes */
    .stAlert {
        border-radius: 12px;
        border: none;
        padding: 16px 20px;
        font-weight: 500;
    }

    /* File uploader */
    .stFileUploader {
        border-radius: 12px;
        border: 2px dashed #e5e7eb;
        padding: 24px;
        background: #fafafa;
        transition: all 0.2s ease;
    }

    .stFileUploader:hover {
        border-color: #6366f1;
        background: #f9fafb;
    }

    /* Metrics */
    [data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: 700;
        color: #1a1f36;
    }

    [data-testid="stMetricLabel"] {
        font-size: 0.875rem;
        font-weight: 500;
        color: #6b7280;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }

    ::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 10px;
    }

    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
        border-radius: 10px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: #4338ca;
    }

    /* Divider */
    hr {
        margin: 2rem 0;
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent 0%, #e5e7eb 50%, transparent 100%);
    }

</style>
""", unsafe_allow_html=True)

# Admin credentials
ADMIN_USERNAME = "amr"
ADMIN_PASSWORD_HASH = hashlib.sha256("Micro123456!@#".encode()).hexdigest()


def check_admin_login(username: str, password: str) -> bool:
    """Verify admin credentials."""
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    return username == ADMIN_USERNAME and password_hash == ADMIN_PASSWORD_HASH


def get_embedded_data() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Load embedded dataframes from Excel files.
    These are the default databases that will be used unless admin updates them.

    Returns:
        Tuple of (components_df, defects_df, storung_df)
    """
    try:
        # Get the directory where this script is located
        import os
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Default paths to embedded data (relative to script location)
        components_path = os.path.join(script_dir, "T_MD_COMPONENTS.xlsx")
        defects_path = os.path.join(script_dir, "Defects_Component.xlsx")
        storung_path = os.path.join(script_dir, "storung.xlsx")

        components_df = pd.read_excel(components_path)
        defects_df = pd.read_excel(defects_path)
        storung_df = pd.read_excel(storung_path)

        # Transform störung dataframe to match expected format
        # Störung has: IMINC_ID, IMINC_MEASURE, IMINC_COMPONENTS
        # Mapper expects: IMINC_ID, IMASM_DEFECTS, IMINC_COMPONENTS
        if 'IMINC_MEASURE' in storung_df.columns:
            storung_df = storung_df.rename(columns={'IMINC_MEASURE': 'IMASM_DEFECTS'})

        return components_df, defects_df, storung_df
    except Exception as e:
        st.error(f"Error loading embedded data: {str(e)}")
        return None, None, None


class DefectComponentMapper:
    """Main class for defect-component mapping functionality."""

    def __init__(self, api_key: str):
        """
        Initialize the mapper with OpenAI API key.

        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
        self.components_df: Optional[pd.DataFrame] = None
        self.defects_df: Optional[pd.DataFrame] = None
        self.individual_defects: List[Dict] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.defect_vectors = None

    def load_data(self, components_path: str = None, defects_path: str = None,
                  components_df: pd.DataFrame = None, defects_df: pd.DataFrame = None) -> Tuple[bool, str]:
        """
        Load and validate data from either Excel files or dataframes.

        Args:
            components_path: Path to T_MD_COMPONENTS.xlsx (optional if dataframes provided)
            defects_path: Path to Defects_Component.xlsx (optional if dataframes provided)
            components_df: Pre-loaded components dataframe (optional)
            defects_df: Pre-loaded defects dataframe (optional)

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Load components from dataframe or file
            if components_df is not None:
                self.components_df = components_df
            elif components_path:
                self.components_df = pd.read_excel(components_path)
            else:
                return False, "❌ No components data provided"

            # Validate components structure
            required_cols = ['MDCOM_NAME', 'MDCOG_NAME']
            if not all(col in self.components_df.columns for col in required_cols):
                return False, f"Components file missing required columns: {required_cols}"

            # Load defects from dataframe or file
            if defects_df is not None:
                self.defects_df = defects_df
            elif defects_path:
                self.defects_df = pd.read_excel(defects_path)
            else:
                return False, "❌ No defects data provided"

            # Validate defects structure
            required_cols = ['IMINC_ID', 'IMINC_COMPONENTS', 'IMASM_DEFECTS']
            if not all(col in self.defects_df.columns for col in required_cols):
                return False, f"Defects file missing required columns: {required_cols}"

            # Parse individual defects
            self._parse_individual_defects()

            # Build search index
            self._build_search_index()

            return True, f"✅ Loaded {len(self.components_df)} components and {len(self.individual_defects)} individual defects"

        except Exception as e:
            return False, f"❌ Error loading data: {str(e)}"

    def _parse_individual_defects(self) -> None:
        """Parse multi-defect rows into individual defect records."""
        self.individual_defects = []

        for _, row in self.defects_df.iterrows():
            incident_id = row['IMINC_ID']
            components = row['IMINC_COMPONENTS']
            defects_text = str(row['IMASM_DEFECTS'])

            # Check if this is Prüfung data (contains 'geringfügig:') or Störung data (doesn't)
            if 'geringfügig:' in defects_text:
                # Prüfung data: Split by 'geringfügig:' to get individual defects
                defect_parts = defects_text.split('geringfügig:')

                # Skip the first empty part
                for defect_text in defect_parts[1:]:
                    defect_text = defect_text.strip()
                    if defect_text:
                        self.individual_defects.append({
                            'incident_id': incident_id,
                            'components': components,
                            'defect_text': defect_text
                        })
            else:
                # Störung data: Treat the entire text as a single defect
                defect_text = defects_text.strip()
                if defect_text and defect_text != 'nan':
                    self.individual_defects.append({
                        'incident_id': incident_id,
                        'components': components,
                        'defect_text': defect_text
                    })

    def _build_search_index(self) -> None:
        """Build TF-IDF search index for finding similar defects."""
        if not self.individual_defects:
            return

        # Extract defect texts
        defect_texts = [d['defect_text'] for d in self.individual_defects]

        # Build TF-IDF vectors
        self.vectorizer = TfidfVectorizer(
            max_features=500,
            ngram_range=(1, 2),
            stop_words=None  # Keep German stopwords for now
        )
        self.defect_vectors = self.vectorizer.fit_transform(defect_texts)

    def find_similar_examples(self, defect_text: str, top_n: int = 5) -> List[Dict]:
        """
        Find similar historical defects using TF-IDF similarity.

        Args:
            defect_text: New defect text to find similar examples for
            top_n: Number of top similar examples to return

        Returns:
            List of similar defect dictionaries with similarity scores
        """
        if self.vectorizer is None or self.defect_vectors is None:
            return []

        try:
            # Vectorize the query defect
            query_vector = self.vectorizer.transform([defect_text])

            # Calculate cosine similarity
            similarities = cosine_similarity(query_vector, self.defect_vectors)[0]

            # Get top N indices
            top_indices = similarities.argsort()[-top_n:][::-1]

            # Build results
            results = []
            for idx in top_indices:
                if similarities[idx] > 0:  # Only include if there's some similarity
                    result = self.individual_defects[idx].copy()
                    result['similarity'] = float(similarities[idx])
                    results.append(result)

            return results

        except Exception as e:
            st.error(f"Error finding similar examples: {str(e)}")
            return []

    def validate_against_history(self, defect_text: str, ai_components: List[str], similar_defects: List[Dict]) -> Dict:
        """
        AI-powered semantic validation against historical data.
        Uses GPT-4o to intelligently validate component assignments.

        Args:
            defect_text: The original defect description
            ai_components: Components assigned by AI
            similar_defects: List of similar historical defects with their components

        Returns:
            Validation results dictionary
        """
        if not similar_defects or not ai_components:
            return {
                'agreement_score': 0.0,
                'matching_examples': [],
                'conflicting_examples': [],
                'validation_status': 'NO_VALIDATION',
                'total_examples': 0,
                'reasoning': 'No historical data available for validation'
            }

        # Format historical examples for AI
        historical_context = ""
        for i, example in enumerate(similar_defects, 1):
            hist_components = example.get('components', 'N/A')
            similarity = example.get('similarity', 0)
            defect_preview = example.get('defect_text', '')[:150]
            historical_context += f"{i}. Defect: \"{defect_preview}...\"\n   Components: {hist_components}\n   Similarity: {similarity:.1%}\n\n"

        # AI validation prompt
        validation_prompt = f"""You are validating component assignments against historical patterns.

CURRENT DEFECT:
"{defect_text}"

AI ASSIGNED COMPONENT:
"{ai_components[0] if ai_components else 'None'}"

TOP 5 SIMILAR HISTORICAL DEFECTS:
{historical_context}

TASK:
Evaluate if the AI's component choice is semantically reasonable given these historical patterns.

IMPORTANT:
- Historical records may have multiple components, but AI returns only ONE primary component
- If AI's component appears in ANY historical example, that's a strong match
- If AI's component is semantically related to historical ones, that's also valid
- Only mark as QUESTIONABLE if AI's choice clearly contradicts the patterns

Respond in JSON format:
{{
  "validation_status": "CONFIRMED" or "REASONABLE" or "QUESTIONABLE",
  "confidence_adjustment": 1 or 0 or -1,
  "reasoning": "brief explanation in English (2-3 sentences max)"
}}

CONFIRMED: AI component matches or is very similar to historical patterns
REASONABLE: AI component makes sense even if different from historical
QUESTIONABLE: AI component seems incorrect based on patterns
"""

        try:
            # Call OpenAI for semantic validation
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": validation_prompt}],
                temperature=0.3,
                max_tokens=300
            )

            validation_text = response.choices[0].message.content.strip()

            # Parse JSON response
            if validation_text.startswith('```json'):
                validation_text = validation_text.split('```json')[1].split('```')[0].strip()
            elif validation_text.startswith('```'):
                validation_text = validation_text.split('```')[1].split('```')[0].strip()

            validation_result = json.loads(validation_text)

            validation_status = validation_result.get('validation_status', 'REASONABLE')
            confidence_adjustment = validation_result.get('confidence_adjustment', 0)
            reasoning = validation_result.get('reasoning', 'AI validation completed')

            # Calculate agreement score for backward compatibility
            if validation_status == 'CONFIRMED':
                agreement_score = 0.9
            elif validation_status == 'REASONABLE':
                agreement_score = 0.6
            else:  # QUESTIONABLE
                agreement_score = 0.2

            return {
                'agreement_score': agreement_score,
                'validation_status': validation_status,
                'confidence_adjustment': confidence_adjustment,
                'reasoning': reasoning,
                'total_examples': len(similar_defects),
                'matching_examples': [],  # Not used in AI validation
                'conflicting_examples': []  # Not used in AI validation
            }

        except Exception as e:
            st.error(f"Validation error: {str(e)}")
            return {
                'agreement_score': 0.5,
                'validation_status': 'REASONABLE',
                'confidence_adjustment': 0,
                'reasoning': f'Validation failed: {str(e)}',
                'total_examples': len(similar_defects),
                'matching_examples': [],
                'conflicting_examples': []
            }

    def get_component_list_by_category(self) -> str:
        """
        Get formatted component list grouped by category.

        Returns:
            Formatted string with components grouped by category
        """
        if self.components_df is None:
            return ""

        result = []
        for category in sorted(self.components_df['MDCOG_NAME'].unique()):
            components = self.components_df[
                self.components_df['MDCOG_NAME'] == category
            ]['MDCOM_NAME'].tolist()

            result.append(f"\n{category}:")
            for comp in sorted(components):
                result.append(f"  - {comp}")

        return "\n".join(result)

    def analyze_defect(self, defect_text: str, history_mode: str = 'validation') -> Dict:
        """
        Analyze a defect and map it to components using OpenAI API.

        Args:
            defect_text: Defect description text
            history_mode: 'none', 'validation', or 'full_learning'
                - 'none': No historical data used
                - 'validation': AI decides independently, then validates against history (recommended)
                - 'full_learning': AI sees historical component mappings during analysis

        Returns:
            Dictionary with analysis results
        """
        try:
            # Find similar examples
            similar_examples = []
            if history_mode in ['validation', 'full_learning']:
                similar_examples = self.find_similar_examples(defect_text, top_n=5)

            # Build the prompt (with or without historical components)
            show_components = (history_mode == 'full_learning')
            prompt = self._build_analysis_prompt(defect_text, similar_examples, show_components=show_components)

            # Call OpenAI API
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert in elevator maintenance and defect analysis."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )

            # Parse response
            response_text = response.choices[0].message.content.strip()

            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)

            result = json.loads(response_text)

            # Store original confidence before validation
            original_confidence = result.get('confidence', 0)

            # Check for high similarity match (90-100%) and use historical component
            high_similarity_override = False
            if similar_examples:
                for example in similar_examples:
                    similarity_percent = example.get('similarity', 0) * 100
                    if similarity_percent >= 90:
                        # Use historical component instead of AI recommendation
                        historical_components = example.get('components', '')
                        if historical_components:
                            # Take the first component if multiple
                            if isinstance(historical_components, str):
                                historical_component_list = [c.strip() for c in historical_components.split(',')]
                            else:
                                historical_component_list = [historical_components]

                            result['components'] = [historical_component_list[0]]
                            result['confidence'] = 10  # Max confidence for exact match
                            result['reasoning'] = f"Component automatically selected from historical match (ID: {example.get('incident_id', 'Unknown')}, Similarity: {similarity_percent:.1f}%). Historical component: {historical_component_list[0]}"
                            high_similarity_override = True
                            result['high_similarity_override'] = {
                                'similarity': similarity_percent,
                                'incident_id': example.get('incident_id', 'Unknown'),
                                'historical_component': historical_component_list[0]
                            }
                        break

            # Post-validation (only if mode is 'validation' and no high similarity override)
            if history_mode == 'validation' and similar_examples and not high_similarity_override:
                validation = self.validate_against_history(
                    defect_text=defect_text,
                    ai_components=result.get('components', []),
                    similar_defects=similar_examples
                )

                # Adjust confidence based on AI validation decision
                confidence_adjustment = validation.get('confidence_adjustment', 0)
                adjusted_confidence = original_confidence + confidence_adjustment
                adjusted_confidence = max(1, min(10, adjusted_confidence))  # Clamp to 1-10

                # Add validation results to output
                result['validation'] = validation
                result['original_confidence'] = original_confidence
                result['confidence'] = adjusted_confidence
            else:
                # No validation
                result['validation'] = None
                result['original_confidence'] = original_confidence

            # Add metadata
            result['similar_examples'] = similar_examples
            result['prompt_used'] = prompt
            result['history_mode'] = history_mode

            return result

        except json.JSONDecodeError as e:
            return {
                'components': [],
                'confidence': 0,
                'reasoning': f"Error parsing AI response: {str(e)}",
                'reasoning_english': f"Error parsing AI response: {str(e)}",
                'similar_to_historical': False,
                'error': True
            }
        except Exception as e:
            return {
                'components': [],
                'confidence': 0,
                'reasoning': f"Error during analysis: {str(e)}",
                'reasoning_english': f"Error during analysis: {str(e)}",
                'similar_to_historical': False,
                'error': True
            }

    def _build_analysis_prompt(self, defect_text: str, similar_examples: List[Dict], show_components: bool = False) -> str:
        """
        Build the analysis prompt for OpenAI API.

        Args:
            defect_text: New defect text to analyze
            similar_examples: List of similar historical defects
            show_components: Whether to show historical component mappings

        Returns:
            Formatted prompt string
        """
        component_list = self.get_component_list_by_category()

        prompt = f"""You are an expert in elevator maintenance and defect analysis.

MASTER COMPONENT LIST (by category):
{component_list}

"""

        if similar_examples:
            if show_components:
                # Full Learning Mode: Show historical components
                prompt += "HISTORICAL EXAMPLES (similar defects with their component mappings):\n"
                prompt += "Learn from these patterns to make accurate predictions:\n"
                for i, example in enumerate(similar_examples, 1):
                    prompt += f"\nExample {i} (Similarity: {example['similarity']:.2%}):\n"
                    prompt += f"Defect: \"{example['defect_text'][:200]}...\"\n"
                    prompt += f"Components: {example['components']}\n"
            else:
                # Validation Mode: Hide historical components
                prompt += "HISTORICAL EXAMPLES (similar defects from database - for context only):\n"
                prompt += "NOTE: These are just similar defect descriptions. Analyze the new defect independently.\n"
                for i, example in enumerate(similar_examples, 1):
                    prompt += f"\nExample {i} (Similarity: {example['similarity']:.2%}):\n"
                    prompt += f"Defect: \"{example['defect_text'][:200]}...\"\n"
                    # DO NOT show historical components - let AI decide independently
            prompt += "\n"

        prompt += f"""NEW DEFECT TO ANALYZE:
"{defect_text}"

INSTRUCTIONS:
1. Analyze the defect description carefully
2. Consider the historical examples showing how similar defects were mapped
3. Select the PRIMARY/MOST relevant component from the master component list
4. IMPORTANT: Return ONLY ONE component - the most directly affected one
5. If the defect affects multiple systems, choose the PRIMARY one
6. Provide a confidence score (1-10)
7. Explain reasoning briefly in both German and English

RESPOND IN JSON FORMAT:
{{
  "components": ["primary_component"],
  "confidence": 8,
  "reasoning": "brief explanation in German",
  "reasoning_english": "brief explanation in English",
  "similar_to_historical": true/false
}}

CRITICAL:
- Only use components from the master component list exactly as they appear
- Return ONLY ONE component (the most relevant one)
"""

        return prompt

    def batch_analyze_defects(self, defects: List[str], history_mode: str = 'validation', progress_callback=None) -> List[Dict]:
        """
        Analyze multiple defects in batch.

        Args:
            defects: List of defect texts
            history_mode: 'none', 'validation', or 'full_learning'
            progress_callback: Optional callback function for progress updates

        Returns:
            List of analysis results
        """
        results = []

        for i, defect_text in enumerate(defects):
            if progress_callback:
                progress_callback(i + 1, len(defects))

            result = self.analyze_defect(defect_text, history_mode=history_mode)
            result['defect_text'] = defect_text
            results.append(result)

            # Rate limiting - small delay between requests
            time.sleep(0.5)

        return results

    def pdf_to_images(self, pdf_path: str) -> List[Image.Image]:
        """
        Convert PDF pages to images using PyMuPDF.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of PIL Images
        """
        images = []
        pdf_document = fitz.open(pdf_path)

        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            # Convert to 300 DPI for better quality
            mat = fitz.Matrix(4.0, 4.0)  # 4x zoom = ~300 DPI
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)

        pdf_document.close()
        return images

    def has_valid_classification(self, defect_text: str) -> bool:
        """
        Check if defect text contains a valid classification.

        Valid classifications:
        - Geringe Mängel (or geringfügig)
        - erheblicher Mangel
        - gefährlicher Mangel

        Args:
            defect_text: The defect text to validate

        Returns:
            True if defect has valid classification, False otherwise
        """
        defect_lower = defect_text.lower()

        # Check for valid classification patterns
        valid_classifications = [
            'geringe mängel',
            'geringfügig',
            'erheblicher mangel',
            'erhebliche mangel',
            'gefährlicher mangel',
            'gefährliche mangel'
        ]

        return any(classification in defect_lower for classification in valid_classifications)

    def extract_defects_from_pdf(self, pdf_file) -> List[str]:
        """
        Extract defect descriptions from PDF using GPT-4o vision.
        Only extracts defects with valid classification (Geringe/erheblicher/gefährlicher Mangel).

        Args:
            pdf_file: Uploaded PDF file object

        Returns:
            List of extracted defect texts with valid classifications
        """
        try:
            # Save uploaded file temporarily
            temp_path = "/tmp/uploaded_report.pdf"
            with open(temp_path, "wb") as f:
                f.write(pdf_file.getbuffer())

            # Convert PDF to images
            images = self.pdf_to_images(temp_path)

            all_defects = []

            # Process each page
            for page_num, img in enumerate(images, 1):
                st.info(f"Processing page {page_num}/{len(images)}...")

                # Convert image to base64
                buffered = io.BytesIO()
                img.save(buffered, format="PNG")
                img_base64 = base64.b64encode(buffered.getvalue()).decode()

                # Call GPT-4o vision API with logging
                st.info(f"🔍 Calling OpenAI Vision API for page {page_num}...")

                try:
                    response = self.client.chat.completions.create(
                        model="gpt-4o",
                        messages=[
                            {
                                "role": "user",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": """You are analyzing a professional elevator maintenance inspection report.

TASK: Extract technical defect descriptions WITH their classification from this page.

CONTEXT: This is an official safety inspection document for elevator equipment. You are helping extract maintenance findings for professional analysis.

CRITICAL REQUIREMENT:
Each defect MUST include its classification category. Valid classifications are:
- "Geringe Mängel" or "geringfügig" (minor defects)
- "erheblicher Mangel" (significant defect)
- "gefährlicher Mangel" (dangerous defect)

INSTRUCTIONS:
1. Extract ONLY defects that have a classification (Geringe/erheblicher/gefährlicher Mangel)
2. Include the classification in the extracted text
3. SKIP section headers without actual defect descriptions
4. SKIP any text that doesn't have one of the three valid classifications
5. Preserve the original German text exactly as written
6. Return each defect on a new line
7. If no properly classified defects found on this page, return "NO_DEFECTS_FOUND"

EXAMPLES OF VALID DEFECTS:
- "geringfügig: Tür schließt nicht richtig"
- "erheblicher Mangel: Seilbremse defekt"
- "gefährlicher Mangel: Notbremse funktioniert nicht"

IMPORTANT: This is a professional document analysis for maintenance purposes only.

Return ONLY the technical defect descriptions WITH classifications, one per line, without numbering."""
                                    },
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:image/png;base64,{img_base64}"
                                        }
                                    }
                                ]
                            }
                        ],
                        max_tokens=2000,
                        temperature=0.1
                    )

                    # Parse response
                    page_text = response.choices[0].message.content.strip()
                    st.success(f"✅ Page {page_num} processed successfully")

                    # Log the response (visible to all users)
                    with st.expander(f"📋 API Response for Page {page_num}"):
                        st.text(f"Raw response:\n{page_text}")

                except Exception as api_error:
                    st.error(f"❌ API Error on page {page_num}: {str(api_error)}")
                    with st.expander(f"🔍 Full Error Details"):
                        st.code(str(api_error))
                    continue

                if page_text and page_text != "NO_DEFECTS_FOUND":
                    # Split by newlines to get individual defects
                    page_defects = [d.strip() for d in page_text.split('\n') if d.strip()]

                    # Filter defects: MUST have valid classification
                    filtered_defects = []
                    skip_patterns = [
                        'geringfügige mängel festgestellt',
                        'keine mängel',
                        'mängel festgestellt',
                        'gefährliche mängel festgestellt',
                        'erhebliche mängel festgestellt'
                    ]

                    for defect in page_defects:
                        defect_lower = defect.lower().strip()

                        # Skip section headers
                        if any(pattern in defect_lower and len(defect_lower) < 50 for pattern in skip_patterns):
                            continue

                        # CRITICAL: Only accept defects with valid classification
                        if self.has_valid_classification(defect):
                            filtered_defects.append(defect)
                        else:
                            # Log skipped defects for transparency
                            st.warning(f"⚠️ Skipped (no valid classification): {defect[:100]}...")

                    all_defects.extend(filtered_defects)

            return all_defects

        except Exception as e:
            st.error(f"Error extracting defects from PDF: {str(e)}")
            return []

    def analyze_pdf_report(self, pdf_file, history_mode: str = 'validation', progress_callback=None) -> List[Dict]:
        """
        Complete workflow: Extract defects from PDF and map to components.

        Args:
            pdf_file: Uploaded PDF file
            history_mode: 'none', 'validation', or 'full_learning'
            progress_callback: Optional callback for progress updates

        Returns:
            List of analysis results with defects and mapped components
        """
        # Step 1: Extract defects from PDF
        st.info("📄 Extracting defects from PDF...")
        defects = self.extract_defects_from_pdf(pdf_file)

        if not defects:
            st.warning("No defects found in the PDF")
            return []

        st.success(f"✅ Extracted {len(defects)} defects from PDF")

        # Step 2: Analyze each defect
        if history_mode == 'none':
            st.info("🤖 Analyzing defects with AI (fresh analysis - no historical data)...")
        elif history_mode == 'validation':
            st.info("🤖 Analyzing defects with AI (with post-validation)...")
        else:  # full_learning
            st.info("🤖 Analyzing defects with AI (learning from historical patterns)...")

        results = []

        for i, defect_text in enumerate(defects):
            if progress_callback:
                progress_callback(i + 1, len(defects))

            result = self.analyze_defect(defect_text, history_mode=history_mode)
            result['defect_text'] = defect_text
            result['page_number'] = i + 1  # Track which defect number
            results.append(result)

            # Rate limiting
            time.sleep(0.5)

        return results


def get_high_similarity_match_info(result: Dict) -> tuple:
    """
    Check if result has high similarity match (90-100%) and return match info.

    Args:
        result: Analysis result dictionary

    Returns:
        Tuple of (has_match: bool, incident_id: str, similarity: float, link: str)
    """
    similar_examples = result.get('similar_examples', [])
    for example in similar_examples:
        similarity_percent = example.get('similarity', 0) * 100
        if similarity_percent >= 90:
            incident_id = example.get('incident_id', 'Unknown')
            link_url = f"https://liftmanager.io/liftmanager/incident/{incident_id}"
            return (True, incident_id, similarity_percent, link_url)

    return (False, '', 0, '')


def display_analysis_result(result: Dict, defect_text: str) -> None:
    """
    Display analysis result in a nicely formatted way.

    Args:
        result: Analysis result dictionary
        defect_text: Original defect text
    """
    # Check for high similarity match and display notification at top
    has_match, match_id, match_sim, match_link = get_high_similarity_match_info(result)
    high_sim_override = result.get('high_similarity_override', {})

    if has_match:
        # Determine if component was overridden
        override_text = ""
        if high_sim_override:
            override_text = "<br><span style='color: white; font-size: 12px; font-style: italic;'>✓ Component used from historical match</span>"

        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                    padding: 12px 16px;
                    border-radius: 10px;
                    margin-bottom: 16px;
                    box-shadow: 0 4px 8px rgba(245, 158, 11, 0.3);
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    flex-wrap: wrap;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 20px;">🔔</span>
                <div>
                    <strong style="color: white; font-size: 15px;">High Similarity Match! (90-100%)</strong><br>
                    <span style="color: white; font-size: 13px;">{match_sim:.1f}% | ID: {match_id}</span>
                    {override_text}
                </div>
            </div>
            <a href="{match_link}" target="_blank"
               style="background: white;
                      color: #d97706;
                      padding: 6px 14px;
                      border-radius: 6px;
                      text-decoration: none;
                      font-weight: 600;
                      font-size: 13px;
                      white-space: nowrap;
                      margin-top: 8px;
                      display: inline-block;
                      box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                Open in LiftManager →
            </a>
        </div>
        """, unsafe_allow_html=True)

    # Determine confidence level
    confidence = result.get('confidence', 0)
    if confidence >= 8:
        conf_class = "confidence-high"
        conf_color = "🟢"
    elif confidence >= 6:
        conf_class = "confidence-medium"
        conf_color = "🟡"
    else:
        conf_class = "confidence-low"
        conf_color = "🔴"

    # Display defect text with translation
    st.subheader("📋 Defect Description")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**🇩🇪 German (Original)**")
        st.text_area("Copy German text:", value=defect_text, height=120, key=f"defect_de_{id(result)}")

    with col2:
        st.markdown("**🇬🇧 English (Translation)**")
        # Get English translation from result if available
        defect_en = result.get('defect_text_en', '')
        if not defect_en:
            # Translate on the fly if not already translated
            try:
                # Get mapper client from session state
                if 'mapper' in st.session_state:
                    translation_response = st.session_state.mapper.client.chat.completions.create(
                        model="gpt-4o",
                        messages=[{
                            "role": "user",
                            "content": f"Translate this German elevator defect to English:\n\n{defect_text}\n\nReturn only the English translation, no explanations."
                        }],
                        temperature=0.3,
                        max_tokens=300
                    )
                    defect_en = translation_response.choices[0].message.content.strip()
                else:
                    defect_en = defect_text
            except:
                defect_en = defect_text

        st.text_area("Copy English text:", value=defect_en, height=120, key=f"defect_en_{id(result)}")

    # Display results
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("🔧 Mapped Components")
        components = result.get('components', [])
        if components:
            # Show German component
            st.markdown("**🇩🇪 German:**")
            components_html = " ".join([f'<span class="component-tag">{comp}</span>' for comp in components])
            st.markdown(components_html, unsafe_allow_html=True)

            # Translate and show English component
            st.markdown("**🇬🇧 English:**")
            component_de = ', '.join(components)
            component_en = result.get('component_en', '')
            if not component_en:
                # Translate on the fly
                try:
                    if 'mapper' in st.session_state:
                        translation_response = st.session_state.mapper.client.chat.completions.create(
                            model="gpt-4o",
                            messages=[{
                                "role": "user",
                                "content": f"Translate this German elevator component to English:\n\n{component_de}\n\nReturn only the English translation, no explanations."
                            }],
                            temperature=0.3,
                            max_tokens=100
                        )
                        component_en = translation_response.choices[0].message.content.strip()
                    else:
                        component_en = component_de
                except:
                    component_en = component_de

            components_en_html = " ".join([f'<span class="component-tag">{comp.strip()}</span>' for comp in component_en.split(',')])
            st.markdown(components_en_html, unsafe_allow_html=True)
        else:
            st.warning("No components identified")

    with col2:
        st.subheader(f"{conf_color} Confidence Score")
        st.progress(confidence / 10)
        st.markdown(f"**{confidence}/10**")

        # Show validation boost/penalty if available
        validation = result.get('validation')
        original_conf = result.get('original_confidence')
        if validation and original_conf is not None:
            if confidence > original_conf:
                st.success(f"✅ Boosted from {original_conf}/10")
            elif confidence < original_conf:
                st.warning(f"⚠️ Reduced from {original_conf}/10")

    # Display AI validation results if available
    validation = result.get('validation')
    if validation and validation.get('validation_status') != 'NO_VALIDATION':
        st.divider()
        st.subheader("🤖 AI-Powered Validation")

        status = validation['validation_status']
        reasoning = validation.get('reasoning', 'No reasoning provided')

        # Modern validation badge
        if status == 'CONFIRMED':
            badge_class = "validation-confirmed"
            icon = "✓"
            message = "AI validates this component assignment based on historical patterns"
        elif status == 'REASONABLE':
            badge_class = "validation-reasonable"
            icon = "~"
            message = "AI finds this assignment acceptable"
        else:  # QUESTIONABLE
            badge_class = "validation-questionable"
            icon = "!"
            message = "AI suggests manual review"

        st.markdown(f"""
        <div style="background: white; border-radius: 12px; padding: 20px; margin: 16px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
                <span class="validation-badge {badge_class}">
                    {icon} {status}
                </span>
                <span style="color: #6b7280; font-size: 14px;">{message}</span>
            </div>
            <div style="color: #374151; font-size: 14px; line-height: 1.6;">
                <strong>Reasoning:</strong> {reasoning}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Display reasoning
    st.subheader("💡 Reasoning")

    tab1, tab2 = st.tabs(["🇩🇪 German", "🇬🇧 English"])

    with tab1:
        reasoning_de = result.get('reasoning', 'No reasoning provided')
        st.markdown(f'<div class="{conf_class}">{reasoning_de}</div>', unsafe_allow_html=True)

    with tab2:
        reasoning_en = result.get('reasoning_english', result.get('reasoning', 'No reasoning provided'))
        st.markdown(f'<div class="{conf_class}">{reasoning_en}</div>', unsafe_allow_html=True)

    # Display similar examples if available
    similar_examples = result.get('similar_examples', [])
    if similar_examples:
        with st.expander(f"📚 Similar Historical Examples ({len(similar_examples)} found)"):
            for i, example in enumerate(similar_examples, 1):
                st.markdown(f"**Example {i}** (Similarity: {example['similarity']:.1%})")
                st.text(f"Defect: {example['defect_text'][:200]}...")
                st.info(f"Components: {example['components']}")
                st.divider()


def reset_application():
    """Reset user inputs and results only (keep databases loaded)."""
    # Only clear user input-related session state keys
    # DO NOT clear: 'mapper', 'storung_mapper', 'data_loaded', 'storung_data_loaded'
    keys_to_clear = [
        'pdf_results', 'text_results', 'storung_results',
        'search_queries', 'uploaded_pdf', 'defect_text', 'multiple_defects'
    ]

    for key in keys_to_clear:
        if key in st.session_state:
            del st.session_state[key]

    st.success("✅ Application reset! All inputs and results cleared.")
    time.sleep(1)
    st.rerun()


def main():
    """Main Streamlit application."""

    # Modern hero section with reset button
    col1, col2, col3 = st.columns([1, 6, 1])

    with col1:
        st.write("")  # Spacing

    with col2:
        st.markdown("""
            <div style="text-align: center; padding: 2rem 0 1rem 0;">
                <h1 style="font-size: 3rem; font-weight: 700; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 1rem;">
                    Defect-Component Mapper
                </h1>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        if st.button("🔄 Reset", help="Clear all data and reset to default view", use_container_width=True):
            reset_application()

    st.divider()

    # Sidebar - Configuration
    with st.sidebar:
        st.header("⚙️ System Status")

        # API Key - Auto-load from secrets
        try:
            api_key = st.secrets["OPENAI_API_KEY"]
            st.success("✅ API Key: Loaded")
        except:
            api_key = st.text_input(
                "OpenAI API Key",
                type="password",
                help="Enter your OpenAI API key"
            )
            if not api_key:
                st.warning("⚠️ Please enter your OpenAI API key")
                st.stop()

        # Initialize mappers with embedded data on first load
        if 'mapper' not in st.session_state:
            st.session_state.mapper = DefectComponentMapper(api_key)
            st.session_state.storung_mapper = DefectComponentMapper(api_key)
            st.session_state.data_loaded = False
            st.session_state.storung_data_loaded = False

        # Auto-load embedded data if not loaded
        if not st.session_state.data_loaded:
            with st.spinner("Loading embedded databases..."):
                components_df, defects_df, storung_df = get_embedded_data()
                if components_df is not None and defects_df is not None:
                    # Load Prüfung data
                    success, message = st.session_state.mapper.load_data(
                        components_df=components_df,
                        defects_df=defects_df
                    )
                    if success:
                        st.session_state.data_loaded = True
                        st.success("✅ Prüfung Databases: Loaded")
                    else:
                        st.error(message)

                    # Load Störung data
                    if storung_df is not None:
                        success_storung, message_storung = st.session_state.storung_mapper.load_data(
                            components_df=components_df,
                            defects_df=storung_df
                        )
                        if success_storung:
                            st.session_state.storung_data_loaded = True
                            st.success("✅ Störung Database: Loaded")
                        else:
                            st.error(message_storung)
        else:
            st.success("✅ Prüfung Databases: Loaded")
            if st.session_state.storung_data_loaded:
                st.success("✅ Störung Database: Loaded")

        st.divider()

        # Unified Admin Configuration Section
        with st.expander("🔐 Admin Configuration", expanded=False):
            st.markdown("""
            <div style="background: #fef3c7; padding: 12px; border-radius: 8px; margin-bottom: 16px;">
                <strong style="color: #92400e;">⚠️ Admin Access Required</strong><br/>
                <small style="color: #78350f;">Update API keys and databases</small>
            </div>
            """, unsafe_allow_html=True)

            # Initialize admin auth state
            if 'admin_authenticated' not in st.session_state:
                st.session_state.admin_authenticated = False

            # Admin authentication
            st.markdown("**🔑 Admin Login:**")
            admin_username = st.text_input("Username", key="admin_user", placeholder="Enter admin username")
            admin_password = st.text_input("Password", type="password", key="admin_pass", placeholder="Enter admin password")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔓 Verify", type="primary", use_container_width=True):
                    if check_admin_login(admin_username, admin_password):
                        st.session_state.admin_authenticated = True
                        st.success("✅ Admin verified!")
                        st.rerun()
                    else:
                        st.session_state.admin_authenticated = False
                        st.error("❌ Invalid credentials")

            # Show admin options only if authenticated
            if st.session_state.admin_authenticated:
                st.divider()
                st.success("🔓 **Admin Access Granted**")

                # Tab layout for different admin operations
                admin_tab1, admin_tab2, admin_tab3 = st.tabs(["🔑 API Key", "📊 Prüfung Databases", "🔧 Störung Database"])

                # Tab 1: API Key Update
                with admin_tab1:
                    st.markdown("**Update OpenAI API Key:**")
                    new_api_key = st.text_input(
                        "New API Key",
                        type="password",
                        placeholder="sk-...",
                        key="new_api_key",
                        help="Enter new OpenAI API key"
                    )

                    if st.button("💾 Update API Key", type="secondary", use_container_width=True):
                        if new_api_key and new_api_key.startswith("sk-"):
                            try:
                                # Reinitialize both mappers with new API key
                                st.session_state.mapper = DefectComponentMapper(new_api_key)
                                st.session_state.storung_mapper = DefectComponentMapper(new_api_key)

                                # Reload data with new mappers
                                components_df, defects_df, storung_df = get_embedded_data()

                                # Reload Prüfung data
                                if st.session_state.data_loaded:
                                    success, message = st.session_state.mapper.load_data(
                                        components_df=components_df,
                                        defects_df=defects_df
                                    )
                                    if success:
                                        st.success("✅ Prüfung data reloaded!")
                                    else:
                                        st.error(f"❌ Error reloading Prüfung data: {message}")

                                # Reload Störung data
                                if st.session_state.storung_data_loaded:
                                    success_storung, message_storung = st.session_state.storung_mapper.load_data(
                                        components_df=components_df,
                                        defects_df=storung_df
                                    )
                                    if success_storung:
                                        st.success("✅ Störung data reloaded!")
                                    else:
                                        st.error(f"❌ Error reloading Störung data: {message_storung}")

                                st.success("✅ API Key updated successfully for both mappers!")
                                st.info("💡 Note: Update .streamlit/secrets.toml to persist this change")
                            except Exception as e:
                                st.error(f"❌ Error updating API key: {str(e)}")
                        else:
                            st.warning("⚠️ Please enter a valid OpenAI API key (starts with 'sk-')")

                # Tab 2: Database Update
                with admin_tab2:
                    st.markdown("**Upload New Database Files:**")

                    uploaded_components = st.file_uploader(
                        "Components File",
                        type=['xlsx'],
                        help="Upload new T_MD_COMPONENTS.xlsx",
                        key="components_upload"
                    )

                    uploaded_defects = st.file_uploader(
                        "Defects File",
                        type=['xlsx'],
                        help="Upload new Defects_Component.xlsx",
                        key="defects_upload"
                    )

                    if st.button("🔄 Update Databases", type="secondary", use_container_width=True):
                        if uploaded_components and uploaded_defects:
                            with st.spinner("Updating databases..."):
                                try:
                                    # Read uploaded files
                                    new_components_df = pd.read_excel(uploaded_components)
                                    new_defects_df = pd.read_excel(uploaded_defects)

                                    # Load new data
                                    success, message = st.session_state.mapper.load_data(
                                        components_df=new_components_df,
                                        defects_df=new_defects_df
                                    )

                                    if success:
                                        st.session_state.data_loaded = True
                                        st.success("✅ Databases updated successfully!")
                                        st.balloons()
                                        # Reset admin auth after successful update
                                        st.session_state.admin_authenticated = False
                                    else:
                                        st.error(message)
                                except Exception as e:
                                    st.error(f"❌ Error updating databases: {str(e)}")
                        else:
                            st.warning("⚠️ Please upload both files to update")

                # Tab 3: Störung Database Update
                with admin_tab3:
                    st.markdown("**Upload New Störung Database File:**")
                    st.info("ℹ️ Störung database uses the same component definitions (T_MD_COMPONENTS.xlsx)")

                    uploaded_storung = st.file_uploader(
                        "Störung Database File",
                        type=['xlsx'],
                        help="Upload new storung.xlsx",
                        key="storung_upload"
                    )

                    if st.button("🔄 Update Störung Database", type="secondary", use_container_width=True):
                        if uploaded_storung:
                            with st.spinner("Updating störung database..."):
                                try:
                                    # Read uploaded file
                                    new_storung_df = pd.read_excel(uploaded_storung)

                                    # Transform störung dataframe to match expected format
                                    if 'IMINC_MEASURE' in new_storung_df.columns:
                                        new_storung_df = new_storung_df.rename(columns={'IMINC_MEASURE': 'IMASM_DEFECTS'})

                                    # Get current components
                                    components_df = st.session_state.storung_mapper.components_df

                                    # Load new data
                                    success, message = st.session_state.storung_mapper.load_data(
                                        components_df=components_df,
                                        defects_df=new_storung_df
                                    )

                                    if success:
                                        st.session_state.storung_data_loaded = True
                                        st.success("✅ Störung database updated successfully!")
                                        st.balloons()
                                        # Reset admin auth after successful update
                                        st.session_state.admin_authenticated = False
                                    else:
                                        st.error(message)
                                except Exception as e:
                                    st.error(f"❌ Error updating störung database: {str(e)}")
                        else:
                            st.warning("⚠️ Please upload störung database file to update")

                st.divider()

                # Logout button
                if st.button("🔒 Lock Admin Configuration", type="secondary", use_container_width=True):
                    st.session_state.admin_authenticated = False
                    st.rerun()

    # Main content
    if not st.session_state.data_loaded:
        st.info("⏳ Loading embedded databases...")
        st.stop()

    # Tabs for different functionalities
    tab1, tab2, tab3, tab4 = st.tabs(["📄 Prüfung (PDF)", "✏️ Prüfung (Text)", "🔧 Störung", "🔍 Search History"])

    # Tab 1: PDF Upload Mode
    with tab1:
        st.header("📄 Upload PDF Inspection Report")
        st.markdown("Upload a PDF report and the system will extract defects and map them to components automatically.")

        # PDF Upload
        uploaded_pdf = st.file_uploader(
            "Choose PDF Report",
            type=['pdf'],
            help="Upload elevator inspection report in PDF format"
        )

        if uploaded_pdf:
            st.success(f"✅ Uploaded: {uploaded_pdf.name}")

            # Hardcoded validation mode (no user selection)
            history_mode_pdf = 'validation'

            process_pdf_button = st.button("🚀 Process PDF Report", type="primary", use_container_width=True)

            if process_pdf_button:
                # Progress tracking
                progress_bar = st.progress(0)
                status_text = st.empty()

                def update_progress(current, total):
                    progress = current / total
                    progress_bar.progress(progress)
                    status_text.text(f"Analyzing defect {current}/{total}...")

                # Process PDF
                with st.spinner("Processing PDF report..."):
                    results = st.session_state.mapper.analyze_pdf_report(
                        uploaded_pdf,
                        history_mode=history_mode_pdf,
                        progress_callback=update_progress
                    )

                if results:
                    status_text.text("✅ Processing complete!")

                    # Display results summary
                    st.divider()
                    st.subheader("📊 Results Summary")

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Defects Extracted", len(results))
                    with col2:
                        avg_confidence = sum(r.get('confidence', 0) for r in results) / len(results)
                        st.metric("Avg Confidence", f"{avg_confidence:.1f}/10")
                    with col3:
                        total_components = len(set(comp for r in results for comp in r.get('components', [])))
                        st.metric("Unique Components", total_components)

                    # Create results dataframe with translations
                    results_data = []
                    for i, result in enumerate(results, 1):
                        defect_de = result['defect_text']
                        component_de = ', '.join(result.get('components', []))

                        # Translate defect and component to English using GPT-4o
                        try:
                            translation_response = st.session_state.mapper.client.chat.completions.create(
                                model="gpt-4o",
                                messages=[{
                                    "role": "user",
                                    "content": f"""Translate the following German elevator defect and component to English:

DEFECT (German): {defect_de}
COMPONENT (German): {component_de}

Respond in JSON format:
{{
  "defect_en": "English translation of defect",
  "component_en": "English translation of component"
}}"""
                                }],
                                temperature=0.3,
                                max_tokens=500
                            )

                            translation_text = translation_response.choices[0].message.content.strip()
                            if translation_text.startswith('```json'):
                                translation_text = translation_text.split('```json')[1].split('```')[0].strip()
                            elif translation_text.startswith('```'):
                                translation_text = translation_text.split('```')[1].split('```')[0].strip()

                            translation = json.loads(translation_text)
                            defect_en = translation.get('defect_en', defect_de)
                            component_en = translation.get('component_en', component_de)
                        except:
                            defect_en = defect_de
                            component_en = component_de

                        results_data.append({
                            'Defect #': i,
                            'Defect Text (DE)': defect_de,
                            'Defect Text (EN)': defect_en,
                            'Component (DE)': component_de,
                            'Component (EN)': component_en,
                            'Confidence': result.get('confidence', 0),
                            'Reasoning': result.get('reasoning_english', result.get('reasoning', ''))
                        })

                    results_df = pd.DataFrame(results_data)

                    # Display results table
                    st.subheader("📋 Extracted Defects & Components")

                    # Configure column settings for better display
                    column_config = {
                        "Defect #": st.column_config.NumberColumn("Defect #", width="small"),
                        "Defect Text (DE)": st.column_config.TextColumn("Defect Text (DE)", width="large"),
                        "Defect Text (EN)": st.column_config.TextColumn("Defect Text (EN)", width="large"),
                        "Component (DE)": st.column_config.TextColumn("Component (DE)", width="medium"),
                        "Component (EN)": st.column_config.TextColumn("Component (EN)", width="medium"),
                        "Confidence": st.column_config.NumberColumn("Confidence", format="%d/10", width="small"),
                        "Reasoning": st.column_config.TextColumn("Reasoning", width="large")
                    }

                    st.dataframe(results_df, use_container_width=True, column_config=column_config)

                    # Display unique components
                    st.divider()
                    st.subheader("🔧 Unique Components Found")
                    unique_components = sorted(set(comp for r in results for comp in r.get('components', [])))

                    col1, col2 = st.columns([2, 1])
                    with col1:
                        st.markdown("**Components identified in this report:**")
                        for comp in unique_components:
                            st.markdown(f"- **{comp}**")
                    with col2:
                        st.metric("Total Unique Components", len(unique_components))

                    # Copyable list of unique components
                    components_text = "\n".join(unique_components)
                    st.text_area("📋 Copy Components List:", value=components_text, height=200, key="unique_components_copy")

                    # Export to Excel
                    output = io.BytesIO()
                    with pd.ExcelWriter(output, engine='openpyxl') as writer:
                        results_df.to_excel(writer, index=False, sheet_name='Results')

                    st.download_button(
                        label="📥 Download Results as Excel",
                        data=output.getvalue(),
                        file_name=f"pdf_analysis_results_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )

                    # Show individual results
                    with st.expander("🔍 View Individual Results"):
                        for i, result in enumerate(results, 1):
                            st.markdown(f"### Defect {i}")
                            display_analysis_result(result, result['defect_text'])
                            st.divider()
        else:
            st.info("👆 Upload a PDF file to begin processing")

    # Tab 2: Text Input Mode
    with tab2:
        st.header("✏️ Enter Defect Text")
        st.markdown("Type or paste defect descriptions directly and get component mappings.")

        # Input methods
        input_method = st.radio(
            "Input Method",
            ["Single Defect", "Multiple Defects", "Upload Excel File"],
            horizontal=True
        )

        defects_to_process = []

        if input_method == "Single Defect":
            single_defect_input = st.text_area(
                "Enter Defect Description",
                height=150,
                placeholder="Enter the defect description in German...",
                help="Enter a single elevator defect description"
            )
            if single_defect_input:
                defects_to_process = [single_defect_input.strip()]

        elif input_method == "Multiple Defects":
            # Initialize session state for multiple defects
            if 'prufung_defects' not in st.session_state:
                st.session_state.prufung_defects = ['']

            st.markdown("**Add defect descriptions (one per field):**")

            # Display all defect input fields
            for i in range(len(st.session_state.prufung_defects)):
                col1, col2 = st.columns([20, 1])
                with col1:
                    defect_value = st.text_area(
                        f"Defect {i+1}",
                        value=st.session_state.prufung_defects[i],
                        height=100,
                        placeholder=f"Enter defect {i+1} description...",
                        key=f"prufung_defect_{i}"
                    )
                    st.session_state.prufung_defects[i] = defect_value
                with col2:
                    # Remove button (only show if more than 1 defect)
                    if len(st.session_state.prufung_defects) > 1:
                        st.markdown("<br>", unsafe_allow_html=True)  # Add spacing to align with text area
                        if st.button("🗑️", key=f"remove_prufung_{i}", help="Remove this defect"):
                            st.session_state.prufung_defects.pop(i)
                            st.rerun()

            # Add new defect button
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                if st.button("➕ Add Another Defect", type="secondary", use_container_width=True):
                    st.session_state.prufung_defects.append('')
                    st.rerun()

            # Collect non-empty defects
            defects_to_process = [d.strip() for d in st.session_state.prufung_defects if d.strip()]
        else:
            st.info("""
            📋 **Excel File Requirements:**
            - File must contain at least one column with defect descriptions
            - Each row = one defect
            - Column can have any name (you'll select it below)
            - Example format:

            | Defect_Description |
            |-------------------|
            | Tür defekt |
            | Licht ausgefallen |
            | Steuerung ausgefallen |
            """)

            uploaded_file = st.file_uploader(
                "Upload Excel file with defects",
                type=['xlsx'],
                help="Upload an Excel file with a column containing defect descriptions"
            )
            if uploaded_file:
                df = pd.read_excel(uploaded_file)
                st.write("Preview:")
                st.dataframe(df.head(), use_container_width=True)

                defect_column = st.selectbox("Select defect column", df.columns)
                if defect_column:
                    defects_to_process = df[defect_column].dropna().astype(str).tolist()

        # Display count (validation mode is hardcoded)
        if defects_to_process:
            st.info(f"📊 {len(defects_to_process)} defects ready to process")

            # Hardcoded validation mode (no user selection)
            history_mode_text = 'validation'

        # Process button
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            process_button = st.button(
                f"🚀 Process {len(defects_to_process)} Defects" if defects_to_process else "🚀 Process Defects",
                type="primary",
                use_container_width=True,
                key="process_text_defects"
            )

        if process_button:
            if not defects_to_process:
                st.error("⚠️ Please enter at least one defect description before processing.")
            else:
                # Progress tracking
                progress_bar = st.progress(0)
                status_text = st.empty()

                def update_progress(current, total):
                    progress = current / total
                    progress_bar.progress(progress)
                    status_text.text(f"Processing {current}/{total} defects...")

                # Process defects
                with st.spinner("Processing defects..."):
                    results = st.session_state.mapper.batch_analyze_defects(
                        defects_to_process,
                        history_mode=history_mode_text,
                        progress_callback=update_progress
                    )

                status_text.text("✅ Processing complete!")

                # Display results summary
                st.subheader("📊 Results Summary")

                col1, col2, col3 = st.columns(3)
                with col1:
                    avg_confidence = sum(r.get('confidence', 0) for r in results) / len(results)
                    st.metric("Average Confidence", f"{avg_confidence:.1f}/10")

                with col2:
                    high_conf = sum(1 for r in results if r.get('confidence', 0) >= 8)
                    st.metric("High Confidence", f"{high_conf}/{len(results)}")

                with col3:
                    total_components = sum(len(r.get('components', [])) for r in results)
                    st.metric("Total Components Mapped", total_components)

                # Create results dataframe with translations
                results_data = []
                for i, result in enumerate(results, 1):
                    defect_de = result['defect_text']
                    component_de = ', '.join(result.get('components', []))

                    # Translate defect and component to English using GPT-4o
                    try:
                        translation_response = st.session_state.mapper.client.chat.completions.create(
                            model="gpt-4o",
                            messages=[{
                                "role": "user",
                                "content": f"""Translate the following German elevator defect and component to English:

DEFECT (German): {defect_de}
COMPONENT (German): {component_de}

Respond in JSON format:
{{
  "defect_en": "English translation of defect",
  "component_en": "English translation of component"
}}"""
                            }],
                            temperature=0.3,
                            max_tokens=500
                        )

                        translation_text = translation_response.choices[0].message.content.strip()
                        if translation_text.startswith('```json'):
                            translation_text = translation_text.split('```json')[1].split('```')[0].strip()
                        elif translation_text.startswith('```'):
                            translation_text = translation_text.split('```')[1].split('```')[0].strip()

                        translation = json.loads(translation_text)
                        defect_en = translation.get('defect_en', defect_de)
                        component_en = translation.get('component_en', component_de)
                    except:
                        defect_en = defect_de
                        component_en = component_de

                    results_data.append({
                        'Defect #': i,
                        'Defect Text (DE)': defect_de,
                        'Defect Text (EN)': defect_en,
                        'Component (DE)': component_de,
                        'Component (EN)': component_en,
                        'Confidence': result.get('confidence', 0),
                        'Reasoning': result.get('reasoning_english', result.get('reasoning', ''))
                    })

                results_df = pd.DataFrame(results_data)

                # Display results table
                st.subheader("📋 Detailed Results")

                # Configure column settings
                column_config = {
                    "Defect #": st.column_config.NumberColumn("Defect #", width="small"),
                    "Defect Text (DE)": st.column_config.TextColumn("Defect Text (DE)", width="large"),
                    "Defect Text (EN)": st.column_config.TextColumn("Defect Text (EN)", width="large"),
                    "Component (DE)": st.column_config.TextColumn("Component (DE)", width="medium"),
                    "Component (EN)": st.column_config.TextColumn("Component (EN)", width="medium"),
                    "Confidence": st.column_config.NumberColumn("Confidence", format="%d/10", width="small"),
                    "Reasoning": st.column_config.TextColumn("Reasoning", width="large")
                }

                st.dataframe(results_df, use_container_width=True, column_config=column_config)

                # Display unique components
                st.divider()
                st.subheader("🔧 Unique Components Found")
                unique_components = sorted(set(comp for r in results for comp in r.get('components', [])))

                col1, col2 = st.columns([2, 1])
                with col1:
                    st.markdown("**Components identified:**")
                    for comp in unique_components:
                        st.markdown(f"- **{comp}**")
                with col2:
                    st.metric("Total Unique Components", len(unique_components))

                # Copyable list of unique components
                components_text = "\n".join(unique_components)
                st.text_area("📋 Copy Components List:", value=components_text, height=200, key="unique_components_text_copy")

                # Export to Excel
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    results_df.to_excel(writer, index=False, sheet_name='Results')

                st.download_button(
                    label="📥 Download Results as Excel",
                    data=output.getvalue(),
                    file_name=f"defect_mapping_results_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

                # Show individual results
                with st.expander("🔍 View Individual Results"):
                    for i, result in enumerate(results):
                        st.markdown(f"### Result {i+1}")
                        display_analysis_result(result, result['defect_text'])
                        st.divider()

    # Tab 3: Störung Analysis Mode
    with tab3:
        st.header("🔧 Störung (Disturbance) Report Analysis")
        st.markdown("Enter disturbance report descriptions directly and get component mappings.")

        # Check if störung data is loaded
        if not st.session_state.storung_data_loaded:
            st.warning("⚠️ Störung database not loaded. Please wait or contact admin.")
            st.stop()

        # Input methods
        input_method_storung = st.radio(
            "Input Method",
            ["Single Störung", "Multiple Störungen", "Upload Excel File"],
            horizontal=True,
            key="storung_input_method"
        )

        storung_to_process = []

        if input_method_storung == "Single Störung":
            single_storung_input = st.text_area(
                "Enter Störung Description",
                height=150,
                placeholder="Enter the disturbance description in German...",
                help="Enter a single elevator disturbance description",
                key="single_storung_text"
            )
            if single_storung_input:
                storung_to_process = [single_storung_input.strip()]

        elif input_method_storung == "Multiple Störungen":
            # Initialize session state for multiple störungen
            if 'storung_defects' not in st.session_state:
                st.session_state.storung_defects = ['']

            st.markdown("**Add störung descriptions (one per field):**")

            # Display all störung input fields
            for i in range(len(st.session_state.storung_defects)):
                col1, col2 = st.columns([20, 1])
                with col1:
                    storung_value = st.text_area(
                        f"Störung {i+1}",
                        value=st.session_state.storung_defects[i],
                        height=100,
                        placeholder=f"Enter störung {i+1} description...",
                        key=f"storung_defect_{i}"
                    )
                    st.session_state.storung_defects[i] = storung_value
                with col2:
                    # Remove button (only show if more than 1 störung)
                    if len(st.session_state.storung_defects) > 1:
                        st.markdown("<br>", unsafe_allow_html=True)  # Add spacing to align with text area
                        if st.button("🗑️", key=f"remove_storung_{i}", help="Remove this störung"):
                            st.session_state.storung_defects.pop(i)
                            st.rerun()

            # Add new störung button
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                if st.button("➕ Add Another Störung", type="secondary", use_container_width=True, key="add_storung_btn"):
                    st.session_state.storung_defects.append('')
                    st.rerun()

            # Collect non-empty störungen
            storung_to_process = [d.strip() for d in st.session_state.storung_defects if d.strip()]
        else:
            st.info("""
            📋 **Excel File Requirements:**
            - File must contain at least one column with störung descriptions
            - Each row = one störung
            - Column can have any name (you'll select it below)
            - Example format:

            | Störung_Description |
            |-------------------|
            | Tasterrahmen defekt |
            | Aufzug steht zwischen 2. und 3. OG |
            | Notbeleuchtung funktioniert nicht |
            """)

            uploaded_storung_file = st.file_uploader(
                "Upload Excel file with störungen",
                type=['xlsx'],
                help="Upload an Excel file with a column containing störung descriptions",
                key="storung_excel_upload"
            )
            if uploaded_storung_file:
                df_storung = pd.read_excel(uploaded_storung_file)
                st.write("Preview:")
                st.dataframe(df_storung.head(), use_container_width=True)

                storung_column = st.selectbox("Select störung column", df_storung.columns, key="storung_col_select")
                if storung_column:
                    storung_to_process = df_storung[storung_column].dropna().astype(str).tolist()

        # Display count (validation mode is hardcoded)
        if storung_to_process:
            st.info(f"📊 {len(storung_to_process)} störungen ready to process")

            # Hardcoded validation mode (no user selection)
            history_mode_storung = 'validation'

        # Process button
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            process_storung_button = st.button(
                f"🚀 Process {len(storung_to_process)} Störungen" if storung_to_process else "🚀 Process Störungen",
                type="primary",
                use_container_width=True,
                key="process_storung_button"
            )

        if process_storung_button:
            if not storung_to_process:
                st.error("⚠️ Please enter at least one störung description before processing.")
            else:
                # Progress tracking
                progress_bar_storung = st.progress(0)
                status_text_storung = st.empty()

                def update_progress_storung(current, total):
                    progress = current / total
                    progress_bar_storung.progress(progress)
                    status_text_storung.text(f"Processing {current}/{total} störungen...")

                # Process störungen
                with st.spinner("Processing störungen..."):
                    results_storung = st.session_state.storung_mapper.batch_analyze_defects(
                        storung_to_process,
                        history_mode=history_mode_storung,
                        progress_callback=update_progress_storung
                    )

                status_text_storung.text("✅ Processing complete!")

                # Display results summary
                st.subheader("📊 Results Summary")

                col1, col2, col3 = st.columns(3)
                with col1:
                    avg_confidence_storung = sum(r.get('confidence', 0) for r in results_storung) / len(results_storung)
                    st.metric("Average Confidence", f"{avg_confidence_storung:.1f}/10")

                with col2:
                    high_conf_storung = sum(1 for r in results_storung if r.get('confidence', 0) >= 8)
                    st.metric("High Confidence", f"{high_conf_storung}/{len(results_storung)}")

                with col3:
                    unique_components_storung = set()
                    for r in results_storung:
                        unique_components_storung.update(r.get('components', []))
                    st.metric("Unique Components", len(unique_components_storung))

                # Create results table with translations
                st.subheader("📋 Detailed Results")

                results_data_storung = []
                for i, result in enumerate(results_storung, 1):
                    defect_text_de = result['defect_text']
                    defect_text_en = result.get('defect_text_english', '')

                    # Translate if not already translated
                    if not defect_text_en:
                        try:
                            defect_text_en = st.session_state.storung_mapper.translate_text(defect_text_de)
                        except:
                            defect_text_en = defect_text_de

                    components = result.get('components', [])
                    component_de = components[0] if components else "N/A"

                    # Translate component
                    try:
                        component_en = st.session_state.storung_mapper.translate_text(component_de)
                    except:
                        component_en = component_de

                    confidence = result.get('confidence', 0)
                    reasoning_en = result.get('reasoning_english', result.get('reasoning', 'N/A'))

                    results_data_storung.append({
                        'Störung #': i,
                        'Störung Text (DE)': defect_text_de,
                        'Störung Text (EN)': defect_text_en,
                        'Component (DE)': component_de,
                        'Component (EN)': component_en,
                        'Confidence': f"{confidence}/10",
                        'Reasoning (EN)': reasoning_en
                    })

                results_df_storung = pd.DataFrame(results_data_storung)

                # Display with optimized column widths
                st.dataframe(
                    results_df_storung,
                    use_container_width=True,
                    column_config={
                        'Störung #': st.column_config.NumberColumn(width="small"),
                        'Störung Text (DE)': st.column_config.TextColumn(width="medium"),
                        'Störung Text (EN)': st.column_config.TextColumn(width="medium"),
                        'Component (DE)': st.column_config.TextColumn(width="medium"),
                        'Component (EN)': st.column_config.TextColumn(width="medium"),
                        'Confidence': st.column_config.TextColumn(width="small"),
                        'Reasoning (EN)': st.column_config.TextColumn(width="large")
                    }
                )

                # Unique components section
                st.subheader("🔍 Unique Components Found")
                unique_comps_list_storung = sorted(list(unique_components_storung))

                cols_storung = st.columns(3)
                for idx, comp in enumerate(unique_comps_list_storung):
                    with cols_storung[idx % 3]:
                        st.markdown(f"• **{comp}**")

                # Copyable list
                st.text_area(
                    "Copyable Component List",
                    value="\n".join(unique_comps_list_storung),
                    height=150,
                    key="storung_unique_comps_copy"
                )

                # Excel export
                st.subheader("📥 Export Results")
                output_storung = io.BytesIO()
                with pd.ExcelWriter(output_storung, engine='openpyxl') as writer:
                    results_df_storung.to_excel(writer, index=False, sheet_name='Störung Results')
                output_storung.seek(0)

                st.download_button(
                    label="📥 Download Results as Excel",
                    data=output_storung.getvalue(),
                    file_name=f"storung_mapping_results_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

                # Show individual results
                with st.expander("🔍 View Individual Results"):
                    for i, result in enumerate(results_storung):
                        st.markdown(f"### Result {i+1}")
                        display_analysis_result(result, result['defect_text'])
                        st.divider()

    # Tab 4: Historical Data Search
    with tab4:
        st.header("🔍 Search Historical Data")
        st.markdown("Search through historical defect records to find similar examples with similarity scores.")

        # Database selection
        search_database = st.radio(
            "Select Database to Search",
            ["Prüfung Records", "Störung Records"],
            horizontal=True
        )

        # Select appropriate mapper
        if search_database == "Prüfung Records":
            search_mapper = st.session_state.mapper
            database_name = "Prüfung"
            record_count = len(search_mapper.defects_df) if search_mapper.defects_df is not None else 0
        else:
            search_mapper = st.session_state.storung_mapper
            database_name = "Störung"
            record_count = len(search_mapper.defects_df) if search_mapper.defects_df is not None else 0

        st.info(f"📊 Searching through **{record_count:,}** historical {database_name} records")

        # Input method selection
        search_input_method = st.radio(
            "Search Input Method",
            ["Single Query", "Multiple Queries"],
            horizontal=True,
            key="search_input_method"
        )

        search_queries = []

        if search_input_method == "Single Query":
            # Search input
            search_query = st.text_area(
                "Enter your defect/störung description to search",
                height=150,
                placeholder="Enter a defect or störung description to find similar historical examples...",
                help="The system will find the most similar records from the historical database"
            )
            if search_query:
                search_queries = [search_query.strip()]
        else:
            # Multiple queries
            if 'search_queries' not in st.session_state:
                st.session_state.search_queries = ['']

            st.markdown("**Add search queries (one per field):**")

            # Display all query input fields
            for i in range(len(st.session_state.search_queries)):
                col1, col2 = st.columns([20, 1])
                with col1:
                    query_value = st.text_area(
                        f"Query {i+1}",
                        value=st.session_state.search_queries[i],
                        height=100,
                        placeholder=f"Enter search query {i+1}...",
                        key=f"search_query_{i}"
                    )
                    st.session_state.search_queries[i] = query_value
                with col2:
                    # Remove button (only show if more than 1 query)
                    if len(st.session_state.search_queries) > 1:
                        st.markdown("<br>", unsafe_allow_html=True)
                        if st.button("🗑️", key=f"remove_search_{i}", help="Remove this query"):
                            st.session_state.search_queries.pop(i)
                            st.rerun()

            # Add new query button
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                if st.button("➕ Add Another Query", type="secondary", use_container_width=True, key="add_search_query"):
                    st.session_state.search_queries.append('')
                    st.rerun()

            # Collect non-empty queries
            search_queries = [q.strip() for q in st.session_state.search_queries if q.strip()]

        # Number of results
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            top_n = st.slider("Number of results per query", min_value=5, max_value=50, value=10, step=5)

        # Display count
        if search_queries:
            st.info(f"📊 {len(search_queries)} {'query' if len(search_queries) == 1 else 'queries'} ready to search")

        # Search button
        if st.button("🔍 Search Historical Data", type="primary", use_container_width=True):
            if not search_queries:
                st.error("⚠️ Please enter at least one search query.")
            else:
                # Process multiple queries
                all_results = []

                for query_idx, query_text in enumerate(search_queries, 1):
                    with st.spinner(f"Searching query {query_idx}/{len(search_queries)}..."):
                        # Find similar examples using the mapper's built-in method
                        similar_examples = search_mapper.find_similar_examples(query_text, top_n=top_n)

                        if similar_examples:
                            for example in similar_examples:
                                example['query_text'] = query_text
                                example['query_number'] = query_idx
                            all_results.extend(similar_examples)

                if not all_results:
                    st.warning("No similar records found. Try different search queries.")
                else:
                    st.success(f"✅ Found {len(all_results)} similar records across {len(search_queries)} {'query' if len(search_queries) == 1 else 'queries'}!")

                    # Display results grouped by query
                    for query_idx in range(1, len(search_queries) + 1):
                        query_results = [r for r in all_results if r['query_number'] == query_idx]

                        if not query_results:
                            continue

                        query_text = query_results[0]['query_text']

                        st.subheader(f"📊 Results for Query #{query_idx}")
                        st.markdown(f"**Search Query:** {query_text[:150]}{'...' if len(query_text) > 150 else ''}")
                        st.markdown(f"**Found:** {len(query_results)} similar records")
                        st.divider()

                        # Create results dataframe for this query
                        results_data = []
                        for i, example in enumerate(query_results, 1):
                            similarity_score = example['similarity'] * 100  # Convert to percentage

                            results_data.append({
                                'Rank': i,
                                'Similarity': f"{similarity_score:.1f}%",
                                'Defect Text (DE)': example['defect_text'][:200] + ('...' if len(example['defect_text']) > 200 else ''),
                                'Components': example['components'],
                                'Incident ID': example.get('incident_id', 'N/A')
                            })

                        results_df = pd.DataFrame(results_data)

                        # Display table
                        st.dataframe(
                            results_df,
                            use_container_width=True,
                            column_config={
                                'Rank': st.column_config.NumberColumn(width="small"),
                                'Similarity': st.column_config.TextColumn(width="small"),
                                'Defect Text (DE)': st.column_config.TextColumn(width="large"),
                                'Components': st.column_config.TextColumn(width="medium"),
                                'Incident ID': st.column_config.TextColumn(width="small")
                            }
                        )

                        # Detailed view for this query
                        with st.expander(f"📋 View Detailed Results for Query #{query_idx}"):
                            for i, example in enumerate(query_results, 1):
                                similarity_score = example['similarity'] * 100

                                # Determine color based on similarity
                                if similarity_score >= 80:
                                    similarity_color = "#10b981"  # Green
                                    similarity_label = "Excellent Match"
                                elif similarity_score >= 60:
                                    similarity_color = "#f59e0b"  # Orange
                                    similarity_label = "Good Match"
                                else:
                                    similarity_color = "#6b7280"  # Gray
                                    similarity_label = "Partial Match"

                                st.markdown(f"### Result #{i} - {similarity_score:.1f}% Similarity ({similarity_label})")

                                # Similarity badge
                                st.markdown(f"""
                                <div style="background: linear-gradient(135deg, {similarity_color} 0%, {similarity_color}dd 100%);
                                            color: white; padding: 12px 20px; border-radius: 10px; margin: 10px 0;
                                            font-weight: 600; font-size: 16px;">
                                    🎯 Similarity Score: {similarity_score:.1f}%
                                </div>
                                """, unsafe_allow_html=True)

                                # Defect text
                                st.markdown("**📝 Defect Text (German):**")
                                st.text_area(
                                    "Defect Text",
                                    value=example['defect_text'],
                                    height=120,
                                    key=f"search_defect_q{query_idx}_{i}",
                                    label_visibility="collapsed"
                                )

                                # Components
                                st.markdown("**🔧 Assigned Components:**")
                                components_list = example['components'].split(', ') if isinstance(example['components'], str) else [example['components']]
                                for comp in components_list:
                                    st.markdown(f'<span class="component-tag">{comp}</span>', unsafe_allow_html=True)

                                # Incident ID
                                st.markdown(f"**🔖 Incident ID:** `{example.get('incident_id', 'N/A')}`")

                                st.divider()

                    # Export all results
                    st.divider()
                    st.subheader("📥 Export All Results")
                    output_search = io.BytesIO()
                    with pd.ExcelWriter(output_search, engine='openpyxl') as writer:
                        # Prepare full data for export (not truncated)
                        export_data = []
                        for example in all_results:
                            similarity_score = example['similarity'] * 100
                            export_data.append({
                                'Query Number': example['query_number'],
                                'Search Query': example['query_text'],
                                'Similarity (%)': similarity_score,
                                'Defect Text (DE)': example['defect_text'],
                                'Components': example['components'],
                                'Incident ID': example.get('incident_id', 'N/A')
                            })
                        export_df = pd.DataFrame(export_data)
                        export_df.to_excel(writer, index=False, sheet_name='Search Results')
                    output_search.seek(0)

                    st.download_button(
                        label=f"📥 Download All {len(all_results)} Results as Excel",
                        data=output_search.getvalue(),
                        file_name=f"historical_search_results_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )


if __name__ == "__main__":
    main()
