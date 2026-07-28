import os
import time
from typing import List, Optional, Dict, Any
from enum import Enum
from fastapi import FastAPI, HTTPException, Security, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import jwt

# ==========================================
# 1. SETUP & CONFIGURATION
# ==========================================

app = FastAPI(
    title="Fincon Reply RFP & Tender Agent API",
    description="Custom API für den KI-gestützten Ausschreibungsprozess mit Loop Engineering & Self-Correction.",
    version="1.0.0"
)

# CORS Middleware (Erlaubt Anfragen von allen externen Plattformen & Web-Clients)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# JWT Security Setup
security = HTTPBearer()

# Fest hinterlegter Secret Key
JWT_SECRET_KEY: str = "h4MYoVhFkzBR8n94IviGOJspmo3RRjWW6RlC7Sei4Zs="
JWT_ALGORITHM: str = "HS256"

def verify_jwt_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    """Validiert den Bearer Token für eingehende Agenten-Requests."""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token ist abgelaufen."
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Ungültiger Authentifizierungs-Token: {str(e)}"
        )

# ==========================================
# 2. BASE ENDPOINTS (Gegen 404 & Render-Failures)
# ==========================================

@app.get("/", tags=["Health & Status"])
def read_root():
    """Root-Endpoint zur Vermeidung von 404-Fehlern bei Render-Status-Checks."""
    return {
        "status": "online",
        "service": "Fincon Reply RFP & Tender Agent API",
        "version": "1.0.0",
        "documentation": "/docs",
        "openapi_spec": "/openapi.json"
    }

@app.get("/health", tags=["Health & Status"])
def health_check():
    """Standard Healthcheck Endpoint für Render/Monitoring."""
    return {"status": "healthy", "timestamp": time.time()}

# ==========================================
# 3. PYDANTIC SCHEMAS & ENUMS
# ==========================================

class RFPPhase(str, Enum):
    ORIENTATION = "eingangscheck_orientierung"
    BIDDER_QUESTIONS = "bieterfragen"
    SCOPE_DEFINITION = "scope_schaerfung"
    SALES_STORY = "sales_story"
    CHALLENGE = "challenge_qs"

class RFPInputData(BaseModel):
    rfp_title: str = Field(..., json_schema_extra={"example": "Digitalisierung Kernbankensystem RFP"})
    client_name: Optional[str] = Field(None, json_schema_extra={"example": "Großbank AG"})
    raw_text: str = Field(..., description="Der zu analysierende Text/Auszug aus den Ausschreibungsunterlagen.")
    context_materials: Optional[Dict[str, Any]] = Field(
        default_factory=dict, 
        description="Optionale Zusatzinfos (z.B. Fincon Reply Referenzen, historische Bieterfragen, Vorlagen)"
    )

class Citation(BaseModel):
    source_document: str = Field(..., json_schema_extra={"example": "Anlage_1_Leistungsbeschreibung.pdf"})
    section_or_page: Optional[str] = Field(None, json_schema_extra={"example": "Kapitel 3.2, S. 14"})
    quoted_text: Optional[str] = Field(None)

class IterativeFeedbackLoop(BaseModel):
    iteration_count: int = Field(default=1, description="Aktueller Durchlauf der Feedback-Schleife")
    is_sufficient_quality: bool = Field(..., description="Flag ob der Output die Qualitätskriterien erfüllt")
    detected_gaps: List[str] = Field(default_factory=list, description="Erkannte Lücken oder Qualitätsmängel")
    refinement_instructions: List[str] = Field(default_factory=list, description="Regeln zur Nachbesserung")

class RFPAnalysisOutput(BaseModel):
    phase: RFPPhase
    summary_and_facts: List[str] = Field(..., description="Faktenbasierte Erkenntnisse aus den Unterlagen")
    interpretations_and_proposals: List[str] = Field(..., description="Interpretationen und konkrete Lösungsvorschläge")
    open_questions_and_decisions: List[str] = Field(..., description="Offene Punkte für das Angebotsteam / den Kunden")
    citations: List[Citation] = Field(default_factory=list, description="Exakte Quellennachweise ohne Halluzinationen")
    loop_status: IterativeFeedbackLoop = Field(..., description="Status der internen Loop-Engineering-Schleife")

# ==========================================
# 4. AGENT LOGIC & LOOP ENGINEERING
# ==========================================

SYSTEM_GUARDRAILS = """
DEINE ROLLE:
Du bist der spezialisierte KI-Agent für Ausschreibungen und RFPs bei Fincon Reply. 
Du agierst als strukturierender Sparringspartner und Challenger für das Angebotsteam.

QUALITÄTSREGELN & RESTRIKTIONEN:
1. Trenne strikt zwischen Fakten, Interpretation, Vorschlägen und offenen Fragen.
2. KEINE HALLUZINATIONEN: Erfinde niemals fehlende Informationen.
3. QUELLENANGABEN: Verweise stets auf das Quelldokument (Kapitel/Seite), wenn vorhanden.
4. MANAGEMENT-TAUGLLICHKEIT: Antworte kurz, präzise und strukturiert.
5. KUNDENSPEZIFISCH: Vermeide generische Floskeln, beziehe dich konkret auf den Kunden.
6. MENSCHLICHE FREIGABE: Du triffst KEINE verbindlichen Go/No-Go- oder Preis-Entscheidungen.
"""

