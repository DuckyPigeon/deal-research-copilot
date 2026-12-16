import streamlit as st
import pandas as pd

from research.prioritization import prioritize_research
from research.source_quality import classify_company_sources
from research.source_health import assess_source_health

from urllib.parse import urlparse

from database.db import add_company

from research.crawler import collect_company_website
from research.extractor import extract_company_facts
from research.quality_control import run_quality_control

from research.enrichment import extract_company_enrichment
from research.metadata_extractor import extract_company_metadata

from research.claim_consolidation import consolidate_company_claims
from research.claim_quality import classify_claim_quality


from database.db import (
    initialize_database,
    get_all_companies,
    get_company,
    get_company_sources,
    get_company_facts,
    get_company_gaps,
    get_claim_evidence
)

from research.review import (
    update_fact_status,
    update_gap_status
)

from research.profile_generator import (
    export_company_profile,
    build_company_profile
)

from database.db import (
    initialize_database,
    get_all_companies,
    get_company,
    get_company_sources,
    get_company_facts,
    get_company_gaps,
    get_company_claims,
)

from research.action_queue import generate_research_actions, synchronize_research_actions

from database.db import (
    get_research_actions,
    get_research_action_summary,
    update_research_action_status
)

from research.excel_exporter import export_company_excel


# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Deal Research Copilot",
    page_icon="🔎",
    layout="wide"
)

initialize_database()


# --------------------------------
# HEADER
# --------------------------------

st.title("🔎 Deal Research Copilot")

st.caption(
    "Local-first company research and evidence management."
)

st.divider()


# --------------------------------
# COMPANY SELECTION
# --------------------------------

companies = get_all_companies()



# --------------------------------
# ADD COMPANY
# --------------------------------

st.sidebar.divider()
st.sidebar.subheader("Add Company")

with st.sidebar.form("add_company_form"):

    new_company_name = st.text_input("Company Name")
    new_company_website = st.text_input(
        "Company Website",
        placeholder="https://example.com"
    )

    submitted = st.form_submit_button("Add Company")

    if submitted:

        if not new_company_name.strip():
            st.sidebar.error("Company name is required.")

        else:
            website = new_company_website.strip() or None
            domain = None

            if website:
                if not website.startswith(("http://", "https://")):
                    website = "https://" + website

                parsed = urlparse(website)

                if parsed.scheme not in ("http", "https") or not parsed.hostname:
                    st.sidebar.error("Enter a valid HTTP or HTTPS website.")
                    st.stop()

                domain = parsed.hostname.lower()

            company_record = add_company(
                company_name=new_company_name.strip(),
                website=website,
                domain=domain
            )

            st.sidebar.success(
                f"Company registered: {company_record['company_name']}"
            )

            st.rerun()


if not companies:
    st.warning("No companies found. Add a company through the database first.")
    st.stop()

company_options = {
    f"{company['company_name']} (ID: {company['id']})": company["id"]
    for company in companies
}

selected_label = st.sidebar.selectbox(
    "Select Company",
    list(company_options.keys())
)

company_id = company_options[selected_label]

company = get_company(company_id)
selected_page = st.sidebar.radio(
    "Page",
    [
        "Company Overview",
        "Research Operations",
        "Research Facts",
        "Claims Review",
        "Research Priorities",
        "Research Action Queue",
        "Sources",
        "Research Gaps",
        "Exports"
    ]
)


st.header(company["company_name"])

st.write(
    company["description"]
    or "No company description recorded yet."
)

if company["website"]:
    st.markdown(f"Website: {company['website']}")

st.divider()

# --------------------------------
# RESEARCH OPERATIONS TAB
# --------------------------------

