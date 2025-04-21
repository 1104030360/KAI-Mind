# Project Overview: IT Ticket Analysis System

This project is a comprehensive Python-based web application built with Flask, designed for automated analysis and intelligent management of IT incident tickets. It integrates machine learning, natural language processing, and AI models to provide advanced functionalities such as risk scoring, incident clustering, AI-driven summarization, and a conversational chatbot interface. The system also features robust Excel file handling and seamless synchronization with cloud storage solutions like SharePoint/OneDrive.

## Core Functionalities

1.  **Excel Upload and Automated Analysis:**
    *   **File Ingestion:** Supports uploading `.xlsx` files containing IT incident data.
    *   **Risk Scoring:** Automatically calculates `severityScore`, `frequencyScore`, and an overall `impactScore` for each incident. These scores are derived from configurable weights applied to various factors, including:
        *   **Severity:** Keywords, multi-user impact, and escalation indicators.
        *   **Frequency:** Occurrence frequency of configuration items, role/components, and temporal clustering of events.
    *   **AI-driven Insights:** Leverages external AI services (Power Automate) and local Large Language Models (LLMs) to:
        *   Extract concise problem summaries from incident descriptions.
        *   Suggest potential solutions based on resolution notes.
        *   Classify incidents into more granular categories than standard configuration items.
    *   **Dynamic Risk Leveling:** Utilizes KMeans clustering on `impactScore` to dynamically assign incidents to "High Risk," "Medium Risk," "Low Risk," or "Ignore" categories, adapting to the dataset's distribution.
    *   **Output:** Analysis results are saved as structured JSON files and initial "Unclustered" Excel reports.

2.  **Intelligent Clustering and Reporting:**
    *   **Incident Grouping:** Automatically groups incidents based on their `configurationItem` and AI-generated `aiCategory`.
    *   **Detailed Cluster Reports:** Each identified cluster is exported to a dedicated "Clustered" Excel file. These files contain:
        *   Detailed incident data for all tickets within that cluster.
        *   A summary sheet providing AI-generated overviews of common problems and solutions for the cluster.
    *   **Automated Formatting:** Excel reports are meticulously formatted with dynamic tables, optimized column widths, and alternating row colors for enhanced readability and professional presentation.

3.  **Seamless Data Synchronization:**
    *   **Cloud Integration:** Analysis results, including the main `IncidentAnalysisDB.xlsx` and individual clustered Excel files, are automatically synchronized to a user-defined local directory. This directory is intended to be a local sync folder for cloud services like SharePoint or OneDrive, ensuring data accessibility and consistency across teams and devices.
    *   **Robust File Handling:** Incorporates advanced `win32com.client` functionalities (Windows-specific) to manage Excel file locking, ensuring proper saving, refreshing of external links, and closing of files during synchronization, even if they are actively open.

4.  **FAISS-based Knowledge Base (KB) for Semantic Search:**
    *   **Automated KB Updates:** A dedicated `build_kb.py` script is automatically triggered after each analysis to update a FAISS (Facebook AI Similarity Search) knowledge base.
    *   **Semantic Retrieval:** This KB stores incident texts and metadata, enabling efficient and semantically relevant retrieval of similar past incidents, which is crucial for the chatbot's functionality.

5.  **Conversational Helpdesk Chatbot:**
    *   **AI-Powered Assistant:** Integrates with `gptChat.py` to provide an interactive chatbot interface for querying incident data.
    *   **Multi-Agent System:** The chatbot employs an `autogen`-orchestrated multi-agent architecture, featuring:
        *   **SQLAgent:** For structured queries (e.g., counting incidents by category, filtering by date).
        *   **SemanticAgent:** For natural language queries requiring semantic understanding and similarity search.
        *   **HybridQueryAgent:** For complex, multi-step queries that combine structured filtering with semantic retrieval.

6.  **Customization and Configuration:**
    *   **Analysis Weights:** Users can fine-tune the influence of different risk factors by adjusting analysis weights via the web interface.
    *   **Field Priority:** Configurable priority order for Excel columns used by AI models for summarization and solution extraction.
    *   **Custom Sentence Database:** A dedicated interface for managing custom sentences related to high-risk indicators, escalation triggers, and multi-user impact, enhancing the accuracy of risk scoring.
    *   **GPT Prompt Management:** Tools for configuring and mapping custom prompts used by the AI models for various tasks.

## Technologies Used

*   **Backend:** Python, Flask
*   **Data Processing:** Pandas, NumPy
*   **Machine Learning:** Scikit-learn (KMeans), UMAP, HDBSCAN, Sentence-Transformers (for embeddings)
*   **AI/NLP:** External AI services (Power Automate), Local LLMs (via Ollama), Autogen (for agent orchestration)
*   **Database:** SQLite (for metadata and KB), FAISS (for vector search)
*   **Excel Automation:** Openpyxl, `win32com.client`
*   **Frontend:** HTML, CSS, JavaScript, Bootstrap, DataTables.js
*   **Environment Management:** `python-dotenv`

## Building and Running the Project

1.  **Prerequisites:**
    *   Python 3.x
    *   `pip` (Python package installer)
    *   (Windows OS is recommended for full Excel automation features using `win32com.client`)

2.  **Installation:**
    *   Navigate to the project root directory.
    *   Install all required Python packages:
        ```bash
        pip install -r requirements.txt
        ```
    *   Ensure `ollama` is installed and running if local LLM inference is desired.

3.  **Configuration:**
    *   Create a `.env` file in the project root and configure the following environment variables:
        ```
        SECRET_KEY="your_flask_secret_key"
        POWERAUTOMATE_CLASSIFY_URL="your_power_automate_classification_url"
        POWERAUTOMATE_SUMMARY_URL="your_power_automate_summarization_url"
        POWERAUTOMATE_URL="your_general_power_automate_url"
        ```
        (Replace placeholder URLs with actual Power Automate endpoint URLs if used, otherwise local LLMs will be used as fallback.)

4.  **Running the Application:**
    *   From the project root directory, execute the main analysis script:
        ```bash
        python run_analysis.py
        ```
    *   This script will start the Flask development server and automatically open the web interface in your default browser (typically at `http://127.0.0.1:5000`).

5.  **Knowledge Base Management:**
    *   The knowledge base is automatically updated after each Excel analysis.
    *   To manually trigger a KB rebuild or for debugging, you can run:
        ```bash
        python build_kb.py
        ```

## Development Conventions

*   **Modular Design:** The codebase is structured into distinct Python modules (e.g., `Analysis.py` for the main app, `gptChat.py` for chat logic, `SmartScoring.py` for ML models, `build_kb.py` for KB construction, `gpt_utils.py` for AI utility functions, and an `agents/` directory for chatbot agents).
*   **Clear Logging:** Extensive `print` statements are used throughout the application for real-time progress updates and debugging, visible in the console and often relayed to the frontend.
*   **Robust Error Handling:** Comprehensive `try-except` blocks are implemented to gracefully manage exceptions during file operations, external API calls, and data processing.
*   **Asynchronous Operations:** `asyncio` is utilized for non-blocking I/O and parallel execution, particularly for AI model inferences during Excel analysis.
*   **Configuration via Environment Variables:** Adherence to best practices by externalizing sensitive configurations and API endpoints using `.env` files.
*   **Excel Automation Best Practices:** Specific functions are implemented to handle the complexities of interacting with Microsoft Excel applications, including managing file locks, refreshing external data links, and ensuring proper closure, especially for files synchronized with cloud services.
