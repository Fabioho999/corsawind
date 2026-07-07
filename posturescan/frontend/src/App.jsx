import { useEffect, useState } from 'react'
import { api } from './api.js'
import PatientForm from './components/PatientForm.jsx'
import Guidelines from './components/Guidelines.jsx'
import PhotoUploader from './components/PhotoUploader.jsx'
import Results from './components/Results.jsx'

export default function App() {
  const [guidelines, setGuidelines] = useState(null)
  const [patient, setPatient] = useState(null)
  const [exam, setExam] = useState(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.getGuidelines().then(setGuidelines).catch(() => setError(
      'Não foi possível conectar ao backend. Confirme que a API está rodando em http://localhost:8000.',
    ))
  }, [])

  async function handlePatientCreated(newPatient, clinicalNotes) {
    setError('')
    try {
      setPatient(newPatient)
      const newExam = await api.createExam({ patient_id: newPatient.id, clinical_notes: clinicalNotes || null })
      setExam(newExam)
    } catch (e) {
      setError(e.message)
    }
  }

  async function handlePhotoUploaded() {
    try {
      setExam(await api.getExam(exam.id))
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleAnalyze() {
    setError('')
    setAnalyzing(true)
    try {
      setExam(await api.analyzeExam(exam.id))
    } catch (e) {
      setError(e.message)
    } finally {
      setAnalyzing(false)
    }
  }

  function reset() {
    setPatient(null)
    setExam(null)
    setError('')
  }

  const photoCount = exam?.photos?.length ?? 0

  return (
    <div className="app">
      <header className="header">
        <h1>PostureScan <span>AI</span></h1>
        <p>Análise postural por fotos · módulo do RunMotion AI</p>
      </header>

      <div className="disclaimer-banner">
        Ferramenta de triagem visual. As medidas são estimadas por imagem 2D e{' '}
        <strong>não constituem diagnóstico médico</strong> — os achados necessitam correlação com
        avaliação física presencial por profissional habilitado.
      </div>

      {error && <div className="error-box">{error}</div>}

      {!exam && (
        <>
          {guidelines && <Guidelines items={guidelines.guidelines} />}
          <PatientForm onCreated={handlePatientCreated} />
        </>
      )}

      {exam && guidelines && (
        <>
          <section className="card">
            <div className="exam-header">
              <div>
                <h2>Exame nº {exam.id} — {patient?.name}</h2>
                <p className="muted">Envie as fotos das quatro vistas e clique em analisar.</p>
              </div>
              <button className="btn-secondary" onClick={reset}>Novo exame</button>
            </div>

            <div className="uploader-grid">
              {guidelines.views.map((view) => (
                <PhotoUploader
                  key={view}
                  examId={exam.id}
                  view={view}
                  label={guidelines.view_labels[view]}
                  photo={exam.photos.find((p) => p.view === view)}
                  onUploaded={handlePhotoUploaded}
                  onError={setError}
                />
              ))}
            </div>

            <div className="actions">
              <button
                className="btn-primary"
                disabled={photoCount === 0 || analyzing}
                onClick={handleAnalyze}
              >
                {analyzing ? 'Analisando…' : `Analisar postura (${photoCount}/4 fotos)`}
              </button>
              {exam.status === 'analisado' && (
                <a className="btn-primary btn-pdf" href={api.reportUrl(exam.id)} target="_blank" rel="noreferrer">
                  Baixar relatório PDF
                </a>
              )}
            </div>
          </section>

          {exam.status === 'analisado' && <Results exam={exam} viewLabels={guidelines.view_labels} />}
        </>
      )}
    </div>
  )
}
