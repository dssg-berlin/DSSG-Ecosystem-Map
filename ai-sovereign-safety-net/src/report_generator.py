"""Render an existing audit result as a preliminary Markdown assessment."""
import re
from approved_citations import approved_for_rule


def text(value):
    """Render scalar text safely; redact common contact and credential patterns."""
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        return 'Not available'
    s = str(value).replace('\n', ' ').replace('\r', ' ')
    s = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[email redacted]', s)
    s = re.sub(r'\bsk-or-[A-Za-z0-9_-]+', '[credential redacted]', s)
    return s.replace('\\', '\\\\').replace('<', '&lt;').replace('>', '&gt;')


def render_report(audit):
    """Build a report from the structured audit, with no API calls or file writes."""
    findings = audit.get('findings', [])
    decision = audit.get('decision', {})
    overall = decision.get('overall', {})
    mode = audit.get('execution_mode', 'LLM' if any('llm_analysis' in f for f in findings) else 'Offline')
    ids = {r.get('rule_id') for f in findings for r in f.get('regulatory_rules', []) if isinstance(r, dict) and r.get('rule_id')}
    validation = [f.get('citation_validation', {}).get('status', 'not assessed') for f in findings]
    lines = ['# Preliminary Regulatory Assessment', '',
             f"**Assessment date:** {text(audit.get('assessment_date'))}  ",
             f"**Execution mode:** {text(mode)}", '',
             '## Overall deterministic assessment', '',
             f"**{text(overall.get('decision_status'))}**", '',
             'Reason codes: ' + (', '.join(map(text, overall.get('reason_codes', []))) or 'None'), '',
             '## Summary', '',
             f'- Detected findings: {len(findings)}',
             f'- Distinct mapped provisions: {len(ids)}',
             f"- Citation validation: {validation.count('valid_citations')} valid, {validation.count('unresolved')} unresolved, {validation.count('not assessed')} not assessed", '',
             '## Jurisdiction assessments', '']
    for jurisdiction, result in decision.get('jurisdictions', {}).items():
        lines += [f"### {text(jurisdiction)}", '', f"**{text(result.get('decision_status'))}**",
                  '', 'Reason codes: ' + (', '.join(map(text, result.get('reason_codes', []))) or 'None'), '']
    lines += ['## Findings and provisions', '']
    if not findings:
        lines += ['No findings were detected within the assessed scope.', '']
    for index, finding in enumerate(findings, 1):
        lines += [f"### Finding {index}: {text(finding.get('check_id'))}", '',
                  f"- Code line: {text(finding.get('line'))}",
                  f"- Risk: {text(finding.get('risk'))}",
                  '- PII field labels: ' + (', '.join(map(text, finding.get('pii_fields', []))) or 'None'),
                  f"- Evidence level: {text(finding.get('evidence_level'))}",
                  f"- Citation validation: {text(finding.get('citation_validation', {}).get('status', 'not assessed'))}", '']
        llm = finding.get('llm_analysis')
        if isinstance(llm, dict):
            lines += [f"- Requested model: {text(llm.get('requested_model'))}", f"- Returned model: {text(llm.get('returned_model'))}",
                      f"- Request duration (seconds): {text(llm.get('duration_seconds'))}"]
            usage = llm.get('usage')
            if isinstance(usage, dict):
                for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                    lines.append(f"- {k.replace('_', ' ').capitalize()}: {text(usage.get(k))}")
            lines.append('')
        for rule in finding.get('regulatory_rules', []):
            if not isinstance(rule, dict): continue
            lines += [f"#### {text(rule.get('rule_id'))} ({text(rule.get('jurisdiction'))})", '',
                      f"- Provision: {text(rule.get('legal_source'))}, {text(rule.get('article'))}",
                      f"- Requirement: {text(rule.get('requirement'))}",
                      f"- Applicability: {text(rule.get('applicability'))}",
                      f"- Temporal status: {text(rule.get('temporal_status'))}; applicable from {text(rule.get('applicable_from'))}", '']
            # Offline reports can look up the curated excerpt without performing retrieval.
            entry = next((e for e in finding.get('regulatory_evidence', []) if e.get('rule', {}).get('rule_id') == rule.get('rule_id')), None)
            approved = entry.get('approved_citations', {}) if entry else approved_for_rule(rule)
            if approved.get('status') == 'approved':
                for excerpt in approved.get('excerpts', []):
                    lines += [f"Selected approved excerpt (source: {text(excerpt.get('source_file'))}, page {text(excerpt.get('page_number'))}, chunk {text(excerpt.get('chunk_id'))}):", '',
                              '> ' + text(excerpt.get('text')), '']
            else:
                lines += ['Approved excerpt unavailable; citation support remains unresolved.', '']
        lines += ['#### Preliminary IRAC analysis', '', '**Legally unvalidated. Citation checks do not validate legal reasoning.**', '']
        if not isinstance(llm, dict):
            lines += ['Not requested in offline mode.', '']
        elif llm.get('status') != 'success':
            lines += ['LLM analysis unavailable or unsuccessful.', '']
        else:
            for a in llm.get('analyses', []):
                if not isinstance(a, dict): continue
                lines += [f"**{text(a.get('jurisdiction'))}**", '']
                for label, key in [('Issue','issue'), ('Application','application'), ('Conclusion','conclusion'), ('Model assessment status','assessment_status')]:
                    lines += [f"- {label}: {text(a.get(key))}"]
                for label, key in [('Observed facts','observed_facts'), ('Counterarguments','counterarguments'), ('Missing information','missing_information'), ('Suggested actions','recommended_actions')]:
                    vals = a.get(key)
                    if isinstance(vals, list) and vals:
                        lines.append(f"- {label}: " + '; '.join(text(v) for v in vals))
                lines.append('')
    for title, key in [('Unresolved questions', 'unresolved_questions'), ('Recommended actions', 'recommended_actions')]:
        lines += [f'## {title}', '']
        vals = overall.get(key, [])
        lines += [f'- {text(v)}' for v in vals] if vals else ['None recorded.']
        lines.append('')
    lines += ['## Future regulatory obligations', '']
    future = overall.get('future_regulatory_obligations', [])
    if not future: lines.append('None recorded for detected findings.')
    for item in future:
        lines.append(f"- {text(item.get('rule_id'))}, applicable from {text(item.get('applicable_from'))}: {text(item.get('requirement'))} Applicability: {text(item.get('applicability'))}")
    lines += ['', 'These entries are future obligations according to supplied metadata; they are not current violations.', '', '## Limitations and disclaimer', '']
    lines += [f'- {text(v)}' for v in overall.get('assessment_limitations', [])]
    lines += ['- Approved excerpts are selected passages and may not contain the complete provision.',
              '- This preliminary assessment is not legal advice or a certification of compliance.', '']
    return '\n'.join(lines)
