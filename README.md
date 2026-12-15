# PDM Copilot: AI for mechanical part data on Azure

A portfolio project that applies generative AI to a real engineering-data problem: **duplicate parts, hard-to-find designs and inconsistent part records** in a PDM/PLM system (Vault, Teamcenter, Windchill).

**What it does**
1. **Finds existing parts from a plain-English description** (hybrid keyword + vector search).
2. **Flags likely duplicate part records** for an engineer to review.
3. **Answers engineering questions** from your parts list and design standards, with citations (RAG).
4. **Drafts metadata for a new part**, checks for an existing match, and asks a human to approve it.

**Built with:** Azure OpenAI (in Microsoft Foundry), Azure AI Search (vector + hybrid), Python and Microsoft Entra ID (keyless sign-in).

> All data in `data/` is fictional sample data. Never use employer or client data in a personal project.

## Results (first evaluation)

The fictional parts list contains 7 known duplicate pairs written in different styles (for example `Hex bolt M8 x 30 zinc plated grade 8.8` vs `BOLT HEX M8X30 ZP 8.8`).

| Measure | Result |
|---|---|
| Duplicate pairs suggested (similarity ≥ 0.85) | 6 |
| Correct suggestions (precision) | **5 of 6** |
| Known duplicates found (recall) | **5 of 7** |
| False match | Two gearmotors with different ratings (0.75 kW 20:1 vs 2.2 kW 30:1): similar wording, different parts |
| Missed | 6204 bearing (two descriptions) and 50×3 nitrile O-ring (one record already obsolete) |

Copilot Q&A, *"Which fastener should I use on a washdown mixer?"*: recommended stainless A2-70 and the existing part MP-10003, warned against black-oxide socket head cap screws in washdown zones, and cited the design standard. Gap found: it named MP-10003 without citing it in brackets.

**What I learned and what's next**
- Embeddings compare *meaning*, not *specifications*. Next version: AI similarity to find candidates, then **rule checks on key attributes** (kW, ratio, size, thread, bore) to reject false matches.
- Every merge stays with an engineer: `duplicates_report.csv` has a `reviewer_decision` column.
- Tighten the answer prompt so every part it recommends is cited, and build a 15-question test set to measure groundedness and accuracy.

---

## Setup (about 1 hour the first time)

### 1. Tools on your laptop
- Python 3.10+ and the Azure CLI (`az`)
- VS Code (recommended)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
az login
```

Use **your personal Azure subscription**, not your employer's.

### 2. Create the Azure resources
Pick one region for everything, for example **Australia East**.

1. **Resource group:** `rg-pdm-copilot`
2. **Microsoft Foundry resource** (Azure OpenAI): in Foundry, deploy
   - an embedding model: `text-embedding-3-small` (deployment name `text-embedding-3-small`)
   - a small, low-cost chat model (for example `gpt-4.1-mini`, or whichever mini model Foundry currently offers in your region). Put its deployment name in `.env`.
3. **Azure AI Search:** the **Free** tier is enough for this project (one free service per subscription).

### 3. Sign-in: keys or Entra ID
**Quick start:** paste the keys into `.env` (Foundry: Keys and Endpoint; Search: Keys).

**Better (and worth talking about in interviews):** leave the keys empty and use Entra ID.
- On the Search service: *Settings > Keys > API access control* → **Both** (or Role-based).
- Assign yourself these roles:
  - `Cognitive Services OpenAI User` on the Foundry/OpenAI resource
  - `Search Service Contributor` and `Search Index Data Contributor` on the Search service

### 4. Configure
```bash
cp .env.example .env      # Windows: copy .env.example .env
```
Fill in the endpoints and deployment names.

### 5. Run it
```bash
python src/00_check_setup.py      # checks .env and tests each Azure connection
python src/01_build_index.py
python src/02_search_parts.py "bearing for a 25mm shaft"
python src/03_find_duplicates.py --threshold 0.85
python src/04_ask_copilot.py "Which fastener should I use on a washdown mixer?"
python src/05_classify_new_part.py "socket cap screw m6 20 long blk"
```

**What to look for:**
- Step 3 should flag the planted duplicates: MP-10001/MP-10002 (M8 bolts), MP-30001/MP-30002 (shafts), MP-40001/MP-40002 (motor brackets), MP-60004/MP-60005 (couplings) and MP-80001/MP-80003 (guard panels). Tune `--threshold` until false matches (a washer against a nut, say) drop out.
- Step 4 should recommend stainless A2-70 / A4-80 and cite `design-standard-fasteners.md`, not invent a part.
- Step 5 should spot that MP-10004/MP-10005 already exist and suggest reusing one.

### Cost
With the Free Search tier and a mini chat model, a full run costs cents. Set a **budget alert** (Cost Management) of around $10/month anyway. Deleting `rg-pdm-copilot` removes everything.

---

## Weekly roadmap (turns this into an interview-ready demo)

| Week | Build | Proves |
|---|---|---|
| 1 | Get steps 1–5 running. Swap in a larger fictional parts list (200+ rows). | RAG and vector search basics |
| 2 | **Evaluate it:** write 15 test questions with expected answers, score groundedness and accuracy (Foundry evaluations). | Evaluation, which most candidates skip |
| 3 | **Turn step 4–5 into a Foundry agent** with tools: `search_parts`, `find_duplicates`, `draft_part`. Keep the human approval step. | Agents and tool calling (AI-103 topics) |
| 4 | **Production thinking:** keyless auth only, managed identity, cost estimate per 1,000 queries, logging in Application Insights. | Security, cost and operations |
| 5 | **Simple web UI** (Streamlit, or a Copilot Studio front end) and a 5-minute demo video. | Something a hiring manager can see |
| 6 | **Write it up:** problem → architecture diagram → results → risks (Responsible AI) → business case. Post it on LinkedIn and pin it to GitHub. | Consulting skills |

## Business case talking points
- Duplicate parts are a well-known cost in manufacturing: each extra record adds purchasing, inventory, documentation and quality overhead.
- Engineers spend time searching for existing designs and often re-model parts that already exist.
- This copilot targets both, and **keeps an engineer in control of every change**.

## Responsible AI notes
- The AI only *suggests*; a human approves new parts and merges.
- Answers must cite sources, and the model is told to say "not found" rather than guess.
- No real client or employer data. In a real deployment, respect the PDM system's access permissions.
