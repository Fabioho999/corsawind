import { useState } from 'react'
import { api } from '../api.js'

export default function PatientForm({ onCreated }) {
  const [form, setForm] = useState({ name: '', birth_date: '', sex: '', notes: '' })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }))
  }

  async function submit(e) {
    e.preventDefault()
    if (!form.name.trim()) {
      setError('Informe o nome do paciente.')
      return
    }
    setError('')
    setSaving(true)
    try {
      const patient = await api.createPatient({
        name: form.name.trim(),
        birth_date: form.birth_date || null,
        sex: form.sex || null,
        notes: null,
      })
      await onCreated(patient, form.notes.trim())
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="card">
      <h2>Dados do paciente</h2>
      {error && <div className="error-box">{error}</div>}
      <form onSubmit={submit} className="patient-form">
        <label>
          Nome completo *
          <input
            type="text"
            value={form.name}
            onChange={(e) => update('name', e.target.value)}
            placeholder="Nome do paciente"
            required
          />
        </label>
        <div className="form-row">
          <label>
            Data de nascimento
            <input type="date" value={form.birth_date} onChange={(e) => update('birth_date', e.target.value)} />
          </label>
          <label>
            Sexo
            <select value={form.sex} onChange={(e) => update('sex', e.target.value)}>
              <option value="">Não informado</option>
              <option value="feminino">Feminino</option>
              <option value="masculino">Masculino</option>
              <option value="outro">Outro</option>
            </select>
          </label>
        </div>
        <label>
          Observações clínicas (queixas, histórico relevante)
          <textarea
            rows={3}
            value={form.notes}
            onChange={(e) => update('notes', e.target.value)}
            placeholder="Ex.: dor lombar há 3 meses, pior ao final do dia…"
          />
        </label>
        <button className="btn-primary" type="submit" disabled={saving}>
          {saving ? 'Criando exame…' : 'Iniciar exame postural'}
        </button>
      </form>
    </section>
  )
}