if selected_page == "Research Operations":
    st.subheader("Structured Metadata Extraction")

    if st.button("Extract Website Metadata"):
        with st.spinner("Extracting website metadata..."):
            result = extract_company_metadata(company_id)

        st.success("Metadata extraction completed!")

        st.write("Sources processed:", result["sources_processed"])
        st.write("Candidates submitted:", result["candidates_submitted"])
        st.write("Fields identified:", result["fields_found"])


    st.subheader("Research Operations")

    st.write(
        "Collect public website information, extract research candidates, "
        "and evaluate the collected evidence."
    )

    st.info(
        "Website collection respects robots.txt, uses bounded crawling, "
        "and stores collected source records locally."
    )

    if not company["website"]:

        st.warning(
            "This company does not have a website registered. "
            "Add one before starting collection."
        )

    else:

        st.write(f"Target website: {company['website']}")

        max_pages = st.slider(
            "Maximum pages to collect",
            min_value=1,
            max_value=25,
            value=10
        )

        delay_seconds = st.slider(
            "Delay between requests (seconds)",
            min_value=1.0,
            max_value=5.0,
            value=1.0,
            step=0.5
        )

        st.divider()

        # WEBSITE COLLECTION

        st.markdown("### 1. Collect Public Sources")

        if st.button(
            "Start Website Collection",
            disabled=not company["website"],
            use_container_width=True
        ):

            with st.spinner("Collecting public website pages..."):

                try:
                    result = collect_company_website(
                        company_id=company_id,
                        website=company["website"],
                        max_pages=max_pages,
                        delay_seconds=delay_seconds
                    )

                    st.success("Website collection finished.")

                    col1, col2, col3, col4 = st.columns(4)

                    col1.metric(
                        "Attempted",
                        result["pages_attempted"]
                    )

                    col2.metric(
                        "Saved",
                        result["pages_saved"]
                    )

                    col3.metric(
                        "Failed",
                        result["pages_failed"]
                    )

                    col4.metric(
                        "Skipped",
                        result["pages_skipped"]
                    )

                    st.rerun()

                except Exception as error:
                    st.error(f"Collection failed: {error}")

        st.divider()

        # EXTRACTION AND QUALITY CONTROL

        st.markdown("### 2. Extract and Evaluate Research")

        if st.button(
            "Run Extraction + Quality Control",
            use_container_width=True
        ):

            with st.spinner("Extracting candidates and checking quality..."):

                try:
                    extraction_result = extract_company_facts(company_id)

                    qc_result = run_quality_control(company_id)

                    st.success("Research processing completed.")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Sources Processed",
                        extraction_result["sources_processed"]
                    )

                    col2.metric(
                        "Candidates Extracted",
                        extraction_result["facts_extracted"]
                    )

                    col3.metric(
                        "Candidates Checked",
                        qc_result["candidates_checked"]
                    )

                    st.markdown("#### Quality Control Issues")

                    issues = qc_result.get("issues", [])

                    if issues:
                        for issue in issues:
                            st.write(f"- {issue}")
                    else:
                        st.success("No quality control issues reported.")

                    st.rerun()

                except Exception as error:
                    st.error(f"Research processing failed: {error}")


    # --------------------------------
    # COMPANY RESEARCH ENRICHMENT
    # --------------------------------

    st.divider()

    st.markdown("### 3. Company Research Enrichment")

    st.write(
        "Identify structured company research candidates "
        "from previously collected public website content."
    )

    if st.button(
        "Run Company Enrichment",
        use_container_width=True
    ):

        with st.spinner("Enriching company research..."):

            try:
                result = extract_company_enrichment(company_id)

                st.success("Company enrichment completed.")

                col1, col2 = st.columns(2)

                col1.metric(
                    "Sources Processed",
                    result["sources_processed"]
                )

                col2.metric(
                    "Candidates Submitted",
                    result["candidates_submitted"]
                )

                st.markdown("#### Fields Identified")

                if result["fields_found"]:

                    for field in result["fields_found"]:
                        st.write(f"- {field}")

                else:
                    st.info(
                        "No matching research candidates found. "
                        "This is not necessarily an error."
                    )

            except Exception as error:

                st.error(f"Enrichment failed: {error}")


# --------------------------------
# COMPANY OVERVIEW TAB
# --------------------------------

