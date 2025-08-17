import React, { useState } from 'react'

export default function App(){
  const [repoUrl, setRepoUrl] = useState('https://github.com/pallets/flask')
  const [token, setToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [scans, setScans] = useState<any[]>([])

  const runScan = async () => {
    setLoading(true)
    try {
      const r = await fetch('/api/scans', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ repo_url: repoUrl, token: token || null })
      })
      const j = await r.json()
      setResult(j)
      await refreshScans()
    } finally {
      setLoading(false)
    }
  }

  const refreshScans = async () => {
    const r = await fetch('/api/scans')
    const j = await r.json()
    setScans(j)
  }

  const viewScan = async (id: string) => {
    const r = await fetch('/api/scans/' + id)
    const j = await r.json()
    setResult(j)
  }

  return (
    <div style={{maxWidth:980, margin:'0 auto', padding:'24px'}}>
      <h1 style={{fontSize:28, fontWeight:800, marginBottom:8}}>Code Security Compliance Analyzer</h1>
      <p style={{opacity:.85, marginTop:0}}>Enter a repo URL, optionally a token, and run a scan. Results are normalized and mapped to example FIPS-ish requirements.</p>

      <div style={{display:'grid', gap:8, gridTemplateColumns:'1fr 1fr auto'}}>
        <input style={inp} placeholder="Repo URL" value={repoUrl} onChange={e=>setRepoUrl(e.target.value)} />
        <input style={inp} placeholder="Token (optional)" value={token} onChange={e=>setToken(e.target.value)} />
        <button onClick={runScan} disabled={loading} style={btn}>
          {loading ? 'Scanning…' : 'Run Scan'}
        </button>
      </div>

      <div style={{display:'flex', gap:16, marginTop:24}}>
        <button onClick={refreshScans} style={btn2}>Refresh Scans</button>
      </div>

      <div style={{display:'grid', gap:16, gridTemplateColumns:'1fr 1fr', marginTop:24}}>
        <div style={card}>
          <h3>Scans</h3>
          <ul style={{listStyle:'none', padding:0, margin:0}}>
            {scans.map(s => (
              <li key={s.id} style={{padding:'8px 0', borderBottom:'1px solid #262626'}}>
                <div style={{display:'flex', justifyContent:'space-between', alignItems:'center'}}>
                  <div>
                    <div style={{fontWeight:700}}>{s.id.slice(0,8)}…</div>
                    <div style={{opacity:.8,fontSize:12}}>{s.repo_url}</div>
                    <div style={{opacity:.8,fontSize:12}}>status: {s.status}</div>
                  </div>
                  <button onClick={()=>viewScan(s.id)} style={btn2}>View</button>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div style={card}>
          <h3>Result</h3>
          <pre style={{whiteSpace:'pre-wrap'}}>{result ? JSON.stringify(result,null,2) : 'Run a scan to see results.'}</pre>
        </div>
      </div>
    </div>
  )
}

const inp: React.CSSProperties = {
  background:'#111', color:'#e5e5e5', padding:'10px 12px', borderRadius:8, border:'1px solid #262626'
}
const btn: React.CSSProperties = {
  background:'#6366f1', color:'#fff', padding:'10px 14px', borderRadius:8, border:'none', cursor:'pointer', fontWeight:700
}
const btn2: React.CSSProperties = {
  background:'#1f2937', color:'#e5e5e5', padding:'8px 10px', borderRadius:8, border:'1px solid #374151', cursor:'pointer'
}
const card: React.CSSProperties = {
  background:'#0b0b0b', border:'1px solid #1f1f1f', borderRadius:12, padding:16
}
