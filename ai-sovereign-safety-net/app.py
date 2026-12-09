"""Session-local Streamlit interface for preliminary regulatory assessments."""
import ast
import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from audit_engine import audit_code
from approved_citations import approved_for_rule
from report_generator import render_report, text

SAFE_EXAMPLE = 'import logging\n\nlogger = logging.getLogger(__name__)\nlogger.info("Application started")\n'
PII_EXAMPLE = 'import logging\n\nlogger = logging.getLogger(__name__)\nlogger.info("User email: %s", user.email)\n'
MAX_CHARS = 100000
REASONS = {
    'NO_FINDINGS_IN_ASSESSED_SCOPE': 'No findings were detected within the analyzed scope.',
    'STATIC_FINDING_REQUIRES_REVIEW': 'The detected pattern needs review of applicability and safeguards.',
    'OFFLINE_STATIC_FINDING': 'The finding comes from static analysis; no AI analysis was requested.',
    'LLM_ANALYSIS_UNAVAILABLE': 'The AI analysis was unavailable or unsuccessful.',
    'CITATION_VALIDATION_UNRESOLVED': 'Citation validation is incomplete or unresolved.',
    'LEGAL_REASONING_UNVALIDATED': 'Legal reasoning has not been independently validated.',
    'FUTURE_OBLIGATION': 'A mapped obligation starts in the future and needs a preparedness review.',
    'RULE_MAPPING_MISSING': 'The detected finding has no available rule mapping.',
    'TEMPORAL_STATUS_MISSING': 'A mapped rule has no usable temporal status.',
    'INVALID_RULE_ENTRY': 'A mapped rule entry is malformed.',
    'UNKNOWN_RULE_JURISDICTION': 'A mapped rule has an unknown jurisdiction.',
    'RULE_ID_MISSING': 'A mapped rule has no rule ID.',
    'INVALID_FINDING': 'A finding could not be interpreted.',
    'FINDINGS_UNAVAILABLE': 'Findings are unavailable.',
    'JURISDICTIONS_UNAVAILABLE': 'Jurisdiction assessments are unavailable.',
}


def validate_input(source):
    if not source or not source.strip():
        return 'Enter Python code or choose an example before running an assessment.'
    if len(source) > MAX_CHARS:
        return 'Input exceeds the 100,000 character limit.'
    try:
        ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return 'The submitted text is not valid Python syntax.'
    return None


def read_upload(upload):
    if not upload:
        return None, 'Choose a Python file to assess.'
    if not upload.name.lower().endswith('.py'):
        return None, 'Unsupported file. Choose a .py file.'
    if upload.size > 400000:
        return None, 'File is too large; the input limit is 100,000 characters.'
    try:
        source = upload.getvalue().decode('utf-8-sig')
    except UnicodeDecodeError:
        return None, 'The Python file must use UTF-8 encoding.'
    return source, validate_input(source)


def configured_key():
    """Do not mutate process environment; each session can supply its own secret."""
    key = os.environ.get('OPENROUTER_API_KEY') or dotenv_values(ROOT / '.env').get('OPENROUTER_API_KEY')
    if key:
        return key
    try:
        return st.secrets.get('OPENROUTER_API_KEY')
    except (FileNotFoundError, KeyError, OSError):
        return None


def clear_assessment():
    for key in ('result', 'report', 'assessed_source', 'code_input', 'mode', 'source_kind'):
        st.session_state.pop(key, None)
    st.session_state['upload_generation'] = st.session_state.get('upload_generation', 0) + 1