elif selected_page == "Company Overview":

    sources = get_company_sources(company_id)
    facts = get_company_facts(company_id)
    gaps = get_company_gaps(company_id)

    verified_facts = [
        fact for fact in facts
        if fact["review_status"] == "verified"
    ]
    pending_facts = [
        fact for fact in facts
        if fact["review_status"] == "pending"
    ]
    rejected_facts = [
        fact for fact in facts
        if fact["review_status"] == "rejected"
    ]
    open_gaps = [
        gap for gap in gaps
        if gap["status"] == "open"
    ]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Sources", len(sources))
    col2.metric("Verified Facts", len(verified_facts))
    col3.metric("Pending Candidates", len(pending_facts))
    col4.metric("Open Research Gaps", len(open_gaps))

    st.subheader("Company Information")

    overview = {
        "Company Name": company["company_name"],
        "Website": company["website"],
        "Domain": company["domain"],
        "Industry": company["industry"],
        "Headquarters": company["headquarters"],
        "Business Model": company["business_model"],
        "Research Status": company["research_status"]
    }

    st.dataframe(
        pd.DataFrame(
            overview.items(),
            columns=["Field", "Value"]
        ),
        width="stretch",
        hide_index=True
    )

    st.subheader("Research Progress")
    
    st.write(f"Total sources collected: {len(sources)}")
    st.write(f"Verified facts: {len(verified_facts)}")
    st.write(f"Pending candidates: {len(pending_facts)}")
    st.write(f"Rejected candidates: {len(rejected_facts)}")
    st.write(f"Open research gaps: {len(open_gaps)}")


    # --------------------------------
    # RESEARCH COVERAGE DASHBOARD
    # --------------------------------

    st.divider()
    st.subheader("Research Coverage")

    profile = build_company_profile(company_id)
    coverage = profile["overall_research_coverage"]
    field_coverage = coverage["field_coverage"]

    st.markdown("### Overall Field Coverage")

    st.progress(
        field_coverage["coverage_percentage"] / 100
    )

    st.metric(
        "Verified Research Coverage",
        f"{field_coverage['coverage_percentage']}%"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Verified Fields",
        field_coverage["verified_fields"]
    )

    col2.metric(
        "Pending Fields",
        field_coverage["pending_fields"]
    )

    col3.metric(
        "Rejected Fields",
        field_coverage["rejected_fields"]
    )

    col4.metric(
        "Missing Fields",
        field_coverage["missing_fields"]
    )

    st.caption(
        f"{field_coverage['verified_fields']} of "
        f"{field_coverage['total_fields']} research fields "
        "have verified information."
    )

    st.divider()

    # SECTION COVERAGE

    st.markdown("### Research Section Coverage")

    section_data = []

    for section_name, section in profile["research_sections"].items():

        section_coverage = section["coverage"]

        section_data.append({
            "Research Section": section_name,
            "Status": section_coverage["status"].upper(),
            "Verified": section_coverage["verified_count"],
            "Pending": section_coverage["pending_count"],
            "Rejected": section_coverage["rejected_count"],
            "Missing": section_coverage["missing_count"],
            "Explanation": section_coverage["explanation"]
        })

    st.dataframe(
        pd.DataFrame(section_data),
        width="stretch",
        hide_index=True
    )

    st.divider()

    # FIELD-LEVEL COVERAGE

    st.markdown("### Individual Research Fields")

    field_data = []

    for section_name, section in profile["research_sections"].items():

        for field_name, field in section["fields"].items():

            field_data.append({
                "Section": section_name,
                "Research Field": field_name,
                "Status": field["status"]["status"].upper(),
                "Verified": len(field["verified"]),
                "Pending": len(field["pending"]),
                "Rejected": len(field["rejected"]),
                "Total Candidates": field["total_candidates"]
            })

    st.dataframe(
        pd.DataFrame(field_data),
        width="stretch",
        hide_index=True
    )



# --------------------------------
# RESEARCH FACTS TAB
# --------------------------------