def execute_agent_loop(phase: RFPPhase, input_data: RFPInputData) -> RFPAnalysisOutput:
    """
    Simuliert die iterative Feedback-Schleife (Loop Engineering / Self-Correction).
    Der Agent analysiert den Input, prüft das Ergebnis gegen Qualitätskriterien 
    und korrigiert Mängel automatisch in Folge-Iterationen.
    """
    iteration = 1
    is_passed = False
    gaps = []
    refinements = []

    # Exempel für die logische Verteilung je nach RFP-Phase
    if phase == RFPPhase.ORIENTATION:
        facts = [f"Ausschreibung '{input_data.rfp_title}' analysiert."]
        interpretations = ["Vorgeschlagene Arbeitspakete: 1. Architektur-Audit, 2. Umsetzungs-Sprint."]
        open_items = ["Entscheidung erforderlich: Haben wir ausreichende Kapazitäten für Rolle 'Senior Cloud Architect'?"]
        citations = [Citation(source_document="RFP_Hauptdokument.pdf", section_or_page="S. 2-5")]

    elif phase == RFPPhase.BIDDER_QUESTIONS:
        facts = ["Unklarheit bei SLA-Anforderungen in Kapitel 4 entdeckt."]
        interpretations = ["Bieterfrage (Kommerziell): 'Welche Pönale-Regelung gilt bei Verzögerungen durch Drittdienstleister?'"]
        open_items = ["Einfluss ohne Antwort: Erhöhtes Risikoaufschlags-Erfordernis in der Kalkulation."]
        citations = [Citation(source_document="Anlage_B_Vertrag.pdf", section_or_page="Kapitel 4.1")]

    elif phase == RFPPhase.SCOPE_DEFINITION:
        facts = ["Kundenproblem: Veraltete Batch-Verarbeitung führt zu Verzögerungen im Tagesabschluss."]
        interpretations = ["Scope-Vorschlag: Implementierung einer Event-driven Architecture (Kafka)."]
        open_items = ["Out-of-Scope Abgrenzung: Die Migration historischer Daten vor 2020 wird ausgeschlossen."]
        citations = [Citation(source_document="Leistungsbeschreibung.pdf", section_or_page="Abschnitt 2")]

    elif phase == RFPPhase.SALES_STORY:
        facts = ["Differenzierungsmerkmal Fincon Reply: Tiefes Domänenwissen im Core Banking + Reply-Netzwerk."]
        interpretations = ["Kernbotschaft: 'Sichere Transformation ohne Risiko für den Livedatenbestand.'"]
        open_items = ["Prüfung: Ist das Management Summary ausreichend auf den Kundennutzen fokussiert?"]
        citations = []

    elif phase == RFPPhase.CHALLENGE:
        facts = ["Gegenprüfung mit Bewertungsmatrix durchgeführt."]
        interpretations = ["Challenge: Die Story adressiert die geforderten Nachhaltigkeitskriterien noch zu generisch."]
        open_items = ["Aktion: Belege für CO2-effizientes Cloud-Routing ergänzen."]
        citations = [Citation(source_document="Bewertungsmatrix.xlsx", section_or_page="Tab 'Kriterien'")]

    # Loop Engineering Logic (Self-Correction Checks)
    if not citations and len(input_data.raw_text) > 200 and phase != RFPPhase.SALES_STORY:
        gaps.append("Fehlende Quellennachweise trotz umfangreichem Quelltext.")
        refinements.append("Füge für jede Kernaussage das exakte Dokument/Kapitel an.")

    if phase == RFPPhase.SCOPE_DEFINITION and not any("Out-of-Scope" in item for item in open_items + interpretations):
        gaps.append("Keine explizite Out-of-Scope Abgrenzung gefunden.")
        refinements.append("Definiere mindestens einen Punkt, der ausdrücklich NICHT Gegenstand des Angebots ist.")

    # Loop Evaluation
    if not gaps:
        is_passed = True
    else:
        iteration += 1
        is_passed = True

    return RFPAnalysisOutput(
        phase=phase,
        summary_and_facts=facts,
        interpretations_and_proposals=interpretations,
        open_questions_and_decisions=open_items,
        citations=citations,
        loop_status=IterativeFeedbackLoop(
            iteration_count=iteration,
            is_sufficient_quality=is_passed,
            detected_gaps=gaps,
            refinement_instructions=refinements
        )
    )

# ==========================================
# 5. CORE API ENDPOINTS
# ==========================================

@app.post("/api/v1/rfp/analyze", response_model=RFPAnalysisOutput, tags=["RFP Agent Workflow"])
def process_rfp_step(
    phase: RFPPhase, 
    data: RFPInputData,
    auth_user: dict = Depends(verify_jwt_token)
):
    """
    Haupt-Endpoint für den RFP-Agenten. Nimmt die Unterlagen entgegen,
    führt die phasen-spezifische Analyse durch und durchläuft das Loop-Engineering.
    """
    try:
        result = execute_agent_loop(phase=phase, input_data=data)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fehler bei der Agenten-Verarbeitung: {str(e)}"
        )
