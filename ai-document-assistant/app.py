
import streamlit as st

import tempfile
import uuid
import html
import logging
import re

from pathlib import Path

from src.document_loader import load_document

from src.assistant import (
    ask_document,
    ask_multiple_documents,
    summarize_document,
    extract_key_information
)

from src.memory import (
    initialize_database,
    save_message,
    get_history,
    clear_history,
    save_document_metadata,
    get_documents,
    get_document_by_id
)


# ==========================================
# SECURITY CONFIGURATION
# ==========================================

MAX_UPLOAD_SIZE = 20 * 1024 * 1024
MAX_QUESTION_LENGTH = 12000
MAX_MULTI_DOCUMENTS = 10

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def sanitize_filename(filename):
    """Remove unsafe path characters and control characters."""

    filename = str(filename).replace("\\", "/").split("/")[-1]

    filename = re.sub(
        r"[^A-Za-z0-9._ ()-]",
        "_",
        filename
    )

    filename = filename.strip(" .")

    if not filename:
        filename = "uploaded_document"

    return filename[:120]


def validate_uploaded_file(uploaded_file):
    """Validate extension, size and basic file signature."""

    filename = sanitize_filename(uploaded_file.name)
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type.")

    file_data = uploaded_file.getvalue()

    if not file_data:
        raise ValueError("The uploaded file is empty.")

    if len(file_data) > MAX_UPLOAD_SIZE:
        raise ValueError("File exceeds the 20 MB upload limit.")

    if extension == ".pdf":
        if not file_data.startswith(b"%PDF-"):
            raise ValueError("The uploaded file is not a valid PDF.")

    elif extension == ".docx":
        if not file_data.startswith(b"PK"):
            raise ValueError("The uploaded file is not a valid DOCX.")

    return filename, extension, file_data


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Document Assistant",
    page_icon="D",
    layout="wide"
)


# ==========================================
# LOGO CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).parent
LOGO_PATH = BASE_DIR / "image24.jpg"


# ==========================================
# INITIALIZATION
# ==========================================

initialize_database()