elif selected_page == "Research Facts":

    facts = get_company_facts(company_id)

    st.subheader("Research Candidates")

    if not facts:
        st.info("No research candidates available.")
    else:
        statuses = ["All"] + sorted({
            str(fact.get("review_status") or "unknown").lower()
            for fact in facts
        })
        fields = ["All"] + sorted({
            str(fact.get("field_name") or "unknown")
            for fact in facts
        })
        confidences = ["All"] + sorted({
            str(fact.get("confidence") or "unknown").lower()
            for fact in facts
        })

        st.markdown("### Filter Candidates")

        col1, col2 = st.columns(2)

        with col1:
            status_filter = st.selectbox(
                "Review Status",
                statuses,
                key="fact_status_filter"
            )
            field_filter = st.selectbox(
                "Field Name",
                fields,
                key="fact_field_filter"
            )

        with col2:
            confidence_filter = st.selectbox(
                "Confidence",
                confidences,
                key="fact_confidence_filter"
            )
            search_query = st.text_input(
                "Search Candidate Values",
                key="fact_search"
            )

        filtered_facts = []

        for fact in facts:
            status = str(
                fact.get("review_status") or "unknown"
            ).lower()
            field_name = str(
                fact.get("field_name") or "unknown"
            )
            confidence = str(
                fact.get("confidence") or "unknown"
            ).lower()
            candidate_value = str(
                fact.get("extracted_value") or ""
            )

            if status_filter != "All" and status != status_filter:
                continue
            if field_filter != "All" and field_name != field_filter:
                continue
            if confidence_filter != "All" and confidence != confidence_filter:
                continue
            if search_query and search_query.casefold() not in candidate_value.casefold():
                continue

            filtered_facts.append(fact)

        st.caption(
            f"Matching candidates: {len(filtered_facts)} of {len(facts)}"
        )
        st.divider()

        if not filtered_facts:
            st.info("No candidates match the selected filters.")
        else:
            col1, col2 = st.columns(2)

            with col1:
                page_size = st.selectbox(
                    "Candidates per page",
                    [10, 25, 50],
                    index=1,
                    key="fact_page_size"
                )

            total_pages = (len(filtered_facts) + page_size - 1) // page_size

            with col2:
                page_number = st.selectbox(
                    "Page",
                    options=list(range(1, total_pages + 1)),
                    format_func=lambda page: f"{page} of {total_pages}",
                    key="fact_page_number"
                )

            start_index = (page_number - 1) * page_size
            end_index = start_index + page_size
            visible_facts = filtered_facts[start_index:end_index]

            st.caption(
                f"Displaying candidates {start_index + 1}-"
                f"{min(end_index, len(filtered_facts))}"
            )

            for fact in visible_facts:
                with st.expander(
                    f"{fact['field_name']} — "
                    f"{fact['review_status'].upper()} "
                    f"(Fact #{fact['id']})"
                ):
                    st.write("**Candidate Value**")
                    st.write(fact["extracted_value"])
                    st.write("**Supporting Evidence**")

                    if fact.get("evidence_snippet"):
                        st.info(fact["evidence_snippet"])
                    else:
                        st.warning(
                            "No supporting evidence snippet available."
                        )

                    st.write("**Source**")
                    st.write(
                        fact["source_url"] or "No source URL available."
                    )
                    st.write(f"Confidence: {fact['confidence']}")
                    st.write(
                        f"Extraction method: {fact['extraction_method']}"
                    )
                    st.write(
                        f"Current review status: {fact['review_status']}"
                    )

                    if fact["review_status"] == "pending":
                        col1, col2 = st.columns(2)

                        with col1:
                            if st.button(
                                "Verify",
                                key=f"verify_{fact['id']}"
                            ):
                                update_fact_status(
                                    fact["id"],
                                    company_id,
                                    "verified"
                                )
                                st.rerun()

                        with col2:
                            if st.button(
                                "Reject",
                                key=f"reject_{fact['id']}"
                            ):
                                update_fact_status(
                                    fact["id"],
                                    company_id,
                                    "rejected"
                                )
                                st.rerun()


# --------------------------------
# CLAIMS REVIEW
# --------------------------------


