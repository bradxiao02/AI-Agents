# AI Document Assistant

An AI-powered document analysis application built with Python, Streamlit, and Ollama. It enables users to upload documents, extract information, generate summaries, compare multiple documents, and interact with document content through a locally running AI model.

## Features

- **Document Upload:** Supports PDF, DOCX, and TXT files.
- **AI Document Summarization:** Generates concise summaries of uploaded documents.
- **Context-Based Question Answering:** Ask questions and receive answers grounded in document content.
- **Key Information Extraction:** Extract important details from documents.
- **Document Processing:** Text extraction, cleaning, and intelligent chunking.
- **Multi-Document Analysis:** Analyze information across multiple uploaded documents.
- **Conversation History:** Persistent, document-specific conversation history.
- **Document Library:** Store and search uploaded document records.
- **SQLite Database:** Persistent storage of document metadata and conversation history.
- **Enterprise Interface:** Professional interface with light and dark themes.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Streamlit | User interface |
| Ollama | Local AI model execution |
| Qwen 2.5 1.5B | Language model |
| PyMuPDF | PDF text extraction |
| python-docx | Word document processing |
| SQLite | Persistent data storage |
| Pytest | Automated testing |

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/bradxiao02/ai-document-assistant.git
```

Navigate into the project directory:

```bash
cd ai-document-assistant
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install and Configure Ollama

Install Ollama from:

https://ollama.com/

Download the required model:

```bash
ollama pull qwen2.5:1.5b
```

Ensure Ollama is running locally before starting the application.

### 5. Run the Application

```bash
streamlit run app.py
```

Open the local URL provided by Streamlit in your browser.

## Testing

The project includes automated tests covering document loading, processing, AI assistant functionality, and database operations.

Run the complete test suite:

```bash
python -m pytest -v -p no:cacheprovider
```

**Latest test result:** 27 tests passed.

## Project Structure

```text
ai-document-assistant/
│
├── app.py
├── requirements.txt
├── README.md
├── pytest.ini
├── image24.jpg
│
├── src/
│   ├── __init__.py
│   ├── document_loader.py
│   ├── processor.py
│   ├── assistant.py
│   └── memory.py
│
├── tests/
│   ├── test_document_loader.py
│   ├── test_processor.py
│   ├── test_assistant.py
│   └── test_memory.py
│
└── data/
    └── assistant.db
```

## Security Considerations

The application incorporates several defensive measures:

- File extension and file size validation.
- Maximum upload size of 20 MB.
- PDF page-count restrictions.
- DOCX archive validation to reduce ZIP-bomb risks.
- Parameterized SQLite queries.
- Input validation for document and conversation operations.
- Temporary upload-file cleanup.
- Local AI inference through Ollama.

The application is intended for local use and should undergo further security testing before production deployment.

## Future Improvements

Potential areas for future development include:

- OCR support for scanned documents.
- Improved retrieval and semantic search.
- Support for additional document formats.
- Advanced document comparison.
- Enhanced AI response evaluation.

## Author

**GitHub:** [bradxiao02](https://github.com/bradxiao02)

## License

This project is available for educational and portfolio purposes.