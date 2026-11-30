<h1 align="center">Pashu Sahayak</h1><p align="center"><strong>AI-assisted livestock health triage for rural communities</strong></p><p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-1D4E89?style=flat-square&amp;logo=python&amp;logoColor=white">
  <img alt="Retrieval-Augmented Generation" src="https://img.shields.io/badge/RAG-166534?style=flat-square">
  <img alt="Gemini API" src="https://img.shields.io/badge/Gemini%20API-4338CA?style=flat-square&amp;logo=googlegemini&amp;logoColor=white">
  <img alt="Pinecone" src="https://img.shields.io/badge/Pinecone-334155?style=flat-square">
  <img alt="Redis" src="https://img.shields.io/badge/Redis-991B1B?style=flat-square&amp;logo=redis&amp;logoColor=white">
</p><p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#design-decisions">Design Decisions</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#project-result">Project Result</a>
</p>Overview
In rural areas with limited access to veterinary care, a delay in recognizing a serious case can also delay follow-up. Pashu Sahayak takes a description of an animal’s symptoms, retrieves relevant livestock health references, and uses Gemini to generate possible diagnoses. The workflow automatically escalates cases it flags as high risk.
[!NOTE]
Pashu Sahayak is a triage and decision-support project. A veterinary professional should review its suggested diagnoses.

Architecture

<p align="center"><img src="docs/architecture.png" alt="Pashu Sahayak architecture diagram" height="700"></p>


The diagram shows how symptoms and retrieved context come together during generation. Redis is shown as an application dependency. The escalation branch represents the workflow outcome for a case flagged as high risk.
Design Decisions
Component	Responsibility
Python	Coordinates retrieval, generation, and the high-risk escalation workflow.
Pinecone	Searches indexed livestock health reference material using the symptom description.
Gemini API	Generates possible diagnoses from the symptoms and retrieved context.
Redis	Provides a data store for the application.


- Retrieve before generating. Passing relevant references into Gemini gives the model domain context for each case.
- Make escalation part of the workflow. Cases flagged as high risk trigger a follow-up action automatically.
Getting Started
Prerequisites
- Python and the project’s declared dependencies
- A Gemini API key
- A Pinecone index populated with livestock health reference material
- A Redis instance reachable by the application
Local setup
1. Clone this repository using the URL under GitHub’s Code menu.
2. Create a virtual environment in the repository root.
   python -m venv .venv
3. Activate the environment and install dependencies from the repository’s dependency manifest.
4. Configure Gemini, Pinecone, and Redis using the settings expected by the application. Keep credentials out of version control.
5. Start the application from its entry point and submit a symptom description to try the triage workflow.
Project Result
The project reported a 60% reduction in response time after automating high-risk case escalation.


Commands after pulling ->
```
cmd
cd APP
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
py index.py
```
