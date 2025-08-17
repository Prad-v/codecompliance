from typing import Any

def semgrep_to_findings(doc: dict) -> list[dict]:
    out = []
    for r in doc.get('results', []):
        out.append({
            'tool': 'semgrep',
            'rule_id': r.get('check_id'),
            'severity': r.get('extra',{}).get('severity','INFO').lower(),
            'file': r.get('path'),
            'line_start': r.get('start',{}).get('line'),
            'line_end': r.get('end',{}).get('line'),
            'snippet': r.get('extra',{}).get('lines',''),
            'fingerprint': r.get('extra',{}).get('fingerprint'),
            'raw': r,
        })
    return out

def bandit_to_findings(doc: dict) -> list[dict]:
    out = []
    for r in doc.get('results', []):
        out.append({
            'tool': 'bandit',
            'rule_id': r.get('test_id'),
            'severity': (r.get('issue_severity') or 'LOW').lower(),
            'file': r.get('filename'),
            'line_start': r.get('line_number'),
            'line_end': r.get('line_range', [r.get('line_number')])[-1] if r.get('line_range') else r.get('line_number'),
            'snippet': r.get('code',''),
            'fingerprint': f"bandit:{r.get('filename')}:{r.get('test_id')}:{r.get('line_number')}",
            'raw': r,
        })
    return out
