import React, { useEffect, useState } from 'react'
import { API_BASE, setToken, apiMe, apiRegister, apiLogin, apiUpload, apiTransform, apiTTS, apiSummarize, apiReadability, apiIndex, apiIndexStatus, apiSearch, apiQA } from './api'

function AuthCard({ onAuthed }){
  const [username, setU] = useState('')
  const [password, setP] = useState('')
  const [me, setMe] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(()=>{ (async()=>{ const j = await apiMe(); if(j) setMe(j) })() },[])

  if(me){
    return (
      <div className="card">
        <h2>Account</h2>
        <p>Signed in as <b>{me.username}</b></p>
        <button onClick={()=>{ setToken(null); setMe(null); onAuthed(null) }}>Sign out</button>
      </div>
    )
  }

  return (
    <div className="card">
      <h2>Sign in (optional)</h2>
      <div className="row">
        <input placeholder="username" value={username} onChange={e=>setU(e.target.value)} />
        <input placeholder="password" type="password" value={password} onChange={e=>setP(e.target.value)} />
        <button disabled={busy || !username || !password} onClick={async ()=>{
          setBusy(true); try{ await apiRegister(username, password); alert('registered! now sign in.') } catch(e){ alert('register failed: ' + e) } finally{ setBusy(false) }
        }}>Register</button>
        <button disabled={busy || !username || !password} onClick={async ()=>{
          setBusy(true); try{ const j=await apiLogin(username, password); const me=await apiMe(); setMe(me); onAuthed(me) } catch(e){ alert('login failed: ' + e) } finally{ setBusy(false) }
        }}>{busy? '…':'Sign in'}</button>
      </div>
      <p className="muted">Auth lets us attach ownership to uploads; everything works without signing in too.</p>
    </div>
  )
}

function Upload({ onDone }) {
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)
  return (
    <div className="card">
      <h2>1) Upload .txt or .pdf</h2>
      <div className="row">
        <input type="file" accept=".txt,.pdf" onChange={e=>setFile(e.target.files?.[0] || null)} />
        <button disabled={!file || busy} onClick={async ()=>{
          setBusy(true)
          try { const j = await apiUpload(file); onDone(j) } 
          catch (e){ alert('Upload failed: ' + e) } 
          finally { setBusy(false) }
        }}>{busy? 'Uploading…':'Upload'}</button>
      </div>
    </div>
  )
}

function Controls({ doc, onReaderUrl, onAudioUrl, onSummary, onReport }) {
  const [syllables, setSyllables] = useState(true)
  const [bionic, setBionic] = useState(true)
  const [rate, setRate] = useState(170)
  const [sentences, setSentences] = useState(5)
  const [busy, setBusy] = useState({reader:false, tts:false, sum:false, read:false})

  return (
    <div className="card">
      <h2>2) Transform & Analyze</h2>
      <div className="row">
        <span className="pill">doc_id: <b>{doc.doc_id}</b></span>
        <span className="pill">file: <b>{doc.filename}</b></span>
      </div>
      <div className="spacer"></div>

      <div className="row">
        <label><input type="checkbox" checked={syllables} onChange={e=>setSyllables(e.target.checked)} /> syllables</label>
        <label><input type="checkbox" checked={bionic} onChange={e=>setBionic(e.target.checked)} /> bionic</label>
        <button disabled={busy.reader} onClick={async ()=>{
          setBusy(v=>({...v, reader:true}))
          try {
            const j = await apiTransform(doc.doc_id, { syllables, bionic })
            onReaderUrl(`${API_BASE}${j.url}`)
          } catch(e){ alert('Transform failed: ' + e) }
          finally { setBusy(v=>({...v, reader:false})) }
        }}>{busy.reader? 'Building…':'Generate Reader'}</button>

        <input type="number" value={rate} min={100} max={220} step={5} onChange={e=>setRate(Number(e.target.value))} style={{width:80}} />
        <button disabled={busy.tts} onClick={async ()=>{
          setBusy(v=>({...v, tts:true}))
          try {
            const j = await apiTTS(doc.doc_id, { rate, sample: false })
            onAudioUrl(`${API_BASE}${j.url}`)
          } catch(e){ alert('TTS failed: ' + e) }
          finally { setBusy(v=>({...v, tts:false})) }
        }}>{busy.tts? 'Speaking…':'Generate TTS'}</button>

        <input type="number" value={sentences} min={1} max={12} onChange={e=>setSentences(Number(e.target.value))} style={{width:70}} />
        <button disabled={busy.sum} onClick={async ()=>{
          setBusy(v=>({...v, sum:true}))
          try { const j = await apiSummarize(doc.doc_id, sentences); onSummary(j.summary || '') }
          catch(e){ alert('Summarize failed: ' + e) }
          finally { setBusy(v=>({...v, sum:false})) }
        }}>{busy.sum? 'Summarizing…':'Summarize'}</button>

        <button disabled={busy.read} onClick={async ()=>{
          setBusy(v=>({...v, read:true}))
          try { const j = await apiReadability(doc.doc_id); onReport(j) }
          catch(e){ alert('Readability failed: ' + e) }
          finally { setBusy(v=>({...v, read:false})) }
        }}>{busy.read? 'Measuring…':'Readability'}</button>
      </div>
    </div>
  )
}