def display_results(result):
    findings = result['findings']
    decision = result['decision']
    overall = decision['overall']
    st.divider()
    st.subheader('Assessment results')
    st.caption(f"Assessment date: {result['assessment_date']} · {result['execution_mode']} mode")
    st.markdown(f"### {text(overall['decision_status'])}")
    for code in overall.get('reason_codes', []):
        st.write(REASONS.get(code, 'An assessment condition requires review.'))
    provisions = {r.get('rule_id') for f in findings for r in f.get('regulatory_rules', []) if r.get('rule_id')}
    metrics = st.columns(3)
    metrics[0].metric('Detected findings', len(findings))
    metrics[1].metric('Distinct provisions', len(provisions))
    metrics[2].metric('Future obligations', len(overall.get('future_regulatory_obligations', [])))
    states = [f.get('citation_validation', {}).get('status', 'not assessed') for f in findings]
    st.caption(f"Citation validation, per finding: {states.count('valid_citations')} valid · {states.count('unresolved')} unresolved · {states.count('not assessed')} not assessed")
    st.caption('Citation validation checks source grounding. It does not validate legal reasoning.')
    columns = st.columns(2)
    for column, name in zip(columns, ('EU', 'India')):
        result_j = decision['jurisdictions'].get(name, {})
        column.markdown(f"**{name}** · {text(result_j.get('decision_status'))}")
        for code in result_j.get('reason_codes', []):
            column.caption(REASONS.get(code, 'An assessment condition requires review.'))
    with st.expander('Detected findings and code lines'):
        if not findings: st.write('No findings detected within the assessed scope.')
        for f in findings:
            st.write(f"{text(f.get('check_id'))} · line {text(f.get('line'))} · {text(f.get('risk'))}")
            st.caption('PII field labels: ' + ', '.join(text(x) for x in f.get('pii_fields', [])) + ' · Evidence: ' + text(f.get('evidence_level')))
            line_number = f.get('line')
            source_lines = st.session_state.get('assessed_source', '').splitlines()
            if isinstance(line_number, int) and not isinstance(line_number, bool) and 1 <= line_number <= len(source_lines):
                st.caption(f'Assessed source · line {line_number}')
                st.code(source_lines[line_number - 1], language='python')
            else:
                st.caption('The assessed source line is unavailable.')
    with st.expander('Mapped regulatory provisions'):
        if not findings: st.write('No provisions mapped to findings.')
        for f in findings:
            for r in f.get('regulatory_rules', []):
                st.write(f"{text(r.get('jurisdiction'))} · {text(r.get('rule_id'))} · {text(r.get('legal_source'))} {text(r.get('article'))}")
                st.caption(f"{text(r.get('requirement'))} Applicability: {text(r.get('applicability'))} Status: {text(r.get('temporal_status'))}; applicable from {text(r.get('applicable_from'))}.")
    with st.expander('Approved quotations and sources'):
        st.caption('Selected excerpts may not contain the complete provision.')
        for f in findings:
            for rule in f.get('regulatory_rules', []):
                item = next((x for x in f.get('regulatory_evidence', []) if x['rule'].get('rule_id') == rule.get('rule_id')), None)
                approval = item.get('approved_citations', {}) if item else approved_for_rule(rule)
                if approval.get('status') != 'approved':
                    st.write(f"{text(rule.get('rule_id'))}: approved evidence unavailable.")
                for excerpt in approval.get('excerpts', []):
                    st.write(f"{text(rule.get('rule_id'))} · {text(excerpt.get('source_file'))} · page {text(excerpt.get('page_number'))} · {text(excerpt.get('chunk_id'))}")
                    st.text(excerpt['text'])
    with st.expander('Preliminary IRAC analysis'):
        st.caption('Model-generated analysis is legally unvalidated. It is not a deterministic compliance decision.')
        for f in findings:
            llm = f.get('llm_analysis')
            if not llm: st.write('Not requested in offline mode.')
            elif llm.get('status') != 'success': st.write('AI analysis was unavailable; static findings remain available.')
            else:
                for a in llm.get('analyses', []):
                    if not isinstance(a, dict): continue
                    st.write(f"{text(a.get('jurisdiction'))} · {text(a.get('assessment_status'))}")
                    for label, key in [('Issue','issue'), ('Application','application'), ('Conclusion','conclusion')]:
                        st.write(f"{label}: {text(a.get(key))}")
                    for label, key in [('Observed facts', 'observed_facts'), ('Counterarguments', 'counterarguments'),
                                       ('Missing information', 'missing_information'), ('Suggested actions', 'recommended_actions')]:
                        values = a.get(key)
                        st.write(f'{label}:')
                        if isinstance(values, list) and values:
                            for value in values:
                                st.write('• ' + text(value))
                        else:
                            st.write('None provided.')
    for label, key in [('Unresolved questions','unresolved_questions'), ('Recommended actions','recommended_actions')]:
        with st.expander(label):
            values = overall.get(key, [])
            if not values: st.write('None recorded.')
            for value in values: st.write('• ' + text(value))
    with st.expander('Future regulatory obligations'):
        st.caption('Future obligations are not current violations.')
        future = overall.get('future_regulatory_obligations', [])
        if not future: st.write('None recorded for detected findings.')
        for item in future:
            st.write(f"{text(item.get('rule_id'))} · applicable from {text(item.get('applicable_from'))}")
            st.caption(f"{text(item.get('requirement'))} Applicability: {text(item.get('applicability'))}")
    with st.expander('Assessment limitations'):
        for item in overall.get('assessment_limitations', []): st.write('• ' + text(item))
        st.write('This preliminary assessment is not legal advice or certification.')
    st.download_button('Download Markdown report', data=st.session_state['report'], file_name='assessment.md', mime='text/markdown', on_click='ignore')