elif selected_page == "Claims Review":

    st.subheader("Consolidated Research Claims")

    st.write(
        "Review exact-match research claims and inspect "
        "their original supporting facts and sources."
    )

    st.info(
        "Consolidation groups identical statements. "
        "It does not verify claims or determine their truth."
    )

    # --------------------------------
    # RUN CONSOLIDATION
    # --------------------------------

    st.markdown("### 1. Update Consolidated Claims")

    if st.button(
        "Run / Update Claim Consolidation",
        use_container_width=True
    ):

        with st.spinner("Consolidating research claims..."):

            try:
                result = consolidate_company_claims(company_id)

                st.success("Claim consolidation completed.")

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Eligible Facts",
                    result["eligible_facts"]
                )

                col2.metric(
                    "Exact-Match Groups",
                    result["exact_match_groups_processed"]
                )

                col3.metric(
                    "Evidence Links Processed",
                    result["evidence_links_processed"]
                )

                col4.metric(
                    "Rejected Facts Skipped",
                    result["rejected_facts_skipped"]
                )

                st.rerun()

            except Exception as error:
                st.error(f"Claim consolidation failed: {error}")

    st.divider()

    # --------------------------------
    # LOAD CLAIM SUMMARIES ONLY
    # --------------------------------

    claims = get_company_claims(company_id)

    st.markdown("### 2. Consolidated Claim Library")

    if not claims:

        st.info(
            "No consolidated claims found. "
            "Run claim consolidation to generate them."
        )

    else:

        # --------------------------------
        # CLASSIFY CLAIM QUALITY
        # --------------------------------

        for claim in claims:

            quality = classify_claim_quality(
                claim["field_name"],
                claim["display_value"]
            )

            claim["quality_status"] = quality["quality_status"]
            claim["quality_reasons"] = quality["quality_reasons"]

        # --------------------------------
        # CLAIM SUMMARY
        # --------------------------------

        total_supporting_facts = sum(
            claim["supporting_fact_count"]
            for claim in claims
        )

        total_supporting_sources = sum(
            claim["supporting_source_count"]
            for claim in claims
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Consolidated Claims", len(claims))
        col2.metric("Supporting Fact Links", total_supporting_facts)
        col3.metric("Source Links Across Claims", total_supporting_sources)

        st.divider()

        # --------------------------------
        # FILTER CLAIMS
        # --------------------------------

        fields = ["All"] + sorted({
            claim["field_name"]
            for claim in claims
        })

        quality_options = [
            "All",
            "clean",
            "mixed_content",
            "likely_noise",
            "needs_review",
        ]

        col1, col2, col3 = st.columns(3)

        with col1:
            field_filter = st.selectbox(
                "Research Field",
                fields,
                key="claim_field_filter"
            )

        with col2:
            minimum_sources = st.selectbox(
                "Minimum Supporting Sources",
                [0, 1, 2, 3, 5],
                key="claim_minimum_sources"
            )

        with col3:
            quality_filter = st.selectbox(
                "Claim Quality",
                quality_options,
                key="claim_quality_filter"
            )

        search_query = st.text_input(
            "Search Claims",
            key="claim_search"
        )

        # --------------------------------
        # APPLY FILTERS
        # --------------------------------

        filtered_claims = []

        for claim in claims:

            if (
                field_filter != "All"
                and claim["field_name"] != field_filter
            ):
                continue

            if (
                claim["supporting_source_count"] < minimum_sources
            ):
                continue

            if (
                quality_filter != "All"
                and claim["quality_status"] != quality_filter
            ):
                continue

            if (
                search_query
                and search_query.casefold()
                not in claim["display_value"].casefold()
            ):
                continue

            filtered_claims.append(claim)

        st.caption(
            f"Showing {len(filtered_claims)} matching claims "
            f"out of {len(claims)} total claims."
        )

        st.divider()

        # --------------------------------
        # PAGINATION
        # --------------------------------

        PAGE_SIZE = 25

        filter_signature = (
            field_filter,
            minimum_sources,
            quality_filter,
            search_query
        )

        if (
            st.session_state.get("claim_filter_signature")
            != filter_signature
        ):
            st.session_state.claim_page = 0
            st.session_state.claim_filter_signature = filter_signature

        total_pages = max(
            1,
            (len(filtered_claims) + PAGE_SIZE - 1) // PAGE_SIZE
        )

        current_page = st.session_state.get("claim_page", 0)

        current_page = min(
            current_page,
            total_pages - 1
        )

        st.session_state.claim_page = current_page

        start_index = current_page * PAGE_SIZE
        end_index = start_index + PAGE_SIZE

        page_claims = filtered_claims[
            start_index:end_index
        ]

        col1, col2, col3 = st.columns([1, 2, 1])

        with col1:
            if st.button(
                "Previous",
                disabled=current_page == 0,
                use_container_width=True
            ):
                st.session_state.claim_page -= 1
                st.rerun()

        with col2:
            st.markdown(
                f"<div style='text-align:center'>"
                f"Page {current_page + 1} of {total_pages}"
                f"</div>",
                unsafe_allow_html=True
            )

        with col3:
            if st.button(
                "Next",
                disabled=current_page >= total_pages - 1,
                use_container_width=True
            ):
                st.session_state.claim_page += 1
                st.rerun()

        st.divider()

        # --------------------------------
        # CLAIM LIST
        # --------------------------------

        st.markdown("### 3. Claim Results")

        quality_labels = {
            "clean": "CLEAN",
            "mixed_content": "MIXED CONTENT",
            "likely_noise": "LIKELY NOISE",
            "needs_review": "NEEDS REVIEW",
        }

        if not page_claims:

            st.info("No claims match the selected filters.")

        else:

            for claim in page_claims:

                with st.container(border=True):

                    st.markdown(
                        f"**{claim['field_name']}** "
                        f"— Claim #{claim['id']}"
                    )

                    st.write(claim["display_value"])

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Supporting Facts",
                        claim["supporting_fact_count"]
                    )

                    col2.metric(
                        "Supporting Sources",
                        claim["supporting_source_count"]
                    )

                    col3.write(
                        "**Quality**"
                    )

                    col3.write(
                        quality_labels.get(
                            claim["quality_status"],
                            claim["quality_status"].upper()
                        )
                    )

                    for reason in claim["quality_reasons"]:
                        st.caption(f"• {reason}")

        # --------------------------------
        # ON-DEMAND EVIDENCE VIEWER
        # --------------------------------

        st.divider()

        st.markdown("### 4. Original Evidence Viewer")

        if page_claims:

            claim_lookup = {
                claim["id"]: claim
                for claim in page_claims
            }

            selected_claim_id = st.selectbox(
                "Select a claim to inspect its original evidence",
                options=[None] + list(claim_lookup.keys()),
                format_func=lambda claim_id: (
                    "Choose a claim..."
                    if claim_id is None
                    else (
                        f"Claim #{claim_id} — "
                        f"{claim_lookup[claim_id]['display_value'][:90]}"
                    )
                ),
                key="claim_evidence_selection"
            )

            if selected_claim_id is not None:

                selected_claim = claim_lookup[selected_claim_id]

                st.markdown("#### Selected Consolidated Claim")

                st.write(selected_claim["display_value"])

                st.caption(
                    f"Quality: "
                    f"{quality_labels.get(selected_claim['quality_status'])}"
                )

                with st.spinner("Loading original supporting evidence..."):

                    evidence = get_claim_evidence(
                        claim_id=selected_claim_id,
                        company_id=company_id
                    )

                st.markdown("#### Original Supporting Evidence")

                if not evidence:

                    st.warning(
                        "No evidence records are linked to this claim."
                    )

                else:

                    st.caption(
                        f"{len(evidence)} original supporting fact(s) found."
                    )

                    for item in evidence:

                        with st.expander(
                            f"Original Fact #{item['fact_id']} — "
                            f"{item['review_status'].upper()}"
                        ):

                            st.write(item["extracted_value"])

                            col1, col2 = st.columns(2)

                            col1.metric(
                                "Review Status",
                                item["review_status"].upper()
                            )

                            col2.metric(
                                "Confidence",
                                item["confidence"]
                            )

                            if item.get("evidence_snippet"):

                                st.markdown("**Evidence Snippet**")

                                st.info(item["evidence_snippet"])

                            else:

                                st.caption(
                                    "No evidence snippet available."
                                )

                            if item.get("source_url"):

                                st.markdown(
                                    f"[Open Original Source]({item['source_url']})"
                                )

                            else:

                                st.caption("No source URL available.")


