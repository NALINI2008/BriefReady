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