function SearchQA({ doc }){
  const [indexed, setIndexed] = useState(false)
  const [q, setQ] = useState('')
  const [question, setQuestion] = useState('')
  const [hits, setHits] = useState([])
  const [ans, setAns] = useState(null)
  const [busy, setBusy] = useState({index:false, search:false, qa:false})

  useEffect(()=>{ (async()=>{ try{ const j = await apiIndexStatus(doc.doc_id); setIndexed(j.indexed) }catch{} })() }, [doc.doc_id])

  return (
    <div className="card">
      <h2>3) Semantic Search & QA</h2>
      <div className="row">
        <button disabled={indexed || busy.index} onClick={async ()=>{
          setBusy(v=>({...v, index:true}))
          try { const j = await apiIndex(doc.doc_id); setIndexed(true); alert(`Indexed ${j.chunks} chunks.`) }
          catch(e){ alert('Index failed: ' + e) }
          finally{ setBusy(v=>({...v, index:false})) }
        }}>{busy.index? 'Indexing…' : indexed ? 'Indexed ✓' : 'Build Index'}</button>
      </div>

      <div className="spacer"></div>
      <div className="row">
        <input placeholder="search query" value={q} onChange={e=>setQ(e.target.value)} style={{flex:1}} />
        <button disabled={!indexed || busy.search || !q.trim()} onClick={async ()=>{
          setBusy(v=>({...v, search:true}))
          try { const j = await apiSearch(doc.doc_id, q); setHits(j.results || []) }
          catch(e){ alert('Search failed: ' + e) }
          finally{ setBusy(v=>({...v, search:false})) }
        }}>{busy.search? 'Searching…':'Search'}</button>
      </div>

      {hits?.length > 0 && (
        <div style={{marginTop:10}}>
          <h4>Top passages</h4>
          {hits.map(h=>(
            <details key={h.rank} open style={{marginBottom:8}}>
              <summary>#{h.rank} — score {h.score.toFixed(3)}</summary>
              <pre>{h.text}</pre>
            </details>
          ))}
        </div>
      )}

      <div className="spacer"></div>
      <div className="row">
        <input placeholder="Ask a question about the doc" value={question} onChange={e=>setQuestion(e.target.value)} style={{flex:1}} />
        <button disabled={!indexed || busy.qa || !question.trim()} onClick={async ()=>{
          setBusy(v=>({...v, qa:true}))
          try { const j = await apiQA(doc.doc_id, question); setAns(j) }
          catch(e){ alert('QA failed: ' + e) }
          finally{ setBusy(v=>({...v, qa:false})) }
        }}>{busy.qa? 'Answering…':'Ask'}</button>
      </div>

      {ans && (
        <div style={{marginTop:10}}>
          <h4>Answer</h4>
          <pre>{ans.answer || '(no answer found)'}</pre>
          <p className="muted">model: {ans.meta?.model}{ans.meta?.score ? ` (score ${ans.meta.score.toFixed?.(3) ?? ans.meta.score})` : ''}</p>
        </div>
      )}
    </div>
  )
}

export default function App(){
  const [doc, setDoc] = useState(null)
  const [readerUrl, setReaderUrl] = useState(null)
  const [audioUrl, setAudioUrl] = useState(null)
  const [summary, setSummary] = useState('')
  const [report, setReport] = useState(null)

  return (
    <div className="container grid" style={{gap:16}}>
      <h1>ReadWise AI — Dyslexia-friendly Reader</h1>

      <AuthCard onAuthed={()=>{}} />

      {!doc && <Upload onDone={setDoc} />}

      {doc && (
        <>
          <div className="card">
            <h2>Preview</h2>
            <details open>
              <summary>show / hide</summary>
              <pre>{doc.preview}</pre>
            </details>
          </div>

          <Controls 
            doc={doc}
            onReaderUrl={setReaderUrl}
            onAudioUrl={setAudioUrl}
            onSummary={setSummary}
            onReport={setReport}
          />

          <div className="grid grid-2">
            <div className="card">
              <h3>Reader HTML</h3>
              {readerUrl ? <a href={readerUrl} target="_blank" rel="noreferrer">{readerUrl}</a> : <p className="muted">Run “Generate Reader”.</p>}
              <div className="spacer"></div>
              <h3>Audio (WAV)</h3>
              {audioUrl ? <audio controls src={audioUrl} style={{width:'100%'}} /> : <p className="muted">Run “Generate TTS”.</p>}
            </div>

            <div className="card">
              <h3>Summary</h3>
              <pre>{summary || 'Run “Summarize”.'}</pre>

              <h3>Readability</h3>
              {report ? <pre>{JSON.stringify(report, null, 2)}</pre> : <p className="muted">Run “Readability”.</p>}
            </div>
          </div>

          <SearchQA doc={doc} />

          <p className="muted">API base: <code>{API_BASE}</code></p>
        </>
      )}

      <footer className="muted">Full flow: Upload → Reader → TTS → Summarize → Readability → Index → Search → QA.</footer>
    </div>
  )
}