# --------------------------------
# RESEARCH PRIORITIES
# --------------------------------

elif selected_page == "Research Priorities":

    st.subheader("Research Prioritization")

    st.write(
        "Identify outstanding research needs using deterministic "
        "rules based on candidate availability and analyst review status."
    )

    st.info(
        "Priorities measure research completeness, not company quality "
        "or investment attractiveness."
    )

    with st.spinner("Assessing research priorities..."):

        result = prioritize_research(company_id)

    summary = result["summary"]
    priorities = result["priorities"]
    open_gaps = result["open_gaps"]

    # --------------------------------
    # PRIORITY SUMMARY
    # --------------------------------

    st.markdown("### 1. Research Priority Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("High Priority", summary["high"])
    col2.metric("Medium Priority", summary["medium"])
    col3.metric("Complete Fields", summary["complete"])
    col4.metric("Open Research Gaps", summary["open_gaps"])

    st.divider()

    # --------------------------------
    # FIELD-LEVEL PRIORITIES
    # --------------------------------

    st.markdown("### 2. Field-Level Research Priorities")

    if not priorities:

        st.info("No research fields are configured for prioritization.")

    else:

        priority_data = []

        for item in priorities:

            priority_data.append({
                "Research Field": item["field_name"],
                "Status": item["status"].upper(),
                "Priority": item["priority"].upper(),
                "Verified": item["verified_count"],
                "Pending": item["pending_count"],
                "Rejected": item["rejected_count"],
                "Explanation": item["explanation"]
            })

        st.dataframe(
            pd.DataFrame(priority_data),
            width="stretch",
            hide_index=True
        )

    st.divider()

    # --------------------------------
    # OPEN RESEARCH GAPS
    # --------------------------------

    st.markdown("### 3. Outstanding Research Gaps")

    if not open_gaps:

        st.success("No open research gaps currently recorded.")

    else:

        st.caption(
            f"{len(open_gaps)} outstanding research gap(s) require attention."
        )

        for gap in open_gaps:

            with st.expander(
                f"{gap['field_name']} — OPEN (Gap #{gap['id']})"
            ):

                st.write(gap["description"])

                st.caption(
                    "This gap remains open in the research database."
                )

    st.divider()

    st.caption(
        "Priority assessments are generated from current research records. "
        "Analyst review remains necessary."
    )


elif selected_page == "Research Action Queue":

    st.subheader("Research Action Queue")

    st.write(
        "Organize outstanding research tasks by priority "
        "so analysts can focus on the most important gaps first."
    )

    st.info(
        "Actions are recommendations for analyst work. "
        "Completing an action does not automatically verify research."
    )

    # Generate new actions from current priorities.
    if st.button("Refresh Recommended Actions"):

        priority_result = prioritize_research(company_id)
        result = synchronize_research_actions(company_id, priority_result)

        st.success(
            f"Actions synchronized: "
            f"{result['created_count']} created, "
            f"{result['updated_count']} updated, "
            f"{result['retired_count']} retired."
        )

        st.rerun()


        with st.spinner("Assessing research needs..."):

            priority_result = prioritize_research(company_id)

            result = generate_research_actions(
                company_id,
                priority_result
            )

        st.success(
            f"{result['created_count']} new action(s) generated."
        )

        st.rerun()

    actions = get_research_actions(company_id)
    summary = get_research_action_summary(company_id)

    # Build summary counts.
    counts = {
        "recommended": 0,
        "in_progress": 0,
        "completed": 0,
        "deferred": 0, 
        "retired": 0
    }

    for item in summary:
        counts[item["status"]] += item["action_count"]

    total_actions = len(actions)

    st.markdown("### 1. Action Progress")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Actions", total_actions)
    col2.metric("Recommended", counts["recommended"])
    col3.metric("In Progress", counts["in_progress"])
    col4.metric("Completed", counts["completed"])
    col5.metric("Retired", counts["retired"])

    if total_actions:
        completion_rate = (
            counts["completed"] / total_actions
        )

        st.progress(completion_rate)

        st.caption(
            f"{completion_rate:.0%} of research actions completed."
        )

    st.divider()

    # Display tasks by priority.
    st.markdown("### 2. Research Tasks")

    status_filter = st.selectbox(
        "Filter Actions",
        [
            "All Actions",
            "Outstanding Actions",
            "Completed Actions",
            "Deferred Actions"
        ]
    )

    if status_filter == "Outstanding Actions":
        visible_actions = [
            action for action in actions
            if action["status"] in ("recommended", "in_progress")
        ]

    elif status_filter == "Completed Actions":
        visible_actions = [
            action for action in actions
            if action["status"] == "completed"
        ]

    elif status_filter == "Deferred Actions":
        visible_actions = [
            action for action in actions
            if action["status"] == "deferred"
        ]

    else:
        visible_actions = actions


    for priority in ["high", "medium", "low"]:

        priority_actions = [
            action for action in visible_actions
            if action["priority"] == priority
        ]

        if not priority_actions:
            continue

        st.markdown(f"#### {priority.upper()} PRIORITY")

        for action in priority_actions:

            with st.expander(
                f"{action['action_title']} "
                f"— {action['status'].replace('_', ' ').title()}"
            ):

                st.write(action["action_description"])

                st.caption(
                    f"Field: {action['field_name']}"
                )

                if action["rationale"]:
                    st.caption(
                        f"Reason: {action['rationale']}"
                    )

                statuses = [
                    "recommended",
                    "in_progress",
                    "completed",
                    "deferred"
                ]

                current_index = statuses.index(
                    action["status"]
                )

                with st.form(
                    key=f"action_status_{action['id']}"
                ):

                    new_status = st.selectbox(
                        "Task Status",
                        statuses,
                        index=current_index,
                        format_func=lambda value: value.replace(
                            "_", " "
                        ).title()
                    )

                    submitted = st.form_submit_button(
                        "Update Task"
                    )

                    if submitted:

                        success = update_research_action_status(
                            action["id"],
                            company_id,
                            new_status
                        )

                        if success:
                            st.success("Task status updated.")
                            st.rerun()
                        else:
                            st.error("Unable to update task.")

    st.divider()

    st.markdown("### 3. Analyst Workflow")

    st.caption(
        "Research actions track analyst progress independently "
        "of candidate review, claim verification, and evidence."
    )




# --------------------------------
# SOURCES TAB
# --------------------------------

elif selected_page == "Sources":

    sources = get_company_sources(company_id)

    st.subheader("Collected Sources")

    if not sources:
        st.info("No sources collected yet.")

    else:

        st.caption(
            "Classify collected sources to assess their origin and research quality."
        )

        if st.button(
            "Classify Sources",
            key="classify_company_sources"
        ):

            classification_result = classify_company_sources(
                company_id,
                "microsoft.com"
            )


            company_domain = company.get("domain")

            if not company_domain:
                st.warning(
                    "Company domain is unavailable. "
                    "Please update the company profile before classification."
                )
            else:
                classification_result = classify_company_sources(
                    company_id,
                    company_domain
                )

                st.success(
                    f"Successfully classified "
                    f"{classification_result['summary']['sources_classified']} sources."
                )

                st.rerun()


            st.success(
                f"Successfully classified "
                f"{classification_result['summary']['sources_classified']} sources."
            )

            st.rerun()

        # Refresh source records after classification
        sources = get_company_sources(company_id)

        # Source quality summary
        high_count = sum(
            source.get("quality_label") == "high"
            for source in sources
        )

        medium_count = sum(
            source.get("quality_label") == "medium"
            for source in sources
        )

        low_count = sum(
            source.get("quality_label") == "low"
            for source in sources
        )

        unknown_count = sum(
            source.get("quality_label") == "unknown"
            for source in sources
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("High Quality", high_count)
        col2.metric("Medium Quality", medium_count)
        col3.metric("Low Quality", low_count)
        col4.metric("Unknown", unknown_count)

        st.divider()

        
        source_data = []

        # Build source records
        for source in sources:
            health = assess_source_health(source)

            source_data.append({
                "Source ID": source["id"],
                "Title": source["title"],
                "URL": source["url"],
                "Crawl Status": source["crawl_status"],
                "HTTP Status": source["http_status"],
                "Retrieved": source["retrieved_at"],
                "Source Type": source.get("source_type", "unknown"),
                "Quality": source.get("quality_label", "unknown"),
                "Content": health["content_status"],
                "Health": health["health_status"],
                "Health Explanation": health["health_explanation"]
            })

        # Calculate health metrics ONCE
        health_counts = {
            "usable": 0,
            "empty_content": 0,
            "crawl_failed": 0,
            "skipped": 0,
            "pending": 0
        }

        for source in sources:
            health = assess_source_health(source)
            health_counts[health["health_status"]] += 1

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Usable", health_counts["usable"])
        col2.metric("Empty Content", health_counts["empty_content"])
        col3.metric("Crawl Failed", health_counts["crawl_failed"])
        col4.metric("Skipped", health_counts["skipped"])
        col5.metric("Pending", health_counts["pending"])

        st.divider()

        st.dataframe(
            pd.DataFrame(source_data),
            width="stretch",
            hide_index=True
        )



# --------------------------------
# RESEARCH GAPS TAB
# --------------------------------

elif selected_page == "Research Gaps":

    gaps = get_company_gaps(company_id)

    st.subheader("Research Gaps")

    if not gaps:
        st.success("No research gaps recorded.")
    else:

        for gap in gaps:

            with st.expander(
                f"{gap['field_name']} — {gap['status'].upper()} "
                f"(Gap #{gap['id']})"
            ):

                st.write(gap["description"])

                st.write(
                    f"Current status: {gap['status']}"
                )

                if gap["status"] == "open":

                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button(
                            "Mark Resolved",
                            key=f"resolve_{gap['id']}"
                        ):
                            update_gap_status(
                                gap["id"],
                                company_id,
                                "resolved"
                            )
                            st.rerun()

                    with col2:
                        if st.button(
                            "Not Applicable",
                            key=f"na_{gap['id']}"
                        ):
                            update_gap_status(
                                gap["id"],
                                company_id,
                                "not_applicable"
                            )
                            st.rerun()


# --------------------------------
# EXPORT TAB
# --------------------------------

elif selected_page == "Exports":

    st.subheader("Research Deliverables")

    st.write(
        "Generate downloadable company research files "
        "from the current database records."
    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "Generate JSON Profile",
            width="stretch"
        ):

            output_path, profile = export_company_profile(company_id)

            st.success("JSON profile generated.")

            st.download_button(
                label="Download JSON Profile",
                data=output_path.read_bytes(),
                file_name=output_path.name,
                mime="application/json"
            )

    with col2:

        if st.button(
            "Generate Excel Workbook",
            width="stretch"
        ):

            output_path = export_company_excel(company_id)

            st.success("Excel workbook generated.")

            st.download_button(
                label="Download Excel Workbook",
                data=output_path.read_bytes(),
                file_name=output_path.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )


# --------------------------------
# FOOTER
# --------------------------------

st.divider()

st.caption(
    "Deal Research Copilot | Local Research Environment | "
    "Analyst verification required"
)
