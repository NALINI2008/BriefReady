import streamlit as st
import re
import json
import time

st.set_page_config(
    page_title="BriefReady | Glass-Box Requirement Auditor",
    page_icon="📋",
    layout="wide"
)

st.title("📋 BriefReady — Glass-Box Requirement & Anti-Guessing Workspace")
st.caption("Turn messy client messages into verified briefs without silent assumptions.")

VAGUE_TERMS = {
    "modern": "Subjective design style; needs visual references, color palette, or layout examples.",
    "quickly": "Unbounded timeline; needs an exact calendar deadline or target launch week.",
    "asap": "Urgent but undefined; needs a specific delivery date and priority ranking.",
    "simple": "Ambiguous scope; needs exact page count and feature boundaries.",
    "clean": "Subjective UI preference; needs wireframes or brand guidelines.",
    "user-friendly": "Undefined UX standard; needs target user personas and accessibility needs.",
    "fast": "Performance or timeline ambiguity; needs target load time or delivery date.",
    "basic": "Unclear minimum feature set; needs an explicit list of must-have functions.",
    "good": "Subjective quality metric; needs measurable acceptance criteria (Definition of Done).",
    "affordable": "Undefined budget constraint; needs a specific budget range."
}

def verify_quote_in_text(quote: str, source_text: str) -> bool:
    if not quote or quote == "N/A":
        return False
    clean_quote = quote.strip().strip('"').strip("'").lower()
    return clean_quote in source_text.lower()

def analyze_request_hybrid(raw_text: str, api_key: str = "") -> dict:
    if api_key.strip():
        try:
            import urllib.request
            prompt = (
                "You are BriefReady, a strict anti-guessing requirement auditor. Analyze the client message.\n"
                "1. NEVER invent unstated features, page counts, deadlines, or budgets.\n"
                "2. Categorize findings into 'confirmed', 'unclear', and 'missing'.\n"
                "3. Include verbatim 'exact_quote' for 'confirmed' and 'unclear'.\n"
                "4. Return ONLY valid JSON with keys: confirmed, unclear, missing, deliverables, questions.\n\n"
                f"Client Message:\n{raw_text}"
            )
            req_data = json.dumps({
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://openai.com",
                data=req_data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key.strip()}"
                }
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                content = result["choices"][0]["message"]["content"]
                content = re.sub(r"^```json\s*|\s*```$", "", content.strip())
                parsed = json.loads(content)
                for item in parsed.get("confirmed", []):
                    item["verified"] = verify_quote_in_text(item.get("exact_quote", ""), raw_text)
                for item in parsed.get("unclear", []):
                    item["verified"] = verify_quote_in_text(item.get("exact_quote", ""), raw_text)
                return parsed
        except Exception as e:
            st.warning(f"API fallback triggered ({e}). Running built-in deterministic auditor.")

    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', raw_text.strip()) if s.strip()]
    confirmed = []
    unclear = []
    deliverables = []

    action_patterns = [
        (r'\b(build|create|develop|design|make|redesign|need|want|looking for)\b.*', "Requested Deliverable"),
        (r'\b(\d+\s*(?:pages?|screens?|features?|sections?|days?|weeks?|months?))\b', "Explicit Constraint"),
        (r'\b(by\s+[A-Z][a-z]+\s+\d+|by\s+\d{1,2}/\d{1,2}|before\s+\w+|deadline\s+is\s+[^.!?]+)', "Explicit Timeline"),
        (r'(\$\d+[\d,]*|₹\d+[\d,]*|\d+k\s*budget)', "Stated Budget"),
        (r'\b(we will provide|client will send|i have the content|using our)\b.*', "Client Responsibility")
    ]

    for sent in sentences:
        matched_any = False
        for pattern, label in action_patterns:
            if re.search(pattern, sent, re.IGNORECASE):
                confirmed.append({
                    "point": f"{label}: {sent}",
                    "exact_quote": sent,
                    "verified": verify_quote_in_text(sent, raw_text)
                })
                if "Deliverable" in label:
                    deliverables.append(sent)
                matched_any = True
                break
        if not matched_any and len(sent.split()) >= 3:
            confirmed.append({
                "point": f"Stated Context: {sent}",
                "exact_quote": sent,
                "verified": verify_quote_in_text(sent, raw_text)
            })

    for sent in sentences:
        for word, explanation in VAGUE_TERMS.items():
            if re.search(rf'\b{re.escape(word)}\b', sent, re.IGNORECASE):
                unclear.append({
                    "term": word,
                    "exact_quote": sent,
                    "reason": explanation,
                    "verified": verify_quote_in_text(sent, raw_text)
                })

    lower_text = raw_text.lower()
    missing = []
    questions = []

    if not re.search(r'\b(\d+\s*pages?|\d+\s*screens?|home|about|contact|dashboard|login|checkout)\b', lower_text):
        missing.append({"area": "Exact Page / Screen Count & Features", "impact": "Cannot estimate effort without knowing exact pages or functions."})
        questions.append({"priority": "P1 (High)", "question": "Which exact pages or core features must be included in version 1?"})

    if not re.search(r'\b(by\s+\w+\s+\d+|\d{1,2}/\d{1,2}|next\s+week|friday|monday|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b', lower_text):
        missing.append({"area": "Concrete Target Deadline", "impact": "Words like 'quickly' or 'ASAP' do not set a verifiable date."})
        questions.append({"priority": "P1 (High)", "question": "What is your exact target launch date or preferred delivery timeline?"})

    if not re.search(r'\b(content|copy|images|photos|logo|branding|assets|text)\b', lower_text):
        missing.append({"area": "Content & Brand Asset Ownership", "impact": "Unclear whether the client supplies text, images, and logo."})
        questions.append({"priority": "P2 (Medium)", "question": "Will you provide the website copy, images, and branding assets, or should we include content creation?"})

    if not re.search(r'(\$|₹|budget|cost|price|quote)', lower_text):
        missing.append({"area": "Budget Range", "impact": "Prevents proposing technical solutions outside financial expectations."})
        questions.append({"priority": "P2 (Medium)", "question": "Do you have an estimated budget range in mind for this project?"})

    if not re.search(r'\b(done|launch|hosting|domain|deploy|approval|sign-off)\b', lower_text):
        missing.append({"area": "Definition of Done & Hosting Handoff", "impact": "Unclear whether delivery means source code only or live deployment."})
        questions.append({"priority": "P3 (Standard)", "question": "What defines 'done' for you—source files only, or full deployment to your live domain/hosting?"})

    if not deliverables:
        deliverables.append("Core deliverable scope [To be confirmed with client]")

    return {
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "deliverables": deliverables,
        "questions": questions
    }