def main():
    st.set_page_config(page_title='AI Sovereign Safety Net', layout='wide')
    st.markdown('<style>.block-container {max-width: 1120px; padding-top: 2rem;} h1 {font-size: 2rem !important;} [data-testid="stMetricValue"] {font-size: 1.8rem;} div.stButton > button[kind="primary"] {background: #161616; border-color: #161616; color: white;}</style>', unsafe_allow_html=True)
    st.title('AI Sovereign Safety Net')
    st.caption('PoC v0.1 · Preliminary regulatory assessment · EU and India')
    st.write('This prototype detects potential unmasked PII logging patterns in Python code and maps findings to selected EU and Indian regulatory provisions. Comprehensive regulatory compliance assessment is outside its current scope.')
    st.warning('Submit only synthetic or non-confidential code. Do not include personal data or secrets.')
    st.subheader('Code to assess')
    source_kind = st.radio('Input source', ['Paste code', 'Upload .py file', 'Safe synthetic example', 'Potential PII logging example'], horizontal=True, key='source_kind')
    source, error = None, None
    if source_kind == 'Paste code':
        source = st.text_area('Python code', height=220, max_chars=MAX_CHARS, key='code_input', placeholder='Paste Python code here')
    elif source_kind == 'Upload .py file':
        upload = st.file_uploader('Python file', type=['py'], key=f"upload_{st.session_state.get('upload_generation', 0)}")
        source, error = read_upload(upload)
    else:
        source = SAFE_EXAMPLE if source_kind == 'Safe synthetic example' else PII_EXAMPLE
        st.code(source, language='python', line_numbers=True)
    mode = st.radio('Assessment mode', ['Offline assessment', 'AI-assisted assessment'], horizontal=True, key='mode')
    if mode == 'AI-assisted assessment':
        st.caption('Sends sanitized findings and regulatory evidence to the configured free OpenRouter model. No source code is sent.')
    a, b = st.columns([1, 1])
    run = a.button('Run assessment', type='primary')
    b.button('Clear assessment', on_click=clear_assessment)
    if run:
        st.session_state.pop('result', None)
        st.session_state.pop('report', None)
        st.session_state.pop('assessed_source', None)
        error = error or validate_input(source)
        if error:
            st.error(error)
        elif mode == 'AI-assisted assessment' and not configured_key():
            st.error('An OpenRouter API key is required for AI-assisted assessment. Offline assessment is available without one.')
        else:
            try:
                with st.spinner('Running preliminary assessment...'):
                    result = audit_code(source, llm=mode == 'AI-assisted assessment', api_key=configured_key() if mode == 'AI-assisted assessment' else None)
                    report = render_report(result)
                    st.session_state['result'] = result
                    st.session_state['report'] = report
                    st.session_state['assessed_source'] = source
            except Exception:
                st.error('The assessment could not be completed. Check the input and application configuration.')
    if 'result' in st.session_state:
        display_results(st.session_state['result'])


if __name__ == '__main__':
    main()