defaults = {
    "session_id": str(uuid.uuid4()),
    "conversation_id": None,
    "document_text": "",
    "document_info": None,
    "messages": [],
    "summary": None,
    "extracted_information": None,
    "active_document_id": None,
    "multi_document_result": None,
    "multi_document_sources": [],
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

if st.session_state.conversation_id is None:
    st.session_state.conversation_id = (
        st.session_state.session_id
    )

if not st.session_state.messages:
    st.session_state.messages = get_history(
        st.session_state.conversation_id
    )


# ==========================================
# WORKSPACE FUNCTIONS
# ==========================================

def get_document_conversation_id(document_id):

    return (
        f"{st.session_state.session_id}:document:{document_id}"
    )


def reset_document_workspace():

    st.session_state.document_text = ""
    st.session_state.document_info = None
    st.session_state.messages = []
    st.session_state.summary = None
    st.session_state.extracted_information = None


def open_saved_document(document_id):

    document = get_document_by_id(document_id)

    if document is None:
        st.error("Document could not be found.")
        return False

    if not document["content"].strip():

        st.warning(
            "This document has no saved text. "
            "Please upload the original document again."
        )

        return False

    reset_document_workspace()

    conversation_id = get_document_conversation_id(
        document_id
    )

    st.session_state.active_document_id = document_id
    st.session_state.conversation_id = conversation_id

    st.session_state.document_text = document["content"]

    st.session_state.document_info = {
        "filename": document["filename"],
        "file_type": document["file_type"],
        "word_count": document["word_count"],
        "character_count": len(document["content"]),
        "content": document["content"]
    }

    st.session_state.messages = get_history(
        conversation_id
    )

    return True


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown("""
<style>

    /* Main application */

    .block-container {
        max-width: 1450px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    /* Main branding */

    .main-title {
        font-size: 34px;
        font-weight: 800;
        letter-spacing: -1px;
        margin-bottom: 5px;
    }

    .subtitle {
        color: var(--text-color);
        opacity: 0.65;
        font-size: 15px;
        margin-bottom: 20px;
    }

    /* Sidebar branding */

    .brand-container {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px 0 18px 0;
    }

    .brand-logo {
        width: 48px;
        height: 48px;
        min-width: 48px;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: rgba(5, 150, 105, 0.12);
        border: 1px solid rgba(5, 150, 105, 0.35);
        color: #059669;
        font-size: 17px;
        font-weight: 850;
        letter-spacing: -1px;
        box-shadow: 0 3px 12px rgba(0, 0, 0, 0.08);
        transition: all 0.2s ease;
    }

    .brand-logo:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 16px rgba(5, 150, 105, 0.18);
    }

    .brand-image {
        width: 48px;
        height: 48px;
        object-fit: contain;
        border-radius: 10px;
    }

    .brand-name {
        color: var(--text-color);
        font-size: 19px;
        font-weight: 800;
        letter-spacing: -0.5px;
        margin: 0;
        line-height: 1.3;
    }

    .brand-caption {
        color: var(--text-color);
        font-size: 11px;
        opacity: 0.65;
        margin-top: 4px;
    }

    /* Sidebar */

    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128,128,128,0.18);
    }

    /* Document information */

    .document-panel {
        border: 1px solid rgba(128,128,128,0.22);
        border-left: 4px solid #059669;
        border-radius: 11px;
        padding: 17px 20px;
        margin-bottom: 15px;
    }

    .document-panel-title {
        font-size: 17px;
        font-weight: 750;
    }

    .document-panel-subtitle {
        font-size: 12px;
        opacity: 0.65;
        margin-top: 5px;
    }

    /* Buttons */

    .stButton > button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 40px;
        transition: all 0.18s ease;
    }

    .stButton > button:hover {
        border-color: #059669;
        color: #059669;
    }

    /* Upload area */

    [data-testid="stFileUploader"] {
        border-radius: 11px;
    }

    /* Chat */

    [data-testid="stChatMessage"] {
        border-radius: 12px;
        border: 1px solid rgba(128,128,128,0.15);
    }

    /* Tabs */

    [data-baseweb="tab"] {
        font-weight: 600;
    }

    /* Expander */

    [data-testid="stExpander"] {
        border-radius: 10px;
    }

    /* Dividers */

    hr {
        opacity: 0.25;
    }

    /* Subtle entrance */

    .main-title,
    .subtitle {
        animation: appear 0.35s ease;
    }

    @keyframes appear {

        from {
            opacity: 0;
            transform: translateY(5px);
        }

        to {
            opacity: 1;
            transform: translateY(0);
        }

    }

</style>
""", unsafe_allow_html=True)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    # BRANDING AND LOGO

    st.markdown(
        '<div class="brand-container">',
        unsafe_allow_html=True
    )

    logo_col, brand_col = st.columns([1, 3])

    with logo_col:

        if LOGO_PATH.is_file():

            st.image(
                str(LOGO_PATH),
                width=48
            )

        else:

            st.markdown(
                '<div class="brand-logo">DA</div>',
                unsafe_allow_html=True
            )

    with brand_col:

        st.markdown("""
            <div style="padding-top: 3px;">
                <div class="brand-name">
                    Document Assistant
                </div>
                <div class="brand-caption">
                    Intelligent document workspace
                </div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )

    st.divider()

    # DOCUMENT UPLOAD

    st.subheader("Upload Document")

    uploaded_file = st.file_uploader(
        "Choose a document",
        type=["pdf", "docx", "txt"],
        max_upload_size=20
    )

    if uploaded_file is not None:

        if st.button(
            "Process Document",
            use_container_width=True,
            type="primary"
        ):

            temporary_path = None

            try:

                # Validate uploaded file

                safe_filename, extension, file_data = (
                    validate_uploaded_file(uploaded_file)
                )

                # Create temporary file

                with tempfile.NamedTemporaryFile(
                    mode="wb",
                    delete=False,
                    suffix=extension
                ) as temporary_file:

                    temporary_file.write(file_data)

                    temporary_path = Path(
                        temporary_file.name
                    )

                # Process document

                document = load_document(temporary_path)

                document["filename"] = safe_filename

                # Save document

                save_document_metadata(document)

                saved_documents = get_documents()

                if not saved_documents:

                    raise RuntimeError(
                        "Unable to retrieve the saved document."
                    )

                # The memory module returns the newest document first.

                document_id = saved_documents[0]["id"]

                # Open the newly processed document

                reset_document_workspace()

                conversation_id = get_document_conversation_id(
                    document_id
                )

                st.session_state.active_document_id = document_id
                st.session_state.conversation_id = conversation_id

                st.session_state.document_text = document["content"]
                st.session_state.document_info = document

                st.session_state.messages = get_history(
                    conversation_id
                )

                st.success(
                    "Document processed successfully."
                )

            except ValueError as error:

                st.warning(str(error))

            except Exception:

                logger.exception(
                    "Document processing failed."
                )

                st.error(
                    "Document processing failed. "
                    "Check the application logs for details."
                )

            finally:

                # Always clean up temporary files

                if temporary_path is not None:

                    try:
                        temporary_path.unlink(missing_ok=True)

                    except OSError:

                        logger.exception(
                            "Could not remove temporary upload file."
                        )

    st.divider()

    # ==========================================
    # DOCUMENT LIBRARY
    # ==========================================

    st.subheader("Document Library")

    documents = get_documents()

    library_search = st.text_input(
        "Search documents",
        placeholder="Search by filename...",
        key="library_search"
    )

    filtered_documents = [
        document
        for document in documents
        if library_search.strip().lower()
        in document["filename"].lower()
    ]

    if documents:

        st.caption(
            f"Showing {len(filtered_documents)} of "
            f"{len(documents)} saved document(s)"
        )

        if filtered_documents:

            for document in filtered_documents[:10]:

                is_active = (
                    document["id"]
                    == st.session_state.active_document_id
                )

                button_label = (
                    f"● {document['filename']}"
                    if is_active
                    else f"↗ {document['filename']}"
                )

                if st.button(
                    button_label,
                    key=f"document_{document['id']}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary"
                ):

                    if open_saved_document(document["id"]):
                        st.rerun()

                st.caption(
                    f"{document['word_count']:,} words · "
                    f"{document['file_type'].upper()}"
                )

        else:

            st.info("No documents match your search.")

    else:

        st.caption("No document records yet.")

    # ==========================================
    # CLEAR CONVERSATION
    # ==========================================

    st.divider()

    if st.button(
        "Clear Conversation",
        use_container_width=True
    ):

        clear_history(
            st.session_state.conversation_id
        )

        st.session_state.messages = []
        st.session_state.summary = None
        st.session_state.extracted_information = None

        st.rerun()


# ==========================================
# MAIN DASHBOARD
# ==========================================

st.markdown(
    '<div class="main-title">AI Document Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Upload, analyze, summarize and interact with your documents.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# DOCUMENT INFORMATION
# ==========================================

if st.session_state.document_info:

    document = st.session_state.document_info

    st.subheader("Current Document")

    safe_filename = html.escape(document["filename"])

    safe_file_type = html.escape(
        document["file_type"].upper()
    )

    st.markdown(
        f"""
        <div class="document-panel">
            <div class="document-panel-title">
                {safe_filename}
            </div>
            <div class="document-panel-subtitle">
                {safe_file_type} document
                |
                {document["word_count"]:,} words
                |
                {document["character_count"]:,} characters
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Filename",
        document["filename"]
    )

    col2.metric(
        "Word Count",
        f"{document['word_count']:,}"
    )

    col3.metric(
        "Characters",
        f"{document['character_count']:,}"
    )

    with st.expander("Preview Document"):

        st.text(
            document["content"][:4000]
        )

else:

    st.info(
        "Upload and process a document to begin."
    )


st.divider()


# ==========================================
# DOCUMENT ACTIONS
# ==========================================

st.subheader("Document Intelligence")

col1, col2 = st.columns(2)

if col1.button(
    "Summarize Document",
    use_container_width=True,
    disabled=not bool(st.session_state.document_text)
):

    with st.spinner("Generating document summary..."):

        try:

            summary = summarize_document(
                st.session_state.document_text
            )

            st.session_state.summary = summary

        except Exception:

            logger.exception(
                "Document summarization failed."
            )

            st.error(
                "Unable to summarize this document. "
                "Please try again."
            )


if col2.button(
    "Extract Key Information",
    use_container_width=True,
    disabled=not bool(st.session_state.document_text)
):

    with st.spinner("Extracting important information..."):

        try:

            information = extract_key_information(
                st.session_state.document_text
            )

            st.session_state.extracted_information = information

        except Exception:

            logger.exception(
                "Information extraction failed."
            )

            st.error(
                "Unable to extract information. "
                "Please try again."
            )


# ==========================================
# SUMMARY RESULTS
# ==========================================

if st.session_state.get("summary"):

    st.subheader("Document Summary")

    st.markdown(
        st.session_state.summary
    )


# ==========================================
# EXTRACTED INFORMATION RESULTS
# ==========================================

if st.session_state.get("extracted_information"):

    st.subheader("Extracted Information")

    st.markdown(
        st.session_state.extracted_information
    )


# ==========================================
# MULTI-DOCUMENT ANALYSIS
# ==========================================

st.divider()

st.subheader("Multi-Document Analysis")

if documents:

    document_options = {
        document["id"]: document["filename"]
        for document in documents
    }

    selected_document_ids = st.multiselect(
        "Select documents to analyse",
        options=list(document_options.keys()),
        format_func=lambda document_id: document_options[document_id],
        key="multi_document_selection",
        help="Select up to 10 saved documents."
    )

    multi_document_question = st.text_area(
        "Your question",
        placeholder="Compare the findings across these documents...",
        key="multi_document_question",
        height=100
    )

    if st.button(
        "Analyse Selected Documents",
        use_container_width=True,
        type="primary",
        disabled=(
            len(selected_document_ids) == 0
            or len(selected_document_ids) > MAX_MULTI_DOCUMENTS
            or not multi_document_question.strip()
        )
    ):

        if len(multi_document_question) > MAX_QUESTION_LENGTH:

            st.warning(
                "Your question is too long."
            )

        else:

            with st.spinner("Analysing selected documents..."):

                try:

                    selected_documents = []

                    for document_id in selected_document_ids:

                        document = get_document_by_id(
                            document_id
                        )

                        if document is not None:
                            selected_documents.append(document)

                    if len(selected_documents) != len(
                        selected_document_ids
                    ):

                        raise ValueError(
                            "One or more selected documents "
                            "could not be retrieved."
                        )

                    result = ask_multiple_documents(
                        multi_document_question,
                        selected_documents
                    )

                    st.session_state.multi_document_result = result

                    st.session_state.multi_document_sources = [
                        document["filename"]
                        for document in selected_documents
                    ]

                except ValueError as error:

                    st.warning(str(error))

                except Exception:

                    logger.exception(
                        "Multi-document analysis failed."
                    )

                    st.error(
                        "Multi-document analysis failed. "
                        "Check the application logs."
                    )

    if len(selected_document_ids) > MAX_MULTI_DOCUMENTS:

        st.warning(
            "Please select no more than 10 documents."
        )

else:

    st.caption(
        "Upload documents to enable multi-document analysis."
    )


if st.button(
    "Clear Analysis",
    use_container_width=True
):

    st.session_state.multi_document_result = None
    st.session_state.multi_document_sources = []

    st.rerun()


# ==========================================
# MULTI-DOCUMENT ANALYSIS RESULTS
# ==========================================

if st.session_state.get("multi_document_result"):

    st.subheader("Multi-Document Analysis Results")

    sources = st.session_state.get(
        "multi_document_sources",
        []
    )

    st.caption(
        f"Analysis based on {len(sources)} selected document(s)"
    )

    with st.expander(
        "Documents analysed",
        expanded=False
    ):

        for source in sources:
            st.write(f"- {source}")

    st.markdown(
        st.session_state.multi_document_result
    )


st.divider()


# ==========================================
# AI DOCUMENT CHAT
# ==========================================

st.subheader("Ask Your Document")

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(
            message["content"]
        )


question = st.chat_input(
    "Ask a question about your document...",
    disabled=not bool(st.session_state.document_text)
)


if question:

    question = question.strip()

    if len(question) > MAX_QUESTION_LENGTH:

        st.warning(
            "Your question is too long. "
            "Please keep it below 12,000 characters."
        )

    else:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        save_message(
            st.session_state.conversation_id,
            "user",
            question
        )

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner("Analyzing your document..."):

                try:

                    history = st.session_state.messages[:-1]

                    answer = ask_document(
                        question,
                        st.session_state.document_text,
                        history=history
                    )

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    save_message(
                        st.session_state.conversation_id,
                        "assistant",
                        answer
                    )

                except Exception:

                    logger.exception(
                        "AI document assistant failed."
                    )

                    st.error(
                        "The AI assistant encountered an error. "
                        "Please check that Ollama is running "
                        "and try again."
                    )
