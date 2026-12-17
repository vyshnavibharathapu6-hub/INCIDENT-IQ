# Hindsight Integration in IncidentIQ

## Why Hindsight?
Standard databases only match exact keywords, and chat history is lost between sessions. **Hindsight** (`https://hindsight.vectorize.io/`) provides persistent, entity-aware agent memory using three primitives:

1. **`recall` (Before Analysis):**
   When a new incident is submitted, `HindsightService.recall()` queries the `incidentiq-memory` bank for similar past incidents, recurring error patterns, and verified fixes.
2. **Context Injection (During Analysis):**
   Recalled memories are passed into `GroqService.analyze_incident()`, allowing the AI to reference past root causes and clearly distinguish **likely causes** from **confirmed causes**.
3. **`retain` (After Analysis & Feedback):**
   `AnalysisService` calls `HindsightService.retain()` twice:
   - Immediately after initial analysis (storing the error signature, category, and classification).
   - When the engineer submits feedback (`Helpful`, `Issue Resolved`, and `resolution_notes`), reinforcing what actually worked.
4. **`reflect` (Memory Insights Page):**
   `HindsightService.reflect()` synthesizes recurring patterns across all stored incidents.