if "audit_result" not in st.session_state:
    st.session_state.audit_result = None
if "source_text" not in st.session_state:
    st.session_state.source_text = ""
if "brief_history" not in st.session_state:
    st.session_state.brief_history = []

SAMPLES = {
    "Select a sample client message...": "",
    "Sample 1: Vague Website Request": "Hi! Can you build a modern website quickly for our new bakery? It needs to look clean and user-friendly. Let's get this done ASAP!",
    "Sample 2: Partial App Request": "We need a simple 4-page portfolio app for our design studio by December 20. We will provide all project photos, but we need you to handle the layout. Budget is around ₹25,000.",
    "Sample 3: Messy IoT / Dashboard Chat": "Hey, looking for an IoT dashboard to monitor factory temperature sensors in real time. Must be fast and easy for supervisors to read on mobile."
}

with st.sidebar:
    st.header("⚙️ Engine & Disclosures")
    api_key = st.text_input("Optional OpenAI API Key", type="password", help="Leave blank to use built-in deterministic Python auditor.")
    st.info("**Anti-Guessing Guarantee:** BriefReady never invents missing requirements. Unsettled fields are marked `[To be confirmed]`.")
    st.divider()
    st.markdown("**Round 2 Three Improvements:**")
    st.markdown("1. **Deterministic Quote Verifier:** Validates every citation against source text.")
    st.markdown("2. **Vague-Word Radar:** Flags subjective terms (`modern`, `ASAP`, `simple`).")
    st.markdown("3. **Safe Checkpoints:** Save & revert brief versions anytime.")

col_left, col_mid, col_right = st.columns([1, 1.2, 1.2], gap="medium")

with col_left:
    st.subheader("1️⃣ Original Client Request")
    selected_sample = st.selectbox("Quick-load test case:", list(SAMPLES.keys()))
    default_val = SAMPLES[selected_sample] if selected_sample != "Select a sample client message..." else st.session_state.source_text

    raw_input = st.text_area(
        "Paste client chat or email here:",
        value=default_val,
        height=200,
        placeholder="e.g., Build a modern website quickly..."
    )

    if st.button("🔍 Run Glass-Box Audit", type="primary", use_container_width=True):
        if raw_input.strip():
            st.session_state.source_text = raw_input.strip()
            with st.status("Running Step-by-Step Audit...", expanded=True) as status:
                st.write("Step 1: Extracting explicit facts & exact quotes...")
                time.sleep(0.2)
                st.write("Step 2: Scanning for vague or subjective wording...")
                time.sleep(0.2)
                st.write("Step 3: Identifying missing project decisions...")
                res = analyze_request_hybrid(st.session_state.source_text, api_key)
                st.session_state.audit_result = res
                status.update(label="Audit Complete — Zero Assumptions Made!", state="complete", expanded=False)
        else:
            st.error("Please paste a project request first.")

    if st.session_state.source_text:
        st.divider()
        st.markdown("**📌 Anchored Original Wording:**")
        st.info(f'"{st.session_state.source_text}"')

with col_mid:
    st.subheader("2️⃣ Glass-Box Requirement Audit")
    res = st.session_state.audit_result

    if res:
        st.markdown("#### ✅ Confirmed Requirements")
        if res["confirmed"]:
            for item in res["confirmed"]:
                badge = "Verified Quote" if item.get("verified") else "Quote Check"
                with st.expander(f"Confirmed: {item['point'][:55]}...", expanded=True):
                    st.write(item["point"])
                    st.caption(f"📎 **Exact Quote ({badge}):** \"{item['exact_quote']}\"")
        else:
            st.warning("No concrete requirements confirmed yet.")

        st.markdown("#### ⚠️ Unclear Wording (Vague Terms)")
        if res["unclear"]:
            for item in res["unclear"]:
                with st.expander(f"Flagged Term: '{item['term']}'", expanded=True):
                    st.write(f"**Why it's risky:** {item['reason']}")
                    st.caption(f"📎 **Exact Quote:** \"{item['exact_quote']}\"")
        else:
            st.success("No vague buzzwords detected.")

        st.markdown("#### ❓ Missing Decisions (Unsettled)")
        if res["missing"]:
            for item in res["missing"]:
                st.error(f"**{item['area']}** — {item['impact']}")
        else:
            st.success("All core project pillars are accounted for!")
    else:
        st.write("👈 Paste a request on the left and click **Run Glass-Box Audit**.")

with col_right:
    st.subheader("3️⃣ Editable Brief & Client Questions")
    if res:
        tab_brief, tab_check, tab_qs = st.tabs(["📝 Draft Brief", "☑️ Checklist", "💬 Client Questions"])

        confirmed_lines = "\n".join([f"- {c['point']} (Quote: \"{c['exact_quote']}\")" for c in res["confirmed"]]) or "- [To be confirmed]"
        unclear_lines = "\n".join([f"- '{u['term']}' in \"{u['exact_quote']}\" -> [To be confirmed]" for u in res["unclear"]]) or "- None detected"
        missing_lines = "\n".join([f"- {m['area']}: [To be confirmed]" for m in res["missing"]]) or "- None"

        generated_brief = (
            "PROJECT BRIEF (DRAFT — VERIFIED FACTS ONLY)\n\n"
            f"1. ORIGINAL REQUEST:\n\"{st.session_state.source_text}\"\n\n"
            f"2. CONFIRMED REQUIREMENTS:\n{confirmed_lines}\n\n"
            f"3. UNCLEAR TERMS REQUIRING CLARIFICATION:\n{unclear_lines}\n\n"
            f"4. UNRESOLVED FIELDS (DO NOT ASSUME):\n{missing_lines}\n"
        )

        with tab_brief:
            st.caption("Edit freely below. Unresolved fields are marked `[To be confirmed]`.")
            edited_brief = st.text_area("Editable Project Brief:", value=generated_brief, height=300, key="brief_editor")

            c1, c2 = st.columns(2)
            with c1:
                if st.button("💾 Save Checkpoint", use_container_width=True):
                    st.session_state.brief_history.append(edited_brief)
                    st.toast("Saved brief checkpoint!")
            with c2:
                st.download_button(
                    "⬇️ Download Brief (.txt)",
                    data=edited_brief,
                    file_name="BriefReady_Draft.txt",
                    mime="text/plain",
                    use_container_width=True
                )

            with st.expander("📋 One-Click Copy View"):
                st.code(edited_brief, language="markdown")

            if st.session_state.brief_history:
                st.caption(f"Saved Checkpoints: {len(st.session_state.brief_history)}")
                if st.button("↩️ Revert to Last Saved Checkpoint"):
                    st.info("Restored last checkpoint in preview below:")
                    st.code(st.session_state.brief_history[-1], language="markdown")

        with tab_check:
            st.markdown("**Deliverables & Scope Verification Checklist**")
            for idx, d in enumerate(res["deliverables"]):
                st.checkbox(f"Confirmed Scope: {d}", value=True, key=f"deliv_{idx}")
            for idx, m in enumerate(res["missing"]):
                st.checkbox(f"[To be confirmed] Clarify {m['area']}", value=False, key=f"miss_{idx}")

        with tab_qs:
            st.caption("Prioritized, polite questions ready to copy and send to your client:")
            q_lines = ["Hi! Thanks for sharing your project idea. Before we start, could you clarify a few quick details so we get everything right?\n"]
            for idx, q in enumerate(res["questions"], 1):
                st.markdown(f"**{idx}. [{q['priority']}]** {q['question']}")
                q_lines.append(f"{idx}. {q['question']}")
            q_lines.append("\nOnce these are confirmed, I'll finalize the project plan and timeline!")
            full_q_text = "\n".join(q_lines)

            st.divider()
            st.markdown("**📋 Copy & Paste Message for Client:**")
            st.code(full_q_text, language="markdown")
    else:
        st.write("Your editable brief, checklist, and prioritized client questions will appear here once analyzed.")
 